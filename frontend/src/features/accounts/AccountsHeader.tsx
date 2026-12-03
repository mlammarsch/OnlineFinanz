import * as DropdownMenu from '@radix-ui/react-dropdown-menu'
import { Info, MoreVertical } from 'lucide-react'
import { useNavigate } from 'react-router'

import type { AccountTotal, TotalEntry } from '../../api/types'
import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { Amount } from '../../components/ui/Amount'
import { BottomSheet } from '../../components/ui/BottomSheet'
import { IconButton } from '../../components/ui/IconButton'
import { useIsTouch } from '../../components/ui/hooks/useIsTouch'
import { formatAmount } from '../../lib/format'
import { SyncButton } from '../sync/SyncButton'
import { toAdaptiveMenuItems, useAccountsMenuEntries } from './accountsMenuEntries'

/**
 * Kopf der Kontenliste (F-KTO-02, F-UI-01, F-DES-02).
 *
 * Zeigt die Ueberschrift `Konten` und den Gesamtsaldo in der groessten
 * Betragsstufe (`Amount` size `total`, 30 px). Eine Info-Schaltflaeche erklaert
 * per **Klick/Tippen** die Zusammensetzung (nie per Mouseover, F-MOB-09): auf
 * dem Desktop als Popover, im Touch-Modus als Bottom-Sheet (F-MOB-06). Nur
 * Design-Tokens (F-DES-09).
 */
export interface AccountsHeaderProps {
  total: AccountTotal
}

/** Liste eines Zusammensetzungsblocks (eingerechnet/nicht eingerechnet). */
function EntryList({ entries }: { entries: TotalEntry[] }) {
  return (
    <ul className="flex flex-col gap-1">
      {entries.map((entry) => (
        <li key={entry.id} className="flex items-center justify-between gap-3">
          <span className="min-w-0 truncate">{entry.name}</span>
          <span className="amount-nums shrink-0 text-text-secondary">
            {entry.amount_cents === null ? '\u2013' : formatAmount(entry.amount_cents, entry.currency)}
          </span>
        </li>
      ))}
    </ul>
  )
}

/** Inhalt des Info-Popovers: die Zusammensetzung des Gesamtsaldos (F-KTO-02). */
function TotalComposition({ total }: { total: AccountTotal }) {
  const hasDetails =
    total.included.length > 0 || total.excluded.length > 0 || total.foreign.length > 0
  if (!hasDetails) {
    return <p className="text-body text-text-secondary">Es sind noch keine Konten vorhanden.</p>
  }
  return (
    <div className="flex flex-col gap-3 text-body">
      <p className="text-small text-text-secondary">
        Der Gesamtsaldo summiert die eingerechneten Konten einer Waehrung; Fremdwaehrungen stehen
        getrennt.
      </p>
      {total.included.length > 0 ? (
        <section className="flex flex-col gap-1">
          <h3 className="text-small font-semibold text-text-secondary">Eingerechnet</h3>
          <EntryList entries={total.included} />
        </section>
      ) : null}
      {total.excluded.length > 0 ? (
        <section className="flex flex-col gap-1">
          <h3 className="text-small font-semibold text-text-secondary">Nicht eingerechnet</h3>
          <EntryList entries={total.excluded} />
        </section>
      ) : null}
      {total.foreign.length > 0 ? (
        <section className="flex flex-col gap-1">
          <h3 className="text-small font-semibold text-text-secondary">Fremdwaehrungen</h3>
          <ul className="flex flex-col gap-1">
            {total.foreign.map((bucket) => (
              <li key={bucket.currency} className="flex items-center justify-between gap-3">
                <span>{bucket.currency}</span>
                <span className="amount-nums shrink-0 text-text-secondary">
                  {formatAmount(bucket.amount_cents, bucket.currency)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  )
}

/**
 * Info-Schaltflaeche zum Gesamtsaldo (F-KTO-02, F-MOB-06/09).
 *
 * Desktop: Popover am Ausloeser; Touch: Bottom-Sheet. In beiden Faellen oeffnet
 * erst ein Klick bzw. Tippen - keine Funktion nur per Mouseover.
 */
function TotalInfo({ total }: { total: AccountTotal }) {
  const isTouch = useIsTouch()
  const trigger = (
    <IconButton label="Zusammensetzung des Gesamtsaldos">
      <Info aria-hidden="true" className="size-5" />
    </IconButton>
  )
  if (isTouch) {
    return (
      <BottomSheet title="Gesamtsaldo" trigger={trigger}>
        <div className="p-2">
          <TotalComposition total={total} />
        </div>
      </BottomSheet>
    )
  }
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>{trigger}</DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content
          align="start"
          sideOffset={4}
          aria-label="Zusammensetzung des Gesamtsaldos"
          className="z-50 w-72 rounded-card border border-line bg-surface-1 p-4 shadow-card"
        >
          <TotalComposition total={total} />
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  )
}

/**
 * Menue im Kontenkopf (F-UI-01, T-167).
 *
 * Die Eintraege kommen aus der Registry (`accountsMenuEntries.ts`); der erste
 * ist "Einstellungen". Der Ausloeser erscheint nur, wenn die Registry Eintraege
 * hat (keine tote Schaltflaeche). Desktop als Dropdown, Touch als Bottom-Sheet
 * ({@link AdaptiveMenu}, F-MOB-06).
 */
function AccountsMenu() {
  const navigate = useNavigate()
  const entries = useAccountsMenuEntries()
  if (entries.length === 0) {
    return null
  }
  return (
    <AdaptiveMenu
      label="Konten-Aktionen"
      trigger={
        <IconButton label="Weitere Aktionen" data-testid="accounts-menu">
          <MoreVertical aria-hidden="true" className="size-5" />
        </IconButton>
      }
      items={toAdaptiveMenuItems(entries, navigate)}
    />
  )
}

export function AccountsHeader({ total }: AccountsHeaderProps) {
  return (
    <header className="flex flex-col gap-1">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-balance font-semibold">Konten</h1>
        <div className="flex items-center gap-2">
          <SyncButton />
          <AccountsMenu />
        </div>
      </div>
      <div className="flex items-center gap-1">
        <Amount cents={total.amount_cents} currency={total.currency} size="total" />
        <TotalInfo total={total} />
      </div>
    </header>
  )
}
