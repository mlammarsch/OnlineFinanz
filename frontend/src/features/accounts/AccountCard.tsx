import { Clock } from 'lucide-react'
import { Link } from 'react-router'

import type { AccountSummary } from '../../api/types'
import { Amount } from '../../components/ui/Amount'
import { BankAvatar } from '../../components/ui/BankAvatar'
import { Card } from '../../components/ui/Card'
import { cn, focusRing } from '../../components/ui/focusRing'
import { formatDateTime, formatIban } from '../../lib/format'

/**
 * Kontokarte der Kontenliste (F-KTO-01, F-UI-01, F-DES-*).
 *
 * Zeigt Bankkennzeichen (`BankAvatar`), Namen, die **volle** IBAN in
 * Vierergruppen (Owner-Freigabe 2026-11-29, F-KTO-01), die Zeit des letzten
 * Syncs und den Saldo. Die aktive Karte ist hervorgehoben (Akzentrand ueber die
 * `Card`). Die ganze Karte ist ein Link auf `/konten/{id}` (F-MOB-05: eigener
 * Verlaufseintrag). Im Touch-Modus mindestens 72 px hoch (F-MOB-02/03). Nur
 * Design-Tokens (F-DES-09); keine Funktion nur per Mouseover (F-MOB-09).
 */
export interface AccountCardProps {
  account: AccountSummary
  /** Hebt die Karte der aktuell geoeffneten Route hervor (F-KTO-01). */
  active?: boolean
}

/** Beschriftung des letzten Syncs; ohne Zeitpunkt ein Klartext-Hinweis. */
function syncLabel(value: string | null): string {
  return value === null ? 'Noch nicht synchronisiert' : formatDateTime(value)
}

export function AccountCard({ account, active = false }: AccountCardProps) {
  return (
    <Link
      to={`/konten/${account.id}`}
      aria-current={active ? 'true' : undefined}
      className={cn('block rounded-card', focusRing)}
    >
      <Card active={active} className="flex items-center gap-3 touch:min-h-18">
        <BankAvatar name={account.name} iconUrl={account.icon_url} />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <span className="truncate text-body font-semibold">{account.name}</span>
          {account.iban === null ? null : (
            <span className="amount-nums truncate text-small text-text-secondary">
              {formatIban(account.iban)}
            </span>
          )}
          <span className="flex items-center gap-1 text-small text-text-secondary">
            <Clock aria-hidden="true" className="size-3.5" />
            {syncLabel(account.last_sync_at)}
          </span>
        </div>
        {account.balance_cents === null ? (
          <span className="text-body text-text-secondary" aria-label="Kein Saldo bekannt">
            &ndash;
          </span>
        ) : (
          <Amount cents={account.balance_cents} currency={account.currency} size="heading" />
        )}
      </Card>
    </Link>
  )
}
