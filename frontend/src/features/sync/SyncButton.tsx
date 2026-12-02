/**
 * Sync-Symbol im Kontenkopf (T-151; F-SYN-01/08/07).
 *
 * Ein Klick startet den Batch-Sync (F-SYN-01): Fuer jeden Bankzugang mit
 * aktiven FinTS-Konten sendet die Komponente genau einen Aufruf
 * ``POST /api/sync`` mit ``bank_access_id``. Verlangt ein Zugang eine PIN
 * (``store_pin=false``, F-SYN-08), sammelt sie die PIN vorher im
 * {@link PinDialog} im Arbeitsspeicher und sendet sie nur im Anfragekoerper.
 * Laufende Jobs zeigt {@link SyncStatus} (Fortschrittsbalken statt Drehsymbol,
 * F-DES-08); beim Abschluss erscheint ein Hinweis mit dem Klartext aus dem
 * Fehler-Mapping (F-SYN-05/07), und Konten-/Buchungsabfragen werden neu geladen.
 *
 * Ein zweiter Anstoss desselben Zugangs erhaelt serverseitig den laufenden Job
 * (F-SYN-11) und wird hier nicht doppelt verfolgt (Dedupe ueber die Job-ID).
 */

import { useQueryClient } from '@tanstack/react-query'
import { RefreshCw } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'

import { queryKeys } from '../../api/keys'
import type { BankAccess, SyncJob } from '../../api/types'
import { IconButton } from '../../components/ui/IconButton'
import { useToast } from '../../components/ui/Toast'
import { PinDialog } from './PinDialog'
import { SyncStatus } from './SyncStatus'
import {
  bankAccessHasActiveAccounts,
  bankAccessNeedsPin,
  isSyncJobActive,
  syncJobText,
  syncJobTone,
} from './syncModel'
import { startBatchSyncRequest, syncErrorMessage, useBankAccesses, useSyncJobs } from './useSyncJobs'

export function SyncButton() {
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const accessesQuery = useBankAccesses()
  const [jobIds, setJobIds] = useState<string[]>([])
  const [pinQueue, setPinQueue] = useState<BankAccess[]>([])
  const reported = useRef<Set<string>>(new Set())
  const jobs = useSyncJobs(jobIds)

  // Abschluss melden und die betroffenen Abfragen neu laden (F-SYN-05/07).
  useEffect(() => {
    for (const job of jobs) {
      if (isSyncJobActive(job.status) || reported.current.has(job.job_id)) {
        continue
      }
      reported.current.add(job.job_id)
      showToast(syncJobText(job), syncJobTone(job))
      void queryClient.invalidateQueries({ queryKey: queryKeys.accounts.root })
      void queryClient.invalidateQueries({ queryKey: queryKeys.transactions.root })
      void queryClient.invalidateQueries({ queryKey: queryKeys.standingOrders.root })
      void queryClient.invalidateQueries({ queryKey: queryKeys.reconciliation.root })
    }
  }, [jobs, showToast, queryClient])

  const track = useCallback((job: SyncJob) => {
    setJobIds((previous) => (previous.includes(job.job_id) ? previous : [...previous, job.job_id]))
  }, [])

  const startAccess = useCallback(
    async (access: BankAccess, pin?: string) => {
      try {
        track(await startBatchSyncRequest(access.id, pin))
      } catch (error) {
        showToast(syncErrorMessage(error), 'error')
      }
    },
    [track, showToast],
  )

  const startBatch = useCallback(() => {
    const accesses = (accessesQuery.data?.items ?? []).filter(bankAccessHasActiveAccounts)
    if (accesses.length === 0) {
      showToast('Es gibt keinen Bankzugang mit aktiven FinTS-Konten.', 'info')
      return
    }
    for (const access of accesses.filter((item) => !bankAccessNeedsPin(item))) {
      void startAccess(access)
    }
    setPinQueue(accesses.filter(bankAccessNeedsPin))
  }, [accessesQuery.data, startAccess, showToast])

  const submitPin = useCallback(
    (pin: string) => {
      const [current, ...rest] = pinQueue
      if (current !== undefined) {
        void startAccess(current, pin)
      }
      setPinQueue(rest)
    },
    [pinQueue, startAccess],
  )

  return (
    <>
      <IconButton
        label="Alle Konten synchronisieren"
        data-testid="sync-button"
        onClick={startBatch}
        disabled={accessesQuery.isPending}
      >
        <RefreshCw aria-hidden="true" className="size-5" />
      </IconButton>
      <SyncStatus jobs={jobs} />
      <PinDialog
        open={pinQueue.length > 0}
        accessName={pinQueue[0]?.bank_name ?? ''}
        onSubmit={submitPin}
        onOpenChange={(open) => {
          if (!open) {
            setPinQueue([])
          }
        }}
      />
    </>
  )
}
