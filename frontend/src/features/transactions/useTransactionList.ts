/**
 * Abfrage der Buchungsliste eines Kontos oder einer Gruppe (F-BUC-01..06, F-UI-04).
 *
 * Die Liste nimmt einen Bereich `{kind: "account" | "group", id}` (F-BUC-05:
 * dieselbe Liste fuer Konten und Gruppen). Geladen wird per Keyset-Cursor
 * seitenweise (`useInfiniteQuery`, `next_cursor`); das virtuelle Scrollen und
 * das Nachladen nahe dem Listenende liegen in `TransactionList.tsx` (F-BUC-06).
 *
 * In M5 gibt es noch keinen Zeitraum-Filter (M6); die Liste zeigt deshalb den
 * gesamten Bestand (`period=all`). Der Standardzeitraum der Suche waere 365 Tage
 * und wuerde aeltere Buchungen ausblenden, bevor der Nutzer den Filter bedienen
 * kann.
 *
 * Die Abfrage haengt am zentralen Query-Key (`api/keys.ts`), damit SSE-Ereignisse
 * (F-UI-07, T-126) dieselbe Ressource invalidieren koennen.
 */

import { useInfiniteQuery } from '@tanstack/react-query'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { TransactionListParams, TransactionListResponse, TransactionRow } from '../../api/types'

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

/** Anzeige-Parameter der Liste in M5 (kein Filter, gesamter Bestand). */
const M5_LIST_PARAMS: TransactionListParams = { period: 'all' }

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
 */
export function useTransactionList(scope: TransactionScope | null) {
  const queryKey =
    scope === null
      ? queryKeys.transactions.root
      : scope.kind === 'account'
        ? queryKeys.transactions.account(scope.id, M5_LIST_PARAMS)
        : queryKeys.transactions.group(scope.id, M5_LIST_PARAMS)

  return useInfiniteQuery({
    queryKey,
    initialPageParam: null as string | null,
    queryFn: ({ pageParam }): Promise<TransactionListResponse> => {
      if (scope === null) {
        throw new Error('Kein Bereich fuer die Buchungsliste gewaehlt.')
      }
      return apiGet<TransactionListResponse>(transactionListPath(scope), {
        query: { ...M5_LIST_PARAMS, cursor: pageParam },
      })
    },
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    enabled: scope !== null,
  })
}
