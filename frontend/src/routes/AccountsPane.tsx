import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router'

import { apiGet } from '../api/client'
import { queryKeys } from '../api/keys'
import type { AppInfo } from '../api/types'
import { Button } from '../components/ui/Button'
import { Skeleton } from '../components/ui/Skeleton'
import { AccountCard } from '../features/accounts/AccountCard'
import { AccountsHeader } from '../features/accounts/AccountsHeader'
import { GroupCard } from '../features/accounts/GroupCard'
import { useAccounts, useGroups } from '../features/accounts/useAccounts'
import { StartPage } from '../features/empty/StartPage'

/**
 * Kontenbereich (F-UI-01, F-UI-05, F-KTO-01..03).
 *
 * Ohne Konto (`GET /api/app-info` -> `has_accounts === false`) erscheint die
 * Startseite mit den drei Einstiegen aus F-UI-05 (`StartPage`, T-136); der
 * Entwicklungsmodus aus derselben Antwort steuert dort die zusaetzliche
 * Demo-Aktion.
 *
 * Sind Konten vorhanden, zeigt der Bereich die Kontenliste (T-127): den
 * Gesamtsaldo im Kopf (`AccountsHeader`, F-KTO-02), die Konten ohne Gruppe als
 * `AccountCard` und je Gruppe eine `GroupCard` mit auf-/zuklappbaren Mitgliedern
 * (F-KTO-03, F-UI-01). Klick auf eine Karte navigiert zu `/konten/{id}`, Klick
 * auf einen Gruppenkopf zu `/gruppen/{id}`.
 *
 * Beim Laden zeigen Skeletons die spaetere Form (F-DES-08); ein Ladefehler wird
 * mit Klartext und einer Wiederholung gemeldet. Nur Design-Tokens (F-DES-09).
 */
export default function AccountsPane() {
  const appInfoQuery = useQuery({
    queryKey: queryKeys.appInfo(),
    queryFn: ({ signal }) => apiGet<AppInfo>('/api/app-info', { signal }),
  })
  const { accountId, groupId } = useParams()
  const accountsQuery = useAccounts()
  const groupsQuery = useGroups()

  if (appInfoQuery.isPending) {
    return (
      <div className="flex h-full flex-col gap-3 p-4" aria-label="Konten">
        <Skeleton className="h-6 w-24" />
        <Skeleton className="h-8 w-40" />
        <ul className="flex flex-col gap-3" aria-hidden="true">
          {[0, 1, 2, 3].map((index) => (
            <li key={index}>
              <Skeleton className="h-16 touch:h-18" />
            </li>
          ))}
        </ul>
      </div>
    )
  }

  if (appInfoQuery.isError || appInfoQuery.data === undefined) {
    return (
      <div className="flex h-full flex-col gap-3 p-4" aria-label="Konten">
        <p className="text-body text-text-secondary">Die Konten konnten nicht geladen werden.</p>
        <Button
          variant="secondary"
          onClick={() => {
            void appInfoQuery.refetch()
          }}
        >
          Erneut versuchen
        </Button>
      </div>
    )
  }

  if (!appInfoQuery.data.has_accounts) {
    return <StartPage devMode={appInfoQuery.data.dev_mode} />
  }

  if (accountsQuery.isPending || groupsQuery.isPending) {
    return (
      <div className="flex h-full flex-col gap-3 p-4" aria-label="Konten">
        <Skeleton className="h-6 w-24" />
        <Skeleton className="h-8 w-40" />
        <ul className="flex flex-col gap-3">
          {[0, 1, 2, 3].map((index) => (
            <li key={index}>
              <Skeleton className="h-16 touch:h-18" />
            </li>
          ))}
        </ul>
      </div>
    )
  }

  if (accountsQuery.isError || groupsQuery.isError || accountsQuery.data === undefined) {
    return (
      <div className="flex h-full flex-col gap-3 p-4" aria-label="Konten">
        <p className="text-body text-text-secondary">Die Konten konnten nicht geladen werden.</p>
        <Button
          variant="secondary"
          onClick={() => {
            void accountsQuery.refetch()
            void groupsQuery.refetch()
          }}
        >
          Erneut versuchen
        </Button>
      </div>
    )
  }

  const activeAccountId = accountId === undefined ? null : Number(accountId)
  const activeGroupId = groupId === undefined ? null : Number(groupId)
  const accounts = accountsQuery.data.items
  const groups = groupsQuery.data?.items ?? []
  const ungrouped = accounts.filter((account) => account.group_id === null)

  return (
    <div className="flex h-full flex-col gap-4 p-4">
      <AccountsHeader total={accountsQuery.data.total} />
      <ul className="flex flex-col gap-3">
        {ungrouped.map((account) => (
          <li key={account.id} className="list-none">
            <AccountCard account={account} active={account.id === activeAccountId} />
          </li>
        ))}
        {groups.map((group) => (
          <GroupCard
            key={group.id}
            group={group}
            accounts={accounts}
            active={group.id === activeGroupId}
          />
        ))}
      </ul>
    </div>
  )
}
