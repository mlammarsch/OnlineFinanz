/**
 * Buchungsliste: Kopf, Auftrags-Einschub, Vormerkungen und virtuelle Tagesliste
 * (F-BUC-01..06).
 *
 * Die Komponente nimmt einen Bereich `{kind, id}` und laedt die Seiten ueber
 * `useTransactionList` (Keyset-Cursor, `next_cursor`). Kopf, Auftrags-Einschub
 * und Vormerkungen stehen oben im gemeinsamen Scrollbereich; die gebuchten
 * Tagesgruppen werden in eine flache Folge aus Tageskoepfen und Zeilen zerlegt
 * (`flattenPages`) und mit `@tanstack/react-virtual` nur im sichtbaren Fenster
 * gerendert (F-BUC-06: fluessig auch bei 100.000 Buchungen). So bleibt die Zahl
 * der DOM-Zeilen begrenzt. Ein Tageskopf erscheint ueber Seitengrenzen nicht
 * doppelt; der Tagessaldo stammt aus der ersten Seite des Tages (`docs/api.md`).
 *
 * Beim Scrollen nahe dem Listenende wird die naechste Seite nachgeladen; waehrend
 * des Nachladens zeigen Skeleton-Zeilen den Platz (F-DES-08). Die Zeilenauswahl
 * (Checkbox) haelt nur lokalen Zustand - eine Auswahlleiste mit Summe und Batch
 * folgt in M6. Ein Klick auf eine Zeile navigiert zur Detailroute des Kontos bzw.
 * der Gruppe.
 *
 * Der virtuelle Bereich liegt nicht oben im Scrollbereich (Kopf, Auftraege und
 * Vormerkungen stehen davor); der Abstand wird als `scrollMargin` gemessen
 * (F-BUC-06).
 */

import { useVirtualizer } from '@tanstack/react-virtual'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router'

import { ApiError } from '../../api/client'
import type { TransactionRow as TransactionListRow } from '../../api/types'
import { Skeleton } from '../../components/ui/Skeleton'
import { useIsTouch } from '../../components/ui/hooks/useIsTouch'
import { formatAmount, formatDate } from '../../lib/format'
import { EmptyTransactions } from '../empty/EmptyTransactions'
import { OrdersSection } from '../orders/OrdersSection'
import { PendingSection } from './PendingSection'
import { TransactionRow } from './TransactionRow'
import { TransactionsHeader } from './TransactionsHeader'
import { flattenPages, useTransactionList, type TransactionScope } from './useTransactionList'

export interface TransactionListProps {
  scope: TransactionScope
  /** Kontokennzeichnung je Zeile in der Gruppenansicht (F-BUC-05). */
  showAccountName?: boolean
}

/** Zeilen vor dem Listenende, ab denen die naechste Seite geladen wird (F-BUC-06). */
const LOAD_MORE_THRESHOLD = 5

/** Zahl der Platzhalter-Zeilen waehrend des Nachladens (F-DES-08). */
const SKELETON_ROWS = 6

/** Geschaetzte Zeilenhoehe in Pixeln, getrennt nach Eingabemodus (F-MOB-03). */
function estimateSize(isTouch: boolean, isDay: boolean): number {
  if (isDay) {
    return isTouch ? 48 : 36
  }
  return isTouch ? 64 : 56
}

/** Ladeplatzhalter in Form des spaeteren Inhalts (F-DES-08). */
function ListSkeleton() {
  return (
    <div data-testid="transaction-list-loading" aria-hidden="true" className="flex flex-col gap-3 p-4">
      <div className="flex items-center gap-3">
        <Skeleton circle className="size-10" />
        <div className="flex flex-col gap-2">
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-4 w-24" />
        </div>
      </div>
      <ul className="flex flex-col gap-2">
        {[0, 1, 2, 3, 4, 5].map((index) => (
          <li key={index}>
            <Skeleton className="h-12 touch:h-16" />
          </li>
        ))}
      </ul>
    </div>
  )
}

export function TransactionList({ scope, showAccountName = false }: TransactionListProps) {
  const navigate = useNavigate()
  const isTouch = useIsTouch()
  const { data, isPending, error, fetchNextPage, hasNextPage, isFetchingNextPage } =
    useTransactionList(scope)
  const [selected, setSelected] = useState<ReadonlySet<number>>(() => new Set<number>())

  const toggle = useCallback((id: number, checked: boolean) => {
    setSelected((previous) => {
      const next = new Set(previous)
      if (checked) {
        next.add(id)
      } else {
        next.delete(id)
      }
      return next
    })
  }, [])

  const open = useCallback(
    (row: TransactionListRow) => {
      const base = scope.kind === 'account' ? `/konten/${scope.id}` : `/gruppen/${scope.id}`
      navigate(`${base}/buchung/${row.id}`)
    },
    [navigate, scope.kind, scope.id],
  )

  const items = useMemo(() => (data === undefined ? [] : flattenPages(data.pages)), [data])
  const loadedRows = useMemo(
    () => items.reduce((count, item) => (item.type === 'row' ? count + 1 : count), 0),
    [items],
  )
  const loadedDays = items.length - loadedRows

  const scrollRef = useRef<HTMLDivElement>(null)
  const listRef = useRef<HTMLDivElement>(null)
  const [scrollMargin, setScrollMargin] = useState(0)
  const skeletonCount = isFetchingNextPage ? SKELETON_ROWS : 0

  // Abstand vom Scrollbereich zum virtuellen Bereich (Kopf, Auftraege und
  // Vormerkungen stehen davor); nach jeder Daten-/Eingabemode-Aenderung messen.
  useLayoutEffect(() => {
    const scrollEl = scrollRef.current
    const listEl = listRef.current
    if (scrollEl === null || listEl === null) {
      return
    }
    const offset =
      listEl.getBoundingClientRect().top - scrollEl.getBoundingClientRect().top + scrollEl.scrollTop
    setScrollMargin((previous) => (Math.abs(previous - offset) < 0.5 ? previous : offset))
  }, [items, isTouch])

  // `useVirtualizer` liefert Funktionen, die der React-Compiler nicht sicher
  // memoisieren kann (react-hooks/incompatible-library). Die Bibliothek ist mit
  // D6 gesetzt; der Hinweis ist beabsichtigt.
  // eslint-disable-next-line react-hooks/incompatible-library
  const virtualizer = useVirtualizer({
    count: items.length + skeletonCount,
    getScrollElement: () => scrollRef.current,
    estimateSize: (index) =>
      index < items.length ? estimateSize(isTouch, items[index].type === 'day') : estimateSize(isTouch, false),
    overscan: 12,
    scrollMargin,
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

  if (isPending) {
    return <ListSkeleton />
  }
  if (error !== null) {
    const message =
      error instanceof ApiError ? error.message : 'Die Buchungen konnten nicht geladen werden.'
    return (
      <div role="alert" data-testid="transaction-list-error" className="p-4 text-body text-error">
        {message}
      </div>
    )
  }
  if (data === undefined) {
    return <ListSkeleton />
  }

  const first = data.pages[0]
  const pendingItems = first.pending?.items.length ?? 0
  const isEmpty = first.days.length === 0 && pendingItems === 0
  const currency = first.head.currency

  return (
    <div data-testid="transaction-list" className="flex h-full min-h-0 flex-col">
      <div
        ref={scrollRef}
        data-testid="transaction-scroll"
        data-loaded-rows={loadedRows}
        data-loaded-days={loadedDays}
        className="min-h-0 flex-1 overflow-y-auto pb-[calc(var(--spacing)*6+env(safe-area-inset-bottom))]"
      >
        <TransactionsHeader head={first.head} />
        <OrdersSection />
        {first.pending !== null && first.pending.total_count > 0 ? (
          <PendingSection
            section={first.pending}
            currency={currency}
            selected={selected}
            onSelectChange={toggle}
            onOpen={open}
            showAccountName={showAccountName}
          />
        ) : null}
        {isEmpty ? <EmptyTransactions /> : null}

        <div data-testid="transaction-virtual" style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
          {virtualItems.map((virtualItem) => {
            const index = virtualItem.index
            const style = {
              position: 'absolute' as const,
              top: 0,
              left: 0,
              width: '100%',
              transform: `translateY(${virtualItem.start - scrollMargin}px)`,
            }

            if (index >= items.length) {
              return (
                <div key={`skeleton-${index}`} style={style} data-index={index} ref={virtualizer.measureElement}>
                  <div
                    data-testid="transaction-row-loading"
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

            const item = items[index]
            if (item.type === 'day') {
              return (
                <section
                  key={`day-${item.day}`}
                  data-index={index}
                  ref={virtualizer.measureElement}
                  data-testid="day-group"
                  aria-label={formatDate(item.day)}
                  className="border-b border-line"
                  style={style}
                >
                  <div className="flex items-center justify-between gap-2 bg-surface-2 px-4 py-1.5 touch:min-h-12">
                    <span data-testid="day-date" className="text-small font-semibold text-text-primary">
                      {formatDate(item.day)}
                    </span>
                    <span className="flex items-center gap-2 text-small text-text-secondary">
                      <span data-testid="day-sum">({formatAmount(item.sumCents, currency)})</span>
                      <span data-testid="day-balance" className="amount-nums">
                        {formatAmount(item.balanceEndCents, currency)}
                      </span>
                    </span>
                  </div>
                </section>
              )
            }

            return (
              <ul key={`row-${item.row.id}`} data-index={index} ref={virtualizer.measureElement} style={style}>
                <TransactionRow
                  row={item.row}
                  selected={selected.has(item.row.id)}
                  onSelectChange={toggle}
                  onOpen={open}
                  accountName={showAccountName ? item.row.account_name : null}
                />
              </ul>
            )
          })}
        </div>
      </div>
    </div>
  )
}
