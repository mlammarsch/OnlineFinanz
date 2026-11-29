/**
 * Buchungsliste: Kopf, Auftrags-Einschub, Vormerkungen und Tagesgruppen
 * (F-BUC-01..05).
 *
 * Die Komponente nimmt einen Bereich `{kind, id}` und rendert die ersten Seite
 * der Liste. Die Zeilenauswahl (Checkbox) haelt nur lokalen Zustand - eine
 * Auswahlleiste mit Summe und Batch folgt in M6. Ein Klick auf eine Zeile
 * navigiert zur Detailroute des Kontos bzw. der Gruppe.
 */

import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router'

import { ApiError } from '../../api/client'
import type { TransactionRow as TransactionListRow } from '../../api/types'
import { Skeleton } from '../../components/ui/Skeleton'
import { EmptyTransactions } from '../empty/EmptyTransactions'
import { OrdersSection } from '../orders/OrdersSection'
import { DayGroup } from './DayGroup'
import { PendingSection } from './PendingSection'
import { TransactionsHeader } from './TransactionsHeader'
import { useTransactionList, type TransactionScope } from './useTransactionList'

export interface TransactionListProps {
  scope: TransactionScope
  /** Kontokennzeichnung je Zeile in der Gruppenansicht (F-BUC-05). */
  showAccountName?: boolean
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
  const { data, isPending, error } = useTransactionList(scope)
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

  const pendingItems = data.pending?.items.length ?? 0
  const isEmpty = data.days.length === 0 && pendingItems === 0

  return (
    <div data-testid="transaction-list" className="flex flex-col">
      <TransactionsHeader head={data.head} />
      <OrdersSection />
      {data.pending !== null && data.pending.total_count > 0 ? (
        <PendingSection
          section={data.pending}
          currency={data.head.currency}
          selected={selected}
          onSelectChange={toggle}
          onOpen={open}
          showAccountName={showAccountName}
        />
      ) : null}
      {isEmpty ? <EmptyTransactions /> : null}
      {data.days.map((day) => (
        <DayGroup
          key={day.day}
          group={day}
          currency={data.head.currency}
          selected={selected}
          onSelectChange={toggle}
          onOpen={open}
          showAccountName={showAccountName}
        />
      ))}
    </div>
  )
}
