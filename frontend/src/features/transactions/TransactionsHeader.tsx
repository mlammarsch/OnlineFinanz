/**
 * Kopf der Buchungsliste (F-BUC-01, F-BUC-05).
 *
 * Konto: Bankkennzeichen, Kontoname, Saldo gross und der Tab "Buchungen".
 * Gruppe (F-BUC-05): gestapelte Bankkennzeichen der Mitglieder, Gruppenname,
 * Kontenzahl und die Gruppensumme. Der Kopf der Buchungsliste traegt nur den
 * Gruppenbezug (`scope`, `id`, `name`, `account_count`, `balance_cents`); die
 * Mitgliedskennzeichen kommen daher aus der Gruppenliste (`GET /api/groups`)
 * ueber denselben Query-Key wie die Kontenliste, damit SSE-Ereignisse (F-UI-07)
 * dieselbe Ressource invalidieren.
 *
 * Nur Design-Tokens (F-DES-09); keine Farben, Radien oder Abstaende als
 * Literale. Keine Funktion nur per Mouseover (F-MOB-09).
 */

import { useQuery } from '@tanstack/react-query'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { GroupListResponse, GroupMember, TransactionListHead } from '../../api/types'
import { Amount } from '../../components/ui/Amount'
import { BankAvatar } from '../../components/ui/BankAvatar'
import { cn } from '../../components/ui/focusRing'
import { ReconciliationSummary } from '../reconciliation/ReconciliationSummary'
import type { TransactionScope } from './useTransactionList'

export interface TransactionsHeaderProps {
  head: TransactionListHead
}

/** Hoechstzahl gestapelter Kennzeichen; der Rest wird als "+N" gezaehlt (F-BUC-05). */
const MAX_STACKED_AVATARS = 3

/** Gestapelte Bankkennzeichen der Gruppenmitglieder (F-BUC-05). */
function StackedAvatars({ members }: { members: GroupMember[] }) {
  const visible = members.slice(0, MAX_STACKED_AVATARS)
  const rest = members.length - visible.length
  return (
    <span data-testid="group-avatars" className="flex shrink-0 items-center">
      {visible.map((member, index) => (
        <span
          key={member.id}
          data-testid="group-avatar"
          aria-hidden="true"
          className={cn(
            'flex size-10 items-center justify-center overflow-hidden rounded-pill border-2 border-surface-1 bg-surface-3',
            index > 0 && '-ml-3',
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

export function TransactionsHeader({ head }: TransactionsHeaderProps) {
  const isGroup = head.scope === 'group'
  const groupsQuery = useQuery({
    queryKey: queryKeys.groups.list(),
    queryFn: ({ signal }) => apiGet<GroupListResponse>('/api/groups', { signal }),
    enabled: isGroup,
  })
  const members = isGroup
    ? (groupsQuery.data?.items.find((group) => group.id === head.id)?.members ?? [])
    : []

  const countLabel = head.account_count === 1 ? '1 Konto' : `${head.account_count} Konten`

  // Der Kopf der Buchungsliste traegt nur den Bereich; die Kennzahlen der
  // Abstimmung (F-ABS-03) holt der Abstimmungskopf selbst ueber denselben
  // Bereich (die Liste teilt sich Konto und Gruppe, F-BUC-05).
  const reconciliationScope: TransactionScope = {
    kind: head.scope === 'group' ? 'group' : 'account',
    id: head.id,
  }

  return (
    <header
      data-testid="transactions-head"
      className="flex flex-col gap-3 border-b border-line bg-surface-1 px-4 pt-4"
    >
      <div className="flex items-center gap-3">
        {isGroup ? (
          <StackedAvatars members={members} />
        ) : (
          <BankAvatar name={head.name} iconUrl={head.icon_url} />
        )}
        <div className="min-w-0 flex-1">
          <h2 className="truncate text-body font-semibold">{head.name}</h2>
          {isGroup || head.account_count > 1 ? (
            <span data-testid="head-count" className="text-small text-text-secondary">
              {countLabel}
            </span>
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

      {/* Abstimmungskopf je Konto und Gruppe (F-ABS-03). */}
      <ReconciliationSummary scope={reconciliationScope} />
    </header>
  )
}
