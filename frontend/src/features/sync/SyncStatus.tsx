/**
 * Laufender Sync am Konto (T-151; F-SYN-07, F-DES-08).
 *
 * Zeigt fuer jeden aktiven Job einen pulsierenden Fortschrittsbalken und die
 * betroffenen Konten - bewusst keinen Drehknopf (F-DES-08: Platzhalter statt
 * Drehsymbol; die Pulse-Animation entfaellt bei "Bewegung reduzieren"). Die
 * Kontonamen kommen aus der vorhandenen Kontenabfrage; die Komponente rendert
 * nichts, wenn kein Job laeuft. Nur Design-Tokens (F-DES-09).
 */

import type { SyncJob } from '../../api/types'
import { useAccounts } from '../accounts/useAccounts'
import { isSyncJobActive, syncStatusLabel } from './syncModel'

export interface SyncStatusProps {
  /** Beobachtete Jobs; nur aktive werden angezeigt. */
  jobs: readonly SyncJob[]
}

export function SyncStatus({ jobs }: SyncStatusProps) {
  const accountsQuery = useAccounts()
  const active = jobs.filter((job) => isSyncJobActive(job.status))

  if (active.length === 0) {
    return null
  }

  const nameById = new Map((accountsQuery.data?.items ?? []).map((account) => [account.id, account.name]))

  return (
    <div data-testid="sync-status" aria-live="polite" className="flex flex-col gap-1">
      {active.map((job) => {
        const names = job.account_ids.map((id) => nameById.get(id) ?? `Konto ${id}`)
        return (
          <div key={job.job_id} className="flex flex-col gap-1">
            <div
              role="progressbar"
              aria-label={syncStatusLabel(job.status)}
              className="h-1 w-full overflow-hidden rounded-pill bg-surface-3"
            >
              <span className="block h-full w-1/2 rounded-pill bg-accent motion-safe:animate-pulse" />
            </div>
            <span className="text-small text-text-secondary">
              {syncStatusLabel(job.status)}: {names.join(', ')}
            </span>
          </div>
        )
      })}
    </div>
  )
}
