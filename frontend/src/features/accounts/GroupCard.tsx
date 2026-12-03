import * as CollapsiblePrimitive from '@radix-ui/react-collapsible'
import { ChevronDown, ChevronRight, MoreVertical } from 'lucide-react'
import { useCallback, useState } from 'react'
import { Link, useNavigate } from 'react-router'

import type { AccountSummary, GroupMember, GroupView } from '../../api/types'
import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { Amount } from '../../components/ui/Amount'
import { IconButton } from '../../components/ui/IconButton'
import { cn, focusRing } from '../../components/ui/focusRing'
import { AccountCard } from './AccountCard'
import { toAdaptiveMenuItems } from './accountsMenuEntries'
import { useGroupMenuEntries } from './groupMenuEntries'

/**
 * Kontengruppe der Kontenliste (F-KTO-03, F-UI-01).
 *
 * Der Gruppenkopf zeigt gestapelte Bankkennzeichen (bis zu drei, dann `+N`),
 * Namen, Kontenzahl und Summe; ein Klick auf den Kopf navigiert zu
 * `/gruppen/{id}` (F-MOB-05). Ein eigener Umschalter klappt die Mitglieder auf
 * und zu; der Zustand liegt je Gruppe in `localStorage` und ueberlebt einen
 * Neustart (wie das Theme, F-UI-02). Die Summe folgt der Fremdwaehrungsregel
 * (Fremdwaehrung getrennt, nicht addiert, T-088-Regel); aufgeklappt erscheinen
 * die Mitglieder als `AccountCard`. Nur Design-Tokens (F-DES-09); der Umschalter
 * ist immer sichtbar, keine Funktion nur per Mouseover (F-MOB-09).
 */
export interface GroupCardProps {
  group: GroupView
  /** Alle Konten der Liste, um Mitgliedskarten aufzuloesen. */
  accounts: AccountSummary[]
  /** Hebt die Gruppe der aktuell geoeffneten Route hervor. */
  active?: boolean
}

const STORAGE_PREFIX = 'finue.accounts.group.'

/** Schluessel der Aufklapp-Wahl einer Gruppe in `localStorage`. */
function storageKey(groupId: number): string {
  return `${STORAGE_PREFIX}${groupId}`
}

/** Ob eine Gruppe aufgeklappt ist; Standard ist aufgeklappt (F-KTO-03). */
function readExpanded(groupId: number): boolean {
  if (typeof window === 'undefined') {
    return true
  }
  try {
    const stored = window.localStorage.getItem(storageKey(groupId))
    return stored === null ? true : stored === '1'
  } catch {
    // Privater Modus oder gesperrter Speicher: Standard bleibt.
    return true
  }
}

/** Merkt sich den Aufklapp-Zustand einer Gruppe (F-KTO-03). */
function writeExpanded(groupId: number, open: boolean): void {
  try {
    window.localStorage.setItem(storageKey(groupId), open ? '1' : '0')
  } catch {
    // Speichern nicht moeglich: der Zustand gilt dann nur fuer diese Sitzung.
  }
}

/** Gestapelte Bankkennzeichen der Mitglieder; ohne Icon eine neutrale Flaeche. */
function StackedAvatars({ members }: { members: GroupMember[] }) {
  const visible = members.slice(0, 3)
  const rest = members.length - visible.length
  return (
    <span className="flex shrink-0 items-center">
      {visible.map((member, index) => (
        <span
          key={member.id}
          aria-hidden="true"
          className={cn(
            'flex size-5 items-center justify-center overflow-hidden rounded-pill border-2 border-surface-1 bg-surface-3',
            index > 0 && '-ml-2',
          )}
        >
          {member.icon_url === null ? null : (
            <img src={member.icon_url} alt="" className="size-full object-contain" />
          )}
        </span>
      ))}
      {rest > 0 ? <span className="ml-1 text-small text-text-secondary">+{rest}</span> : null}
    </span>
  )
}

/**
 * Gruppenmenue "..." am Gruppenkopf (T-167).
 *
 * Die Eintraege kommen aus `groupMenuEntries.ts`; der Ausloeser erscheint nur,
 * wenn die Registry Eintraege hat (keine tote Schaltflaeche). In T-167 ist die
 * Liste noch leer, deshalb ist der Ausloeser unsichtbar; T-169 fuellt ihn.
 * Immer sichtbar, keine Funktion nur per Mouseover (F-MOB-09).
 */
function GroupMenu({ groupId, name }: { groupId: number; name: string }) {
  const navigate = useNavigate()
  const entries = useGroupMenuEntries(groupId)
  if (entries.length === 0) {
    return null
  }
  return (
    <AdaptiveMenu
      label={`Aktionen fuer ${name}`}
      trigger={
        <IconButton label={`Aktionen fuer ${name}`} data-testid="group-menu">
          <MoreVertical aria-hidden="true" className="size-5" />
        </IconButton>
      }
      items={toAdaptiveMenuItems(entries, navigate)}
    />
  )
}

export function GroupCard({ group, accounts, active = false }: GroupCardProps) {
  const [open, setOpen] = useState(() => readExpanded(group.id))

  const handleOpenChange = useCallback(
    (next: boolean) => {
      setOpen(next)
      writeExpanded(group.id, next)
    },
    [group.id],
  )

  const members = group.member_ids
    .map((id) => accounts.find((account) => account.id === id))
    .filter((account): account is AccountSummary => account !== undefined)

  const countLabel = group.account_count === 1 ? '1 Konto' : `${group.account_count} Konten`

  return (
    <li className="list-none">
      <CollapsiblePrimitive.Root open={open} onOpenChange={handleOpenChange} className="flex flex-col gap-2">
        <div
          className={cn(
            'flex items-center gap-1 rounded-card border bg-surface-1 p-2 shadow-card',
            active ? 'border-accent' : 'border-line',
          )}
        >
          <Link
            to={`/gruppen/${group.id}`}
            className={cn('flex min-w-0 flex-1 items-center gap-2 rounded-control p-2 touch:min-h-12', focusRing)}
          >
            <StackedAvatars members={group.members} />
            <span className="flex min-w-0 flex-1 flex-col">
              <span className="truncate text-body font-semibold">{group.name}</span>
              <span className="text-small text-text-secondary">{countLabel}</span>
            </span>
            <Amount cents={group.amount_cents} currency={group.currency} size="normal" className="shrink-0" />
          </Link>
          <div className="flex items-center gap-2">
            <CollapsiblePrimitive.Trigger asChild>
              <IconButton label={`Gruppe ${group.name} auf- oder zuklappen`} aria-expanded={open}>
                {open ? (
                  <ChevronDown aria-hidden="true" className="size-5" />
                ) : (
                  <ChevronRight aria-hidden="true" className="size-5" />
                )}
              </IconButton>
            </CollapsiblePrimitive.Trigger>
            <GroupMenu groupId={group.id} name={group.name} />
          </div>
        </div>
        <CollapsiblePrimitive.Content
          className={cn(
            'grid grid-rows-[1fr] transition-[grid-template-rows] duration-[var(--duration-slow)] ease-[var(--ease-standard)]',
            'starting:grid-rows-[0fr] motion-reduce:transition-none',
          )}
        >
          <ul className="flex flex-col gap-2 overflow-hidden">
            {members.map((account) => (
              <li key={account.id} className="list-none">
                <AccountCard account={account} />
              </li>
            ))}
          </ul>
        </CollapsiblePrimitive.Content>
      </CollapsiblePrimitive.Root>
    </li>
  )
}
