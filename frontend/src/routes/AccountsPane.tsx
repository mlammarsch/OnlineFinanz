import { useQuery } from '@tanstack/react-query'

import { apiGet } from '../api/client'
import { queryKeys } from '../api/keys'
import type { AppInfo } from '../api/types'
import { Button } from '../components/ui/Button'
import { Skeleton } from '../components/ui/Skeleton'
import { StartPage } from '../features/empty/StartPage'

/**
 * Kontenbereich: Startseite ohne Konten (F-UI-05), sonst die Kontenliste.
 *
 * Solange kein Konto eingerichtet ist (`GET /api/app-info` -> `has_accounts ===
 * false`) erscheint statt der leeren Liste die Startseite mit den drei
 * Einstiegen aus F-UI-05 (`StartPage`). Der Entwicklungsmodus aus derselben
 * Antwort steuert dort die zusaetzliche Demo-Aktion.
 *
 * Die eigentliche Kontenliste (Gesamtsaldo, Kontokarten, auf-/zuklappbare
 * Gruppen; F-KTO-01..03, F-UI-01) folgt mit T-127; bis dahin zeigt der
 * Nicht-Leer-Fall den Platzhalter in Form des spaeteren Inhalts (Skeleton,
 * F-DES-08). Nur Design-Tokens (F-DES-09).
 */
export default function AccountsPane() {
  const appInfoQuery = useQuery({
    queryKey: queryKeys.appInfo(),
    queryFn: ({ signal }) => apiGet<AppInfo>('/api/app-info', { signal }),
  })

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

  // Kontenliste folgt mit T-127; bis dahin der Platzhalter in Form des
  // spaeteren Inhalts (F-DES-08).
  return (
    <div className="flex h-full flex-col gap-3 p-4" aria-label="Konten" aria-hidden="true">
      <div className="h-6 w-24 animate-pulse rounded-control bg-surface-2" />
      <div className="h-8 w-40 animate-pulse rounded-control bg-surface-2" />
      <ul className="flex flex-col gap-3">
        {[0, 1, 2, 3].map((index) => (
          <li key={index} className="h-16 animate-pulse rounded-card bg-surface-2 touch:h-18" />
        ))}
      </ul>
    </div>
  )
}
