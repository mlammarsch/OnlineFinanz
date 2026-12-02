/**
 * Flache Suchtrefferliste (F-SUC-01..07, F-UI-06, F-DET-01).
 *
 * Zeigt die Treffer von `GET /api/search` (Parameter aus
 * `features/view/useViewParams.ts`, F-SUC-01..07/ABS-04) als flache,
 * virtualisierte Liste. Der Kopf nennt die Trefferzahl und die Treffersumme der
 * gesamten gefilterten Menge (`total_count`/`total_cents`, F-SUC-06). Sortierung
 * (Datum/Betrag/Gegenpartei ab/auf, F-SUC-05) und Bereich (aktuelles Konto,
 * aktuelle Gruppe, alle Konten, F-SUC-03) stehen als Bedienelemente darunter.
 *
 * Mit `@tanstack/react-virtual` wird nur das sichtbare Fenster gerendert
 * (F-BUC-06); der Schluessel je Zeile ist die Buchungs-ID, damit die
 * Zeilenidentitaet beim Nachladen stabil bleibt (Improve-Eintrag T-132). Jede
 * Zeile traegt ein Kontrollkaestchen, das mit der gemeinsamen Auswahl
 * (`features/selection`, F-SEL-01) verdrahtet ist, das Buchungsdatum und - je
 * nach Bereich - die Kontokennzeichnung (Kontoname aus `useAccounts`); ein Klick
 * oeffnet die Detailroute.
 *
 * Der Leerzustand "Keine Treffer" bietet die Aktion "Zeitraum erweitern", die
 * den Zeitraum auf `all` setzt (F-UI-06) - so werden auch aeltere Treffer
 * ausserhalb des Standardzeitraums (F-SUC-04) sichtbar. Nur Design-Tokens
 * (F-DES-09), Symbole nur Lucide, UI-Texte Deutsch.
 */

import { useVirtualizer } from '@tanstack/react-virtual'
import { SearchX } from 'lucide-react'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useNavigate, useParams } from 'react-router'

import { ApiError } from '../../api/client'
import type { SearchItem } from '../../api/types'
import { Amount } from '../../components/ui/Amount'
import { Button } from '../../components/ui/Button'
import { Skeleton } from '../../components/ui/Skeleton'
import { useIsTouch } from '../../components/ui/hooks/useIsTouch'
import { useAccounts } from '../accounts/useAccounts'
import { useViewParams } from '../view/useViewParams'
import { ScopeSwitch } from './ScopeSwitch'
import { SearchRow } from './SearchRow'
import { SortMenu } from './SortMenu'
import { effectiveScope, useSearch, type SearchScopeIds } from './useSearch'

/** Zahl der Platzhalter-Zeilen waehrend des Nachladens (F-DES-08). */
const SKELETON_ROWS = 6

/** Zeilen vor dem Listenende, ab denen die naechste Seite geladen wird (F-BUC-06). */
const LOAD_MORE_THRESHOLD = 5

/** Wandelt einen Routenparameter in eine positive Konto-/Gruppen-ID (oder `null`). */
function toPositiveId(raw: string | undefined): number | null {
  if (raw === undefined) {
    return null
  }
  const value = Number(raw)
  return Number.isInteger(value) && value >= 1 ? value : null
}

/** Geschaetzte Zeilenhoehe in Pixeln, getrennt nach Eingabemodus (F-MOB-03). */
function estimateRowSize(isTouch: boolean): number {
  return isTouch ? 64 : 56
}

/** Ladeplatzhalter in Form der spaeteren Liste (F-DES-08). */
function SearchSkeleton() {
  return (
    <div data-testid="search-loading" aria-hidden="true" className="flex flex-col gap-2 p-4">
      {[0, 1, 2, 3, 4, 5].map((index) => (
        <Skeleton key={index} className="h-12 touch:h-16" />
      ))}
    </div>
  )
}

/** Leerzustand mit Aktion "Zeitraum erweitern" (F-UI-06). */
function SearchEmpty({ onExtend }: { onExtend: () => void }) {
  return (
    <section
      data-testid="search-empty"
      aria-label="Keine Treffer"
      className="flex flex-col items-center gap-3 p-6 text-center"
    >
      <span
        aria-hidden="true"
        className="flex size-12 items-center justify-center rounded-pill bg-surface-2 text-text-secondary"
      >
        <SearchX className="size-6" />
      </span>
      <h2 className="text-body font-semibold text-text-primary">Keine Treffer</h2>
      <p className="text-body text-text-secondary">
        Fuer die gewaehlten Filter gibt es keine Buchungen.
      </p>
      <Button data-testid="search-extend-period" variant="secondary" onClick={onExtend}>
        Zeitraum erweitern
      </Button>
    </section>
  )
}

/** Kontokennzeichnung je Zeile, sobald der Bereich nicht auf ein Konto zeigt (F-SUC-03). */
function useAccountNames(): ReadonlyMap<number, string> {
  const accountsQuery = useAccounts()
  return useMemo(() => {
    const names = new Map<number, string>()
    for (const account of accountsQuery.data?.items ?? []) {
      names.set(account.id, account.name)
    }
    return names
  }, [accountsQuery.data])
}

export function SearchResults() {
  const navigate = useNavigate()
  const isTouch = useIsTouch()
  const { accountId: routeAccountId, groupId: routeGroupId } = useParams()
  const ids = useMemo<SearchScopeIds>(
    () => ({
      accountId: toPositiveId(routeAccountId),
      groupId: toPositiveId(routeGroupId),
    }),
    [routeAccountId, routeGroupId],
  )

  const { state, setPeriod, setScope } = useViewParams()
  const activeScope = effectiveScope(state, ids)
  const showAccountName = activeScope !== 'account'
  const accountNames = useAccountNames()

  const { data, isPending, error, fetchNextPage, hasNextPage, isFetchingNextPage } = useSearch(
    state,
    ids,
  )

  const open = useCallback(
    (row: SearchItem) => {
      navigate(`/konten/${row.account_id}/buchung/${row.id}`)
    },
    [navigate],
  )

  const items = useMemo<SearchItem[]>(
    () => (data === undefined ? [] : data.pages.flatMap((page) => page.items)),
    [data],
  )
  const firstPage = data?.pages[0]
  const totalCount = firstPage?.total_count ?? 0
  const totalCents = firstPage?.total_cents ?? 0
  const currency = firstPage?.items[0]?.currency ?? 'EUR'
  const firstRowId = firstPage?.items[0]?.id

  const scrollRef = useRef<HTMLDivElement>(null)
  const skeletonCount = isFetchingNextPage ? SKELETON_ROWS : 0

  // `useVirtualizer` liefert Funktionen, die der React-Compiler nicht sicher
  // memoisieren kann (react-hooks/incompatible-library); die Bibliothek ist mit
  // D6 gesetzt, der Hinweis ist beabsichtigt.
  // eslint-disable-next-line react-hooks/incompatible-library
  const virtualizer = useVirtualizer({
    count: items.length + skeletonCount,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => estimateRowSize(isTouch),
    overscan: 12,
    getItemKey: (index) => (index < items.length ? `row-${items[index].id}` : `skeleton-${index}`),
  })

  const virtualItems = virtualizer.getVirtualItems()
  const lastIndex = virtualItems.length > 0 ? virtualItems[virtualItems.length - 1].index : -1

  // Nachladen nahe dem Listenende (F-BUC-06); waehrend eines laufenden Nachladens
  // wird nicht erneut angefordert.
  useEffect(() => {
    if (lastIndex < 0 || !hasNextPage || isFetchingNextPage) {
      return
    }
    if (lastIndex >= items.length - LOAD_MORE_THRESHOLD) {
      void fetchNextPage()
    }
  }, [lastIndex, items.length, hasNextPage, isFetchingNextPage, fetchNextPage])

  // Beim Wechsel von Sortierung/Filter/Zeitraum an den Listenanfang springen.
  useLayoutEffect(() => {
    scrollRef.current?.scrollTo({ top: 0 })
  }, [firstRowId, state.sort, state.direction, state.scope, state.period])

  return (
    <div data-testid="search-results" className="flex h-full min-h-0 flex-col">
      <header
        data-testid="search-summary"
        className="flex shrink-0 flex-col gap-2 border-b border-line px-4 py-2"
      >
        <div className="flex items-center justify-between gap-2">
          <span data-testid="search-count" className="text-body font-semibold text-text-primary">
            {totalCount} Treffer
          </span>
          <span data-testid="search-sum" className="text-text-secondary">
            <Amount cents={totalCents} currency={currency} />
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <SortMenu sort={state.sort} direction={state.direction} />
          <ScopeSwitch active={activeScope} ids={ids} onSelect={setScope} />
        </div>
      </header>

      {isPending ? (
        <SearchSkeleton />
      ) : error !== null ? (
        <div role="alert" data-testid="search-error" className="p-4 text-body text-error">
          {error instanceof ApiError ? error.message : 'Die Suche konnte nicht geladen werden.'}
        </div>
      ) : items.length === 0 ? (
        <SearchEmpty onExtend={() => setPeriod('all')} />
      ) : (
        <div
          ref={scrollRef}
          data-testid="search-scroll"
          className="min-h-0 flex-1 overflow-y-auto pb-[calc(var(--spacing)*6+env(safe-area-inset-bottom))]"
        >
          <div style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
            {virtualItems.map((virtualItem) => {
              const index = virtualItem.index
              const style = {
                position: 'absolute' as const,
                top: 0,
                left: 0,
                width: '100%',
                transform: `translateY(${virtualItem.start}px)`,
              }
              if (index >= items.length) {
                return (
                  <div key={`skeleton-${index}`} style={style} data-index={index} ref={virtualizer.measureElement}>
                    <div
                      data-testid="search-row-loading"
                      aria-hidden="true"
                      className="flex items-center gap-3 border-b border-line px-3 py-2 touch:min-h-16"
                    >
                      <Skeleton circle className="size-4" />
                      <Skeleton className="h-4 w-40" />
                      <Skeleton className="ml-auto h-4 w-20" />
                    </div>
                  </div>
                )
              }
              const row = items[index]
              return (
                <ul key={`row-${row.id}`} data-index={index} ref={virtualizer.measureElement} style={style}>
                  <SearchRow
                    row={row}
                    onOpen={open}
                    accountName={showAccountName ? (accountNames.get(row.account_id) ?? null) : null}
                  />
                </ul>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
