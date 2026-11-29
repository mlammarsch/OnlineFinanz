/**
 * Bereich "Vorgemerkte Buchungen" (F-BUC-02).
 *
 * Steht oben in der Liste und zeigt die Vormerkungen mit Summe und dem Saldo
 * inklusive Vormerkungen. Der Bereich erscheint nur auf der ersten Seite (ohne
 * Cursor) und nur, wenn es Vormerkungen gibt.
 */

import { Amount } from '../../components/ui/Amount'
import type { PendingSection as PendingSectionData, TransactionRow as TransactionListRow } from '../../api/types'
import { TransactionRow } from './TransactionRow'

export interface PendingSectionProps {
  section: PendingSectionData
  currency: string
  selected: ReadonlySet<number>
  onSelectChange: (id: number, checked: boolean) => void
  onOpen: (row: TransactionListRow) => void
  showAccountName: boolean
}

export function PendingSection({
  section,
  currency,
  selected,
  onSelectChange,
  onOpen,
  showAccountName,
}: PendingSectionProps) {
  return (
    <section data-testid="pending-section" aria-label="Vorgemerkte Buchungen" className="border-b border-line">
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 bg-surface-2 px-4 py-2">
        <h3 className="text-small font-semibold uppercase text-text-secondary">Vorgemerkte Buchungen</h3>
        <div className="flex items-center gap-x-3 text-small text-text-secondary">
          <span className="flex items-center gap-1">
            Summe
            <span data-testid="pending-sum">
              <Amount cents={section.sum_cents} currency={currency} />
            </span>
          </span>
          <span className="flex items-center gap-1">
            Saldo inkl. Vormerkungen
            <span data-testid="pending-balance">
              <Amount cents={section.balance_with_pending_cents} currency={currency} />
            </span>
          </span>
        </div>
      </div>
      <ul>
        {section.items.map((row) => (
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
