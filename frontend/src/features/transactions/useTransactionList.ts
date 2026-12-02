/**
 * Abfrage der Buchungsliste eines Kontos oder einer Gruppe (F-BUC-01..06, F-UI-04).
 *
 * Die Liste nimmt einen Bereich `{kind: "account" | "group", id}` (F-BUC-05:
 * dieselbe Liste fuer Konten und Gruppen). Geladen wird per Keyset-Cursor
 * seitenweise (`useInfiniteQuery`, `next_cursor`); das virtuelle Scrollen und
 * das Nachladen nahe dem Listenende liegen in `TransactionList.tsx` (F-BUC-06).
 *
 * In M6 stammen Zeitraum und Zusatzfilter aus dem Ansichtszustand in der URL
 * (`features/view/useViewParams.ts`): `period` (Standard 365, F-SUC-04), `from`/
 * `to`, `checked`/`reconciled` (F-ABS-04), `with_note` (F-SUC-07) und `q`
 * (F-SUC-01) werden an die Listen-API durchgereicht. Die Sortierung gibt es nur
 * in der flachen Trefferliste (T-148): die Tagesliste ist immer nach Buchungstag
 * absteigend gruppiert (F-BUC-03), `sort`/`direction`/`scope` bleiben daher
 * hier aussen vor.
 *
 * Die Abfrage haengt am zentralen Query-Key (`api/keys.ts`), damit SSE-Ereignisse
 * (F-UI-07, T-126) dieselbe Ressource invalidieren koennen.
 */

import { useInfiniteQuery } from '@tanstack/react-query'
import { useMemo } from 'react'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { TransactionListParams, TransactionListResponse, TransactionRow } from '../../api/types'
import { useViewParams, type ViewState } from '../view/useViewParams'

/** Bereich der Buchungsliste: ein Konto oder eine Gruppe (F-BUC-05). */
export interface TransactionScope {
  kind: 'account' | 'group'
  id: number
}

/**
 * Eine flache Position der Buchungsliste (F-BUC-03, F-BUC-06).
 *
 * Die Liste wird fuer das virtuelle Scrollen in eine Folge aus Tageskoepfen und
 * Zeilen zerlegt. Ein Tageskopf traegt Tagessumme und Tagessaldo; die Zeilen
 * folgen direkt darunter.
 */
export type TransactionListItem =
  | { type: 'day'; day: string; sumCents: number; balanceEndCents: number }
  | { type: 'row'; day: string; row: TransactionRow }

/**
 * Uebersetzt den Ansichtszustand in die Parameter der Buchungsliste
 * (F-BUC-06, F-SUC-01/04/07, F-ABS-04).
 *
 * Reine Funktion (gleiche Eingabe -> gleiche Ausgabe), unabhaengig von React;
 * geprueft in `useTransactionList.test.ts`. Weitergegeben werden `period` (immer,
 * Standard 365), `from`/`to`, `checked`/`reconciled`, `with_note` und `q`; leere
 * Werte entfallen, damit die URL kurz bleibt. `scope`, `sort` und `direction`
 * gehoeren der flachen Trefferliste (T-148).
 */
export function listParamsFromView(state: ViewState): TransactionListParams {
  const params: TransactionListParams = { period: state.period }
  if (state.from !== null) {
    params.from = state.from
  }
  if (state.to !== null) {
    params.to = state.to
  }
  if (state.checked !== null) {
    params.checked = state.checked
  }
  if (state.reconciled !== null) {
    params.reconciled = state.reconciled
  }
  if (state.with_note) {
    params.with_note = true
  }
  if (state.q !== '') {
    params.q = state.q
  }
  return params
}

/** Baut den API-Pfad der Buchungsliste fuer den Bereich (F-BUC-01/05). */
function transactionListPath(scope: TransactionScope): string {
  return scope.kind === 'account'
    ? `/api/accounts/${scope.id}/transactions`
    : `/api/groups/${scope.id}/transactions`
}

/**
 * Zerlegt die Seiten der Buchungsliste in eine flache Folge aus Tageskoepfen und
 * Zeilen (F-BUC-03, F-BUC-06).
 *
 * Ein Buchungstag kann sich laut `docs/api.md` ueber Seitengrenzen erstrecken;
 * dann erscheint sein Tageskopf **nur einmal** (erste Seite) und die Zeilen der
 * Folgeseite schliessen sich demselben Kopf an. Der Tagessaldo bleibt ueber die
 * Seiten gleich (Angabe des Servers), die Tagessumme wird ueber die Seiten
 * summiert (die Tagessumme je Seite zaehlt nur die auf der Seite gezeigten
 * Zeilen). Eine leere Seite (`days: []`) traegt nichts bei.
 *
 * Reine Funktion (gleiche Eingabe -> gleiche Ausgabe), unabhaengig von React;
 * geprueft in `useTransactionList.test.ts`.
 */
export function flattenPages(pages: readonly TransactionListResponse[]): TransactionListItem[] {
  const items: TransactionListItem[] = []
  let header: { type: 'day'; day: string; sumCents: number; balanceEndCents: number } | null = null

  for (const page of pages) {
    for (const day of page.days) {
      if (header === null || header.day !== day.day) {
        header = { type: 'day', day: day.day, sumCents: 0, balanceEndCents: day.balance_end_cents }
        items.push(header)
      }
      for (const row of day.transactions) {
        items.push({ type: 'row', day: day.day, row })
        header.sumCents += row.amount_cents
      }
    }
  }
  return items
}

/**
 * Laedt die Buchungsliste seitenweise (F-BUC-01..06).
 *
 * Die erste Seite traegt Kopf, Vormerkungen und die ersten Tagesgruppen; jede
 * Folgeseite wird ueber `next_cursor` (Keyset) nachgeladen. `getNextPageParam`
 * liefert `null` am Ende und beendet so das Nachladen.
 *
 * `scope === null` deaktiviert die Abfrage (z. B. auf der Startseite ohne
 * gewaehltes Konto) - der Aufruf bleibt ueber alle Renderdurchlaeufe derselbe.
 *
 * Zeitraum und Zusatzfilter stammen aus dem Ansichtszustand der URL
 * (`useViewParams`); die Parameter fliessen in Query-Key und Anfrage, damit ein
 * Filterwechsel die Liste neu laedt (F-SUC-04/07, F-ABS-04).
 */
export function useTransactionList(scope: TransactionScope | null) {
  const { state } = useViewParams()
  const params = useMemo(() => listParamsFromView(state), [state])

  const queryKey =
    scope === null
      ? queryKeys.transactions.root
      : scope.kind === 'account'
        ? queryKeys.transactions.account(scope.id, params)
        : queryKeys.transactions.group(scope.id, params)

  return useInfiniteQuery({
    queryKey,
    initialPageParam: null as string | null,
    queryFn: ({ pageParam }): Promise<TransactionListResponse> => {
      if (scope === null) {
        throw new Error('Kein Bereich fuer die Buchungsliste gewaehlt.')
      }
      return apiGet<TransactionListResponse>(transactionListPath(scope), {
        query: { ...params, cursor: pageParam },
      })
    },
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    enabled: scope !== null,
  })
}
