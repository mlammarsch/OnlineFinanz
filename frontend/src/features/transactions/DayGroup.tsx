/**
 * Tagesgruppe der Buchungsliste (F-BUC-03).
 *
 * Kopf mit Datum (TT.MM.JJJJ), Tagessumme in Klammern und Saldo am Tagesende.
 * Die Tagesgruppen sind bereits absteigend sortiert (Service, T-093); die
 * Anzeige aendert die Reihenfolge nicht.
 */

import { formatAmount, formatDate } from '../../lib/format'
import type { TransactionDay, TransactionRow as TransactionListRow } from '../../api/types'
import { TransactionRow } from './TransactionRow'

export interface DayGroupProps {
  group: TransactionDay
  currency: string
  selected: ReadonlySet<number>
  onSelectChange: (id: number, checked: boolean) => void
  onOpen: (row: TransactionListRow) => void
  showAccountName: boolean
}

export function DayGroup({ group, currency, selected, onSelectChange, onOpen, showAccountName }: DayGroupProps) {
  return (
    <section data-testid="day-group" aria-label={formatDate(group.day)} className="border-b border-line">
      <div className="flex items-center justify-between gap-2 bg-surface-2 px-4 py-1.5 touch:min-h-12">
        <span data-testid="day-date" className="text-small font-semibold text-text-primary">
          {formatDate(group.day)}
        </span>
        <span className="flex items-center gap-2 text-small text-text-secondary">
          <span data-testid="day-sum">({formatAmount(group.sum_cents, currency)})</span>
          <span data-testid="day-balance" className="amount-nums">
            {formatAmount(group.balance_end_cents, currency)}
          </span>
        </span>
      </div>
      <ul>
        {group.transactions.map((row) => (
          <TransactionRow
            key={row.id}
            row={row}
            selected={selected.has(row.id)}
            onSelectChange={onSelectChange}
            onOpen={onOpen}
            accountName={showAccountName ? row.account_name : null}
          />
        ))}
      </ul>
    </section>
  )
}
