/**
 * Kopf der Buchungsliste (F-BUC-01).
 *
 * Zeigt Bankkennzeichen, Kontoname (bzw. Gruppenname mit Kontenzahl), den Saldo
 * gross und den Tab "Buchungen". Nur Design-Tokens (F-DES-09); keine Farben,
 * Radien oder Abstaende als Literale.
 */

import { Amount } from '../../components/ui/Amount'
import { BankAvatar } from '../../components/ui/BankAvatar'
import type { TransactionListHead } from '../../api/types'

export interface TransactionsHeaderProps {
  head: TransactionListHead
}

export function TransactionsHeader({ head }: TransactionsHeaderProps) {
  return (
    <header
      data-testid="transactions-head"
      className="flex flex-col gap-3 border-b border-line bg-surface-1 px-4 pt-4"
    >
      <div className="flex items-center gap-3">
        <BankAvatar name={head.name} iconUrl={head.icon_url} />
        <div className="min-w-0 flex-1">
          <h2 className="truncate text-body font-semibold">{head.name}</h2>
          {head.account_count > 1 ? (
            <span className="text-small text-text-secondary">{head.account_count} Konten</span>
          ) : null}
        </div>
        <span data-testid="head-balance" className="shrink-0">
          <Amount cents={head.balance_cents} currency={head.currency} size="heading" />
        </span>
      </div>

      {/* Reiterleiste; in M5 gibt es nur die Buchungsansicht (weitere folgen). */}
      <div role="tablist" aria-label="Ansichten" className="flex gap-1">
        <button
          type="button"
          role="tab"
          aria-selected="true"
          className="rounded-control px-3 py-1 text-body font-semibold text-text-primary touch:min-h-12"
        >
          Buchungen
        </button>
      </div>
    </header>
  )
}
