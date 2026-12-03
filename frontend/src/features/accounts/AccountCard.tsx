import { Clock, MoreVertical } from 'lucide-react'
import { Link, useNavigate } from 'react-router'

import type { AccountSummary } from '../../api/types'
import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { Amount } from '../../components/ui/Amount'
import { BankAvatar } from '../../components/ui/BankAvatar'
import { Card } from '../../components/ui/Card'
import { IconButton } from '../../components/ui/IconButton'
import { cn, focusRing } from '../../components/ui/focusRing'
import { formatDateTime, formatIban } from '../../lib/format'
import { toAdaptiveMenuItems } from './accountsMenuEntries'
import { useAccountMenuEntries } from './accountMenuEntries'

/**
 * Kontokarte der Kontenliste (F-KTO-01, F-UI-01, F-DES-*).
 *
 * Zeigt Bankkennzeichen (`BankAvatar`), Namen, die **volle** IBAN in
 * Vierergruppen (Owner-Freigabe 2026-11-29, F-KTO-01), die Zeit des letzten
 * Syncs und den Saldo. Die aktive Karte ist hervorgehoben (Akzentrand ueber die
 * `Card`). Der Inhalt ist ein Link auf `/konten/{id}` (F-MOB-05: eigener
 * Verlaufseintrag); daneben steht der Ausloeser des Kontomenues "..." (T-167,
 * Eintraege aus `accountMenuEntries.ts`). Im Touch-Modus mindestens 72 px hoch
 * (F-MOB-02/03). Nur Design-Tokens (F-DES-09); keine Funktion nur per Mouseover
 * (F-MOB-09).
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

/**
 * Kontomenue "..." der Karte (T-167).
 *
 * Die Eintraege kommen aus `accountMenuEntries.ts`; der Ausloeser erscheint nur,
 * wenn die Registry Eintraege hat (keine tote Schaltflaeche). In T-167 ist die
 * Liste noch leer, deshalb ist der Ausloeser unsichtbar; T-168/T-171/T-180
 * fuellen ihn. Im Touch-Modus immer sichtbar (F-MOB-09).
 */
function AccountMenu({ accountId, name }: { accountId: number; name: string }) {
  const navigate = useNavigate()
  const entries = useAccountMenuEntries(accountId)
  if (entries.length === 0) {
    return null
  }
  return (
    <AdaptiveMenu
      label={`Aktionen fuer ${name}`}
      trigger={
        <IconButton label={`Aktionen fuer ${name}`} data-testid="account-menu">
          <MoreVertical aria-hidden="true" className="size-5" />
        </IconButton>
      }
      items={toAdaptiveMenuItems(entries, navigate)}
    />
  )
}

export function AccountCard({ account, active = false }: AccountCardProps) {
  return (
    <Card active={active} className="flex items-stretch gap-1">
      <Link
        to={`/konten/${account.id}`}
        aria-current={active ? 'true' : undefined}
        className={cn('flex min-w-0 flex-1 items-center gap-3 rounded-control touch:min-h-18', focusRing)}
      >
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
      </Link>
      <AccountMenu accountId={account.id} name={account.name} />
    </Card>
  )
}
