/**
 * Datenzugriff und Aktionen des Sync-Anstosses (T-151; F-SYN-01/02/07/08/11).
 *
 * Der Anstoss entspricht dem Server-Vertrag aus T-112:
 *
 * - ``POST /api/sync`` mit ``bank_access_id`` startet den Batch-Sync genau eines
 *   Zugangs (F-SYN-01) und liefert den Job sofort zurueck (202). Ohne
 *   ``bank_access_id`` startet der Server alle Zugaenge; die UI schickt je
 *   Zugang einen Aufruf, damit sie den PIN-Bedarf einzeln steuern kann.
 * - ``POST /api/accounts/{id}/sync`` startet den Einzel-Sync eines Kontos
 *   (F-SYN-02).
 * - ``GET /api/sync/jobs/{id}`` liefert Status und Kontoergebnisse (F-SYN-07).
 *   Der Job wird abgefragt, solange er aktiv ist; zusaetzlich laedt das
 *   SSE-Ereignis ``sync.status`` die betroffenen Abfragen neu (F-CON-04).
 * - ``GET /api/bank-accesses`` liefert den PIN-Bedarf je Zugang (F-SYN-08,
 *   T-144) - ohne PIN oder Benutzerkennung (N-SEC-01..03).
 *
 * Die PIN wird ausschliesslich im Anfragekoerper gesendet; sie erscheint nie in
 * der URL, im Query-Cache oder im Speicher des Browsers (N-SEC-02).
 */

import { useCallback } from 'react'
import { useQueries, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, apiFetch, apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type {
  BankAccessListResponse,
  SyncJob,
  SyncStartRequest,
  SyncStartResponse,
} from '../../api/types'
import { useToast } from '../../components/ui/Toast'
import { isSyncJobActive } from './syncModel'

/** Abfrageintervall eines laufenden Jobs in Millisekunden (F-SYN-07). */
const ACTIVE_JOB_INTERVAL_MS = 1000

/** Fester Ersatztext, wenn ein Fehler keinen Klartext traegt (F-SYN-05). */
const GENERIC_ERROR = 'Der Sync-Anstoss ist fehlgeschlagen.'

/** Liefert die Bankzugaenge mit PIN-Kennzeichen (F-SYN-01/08, T-144). */
export function useBankAccesses() {
  return useQuery({
    queryKey: queryKeys.bankAccesses.list(),
    queryFn: ({ signal }) => apiGet<BankAccessListResponse>('/api/bank-accesses', { signal }),
  })
}

/** Startet den Batch-Sync eines Bankzugangs und liefert den Job (F-SYN-01). */
export async function startBatchSyncRequest(accessId: number, pin?: string): Promise<SyncJob> {
  const body: SyncStartRequest = { bank_access_id: accessId }
  if (pin !== undefined) {
    body.pin = pin
  }
  const response = await apiFetch<SyncStartResponse>('/api/sync', { method: 'POST', body })
  const job = response.jobs[0]
  if (job === undefined) {
    throw new ApiError(500, 'sync_no_job', GENERIC_ERROR)
  }
  return job
}

/** Startet den Einzel-Sync eines Kontos und liefert den Job (F-SYN-02). */
export async function startAccountSyncRequest(accountId: number, pin?: string): Promise<SyncJob> {
  return apiFetch<SyncJob>(`/api/accounts/${accountId}/sync`, {
    method: 'POST',
    body: pin === undefined ? {} : { pin },
  })
}

/** Liest den Zustand eines Sync-Jobs (F-SYN-07). */
export async function fetchSyncJob(jobId: string): Promise<SyncJob> {
  return apiGet<SyncJob>(`/api/sync/jobs/${jobId}`)
}

/**
 * Beobachtet mehrere Jobs und fragt sie ab, solange sie aktiv sind (F-SYN-07).
 *
 * Laufende Jobs werden im Sekundentakt neu geladen; das SSE-Ereignis
 * ``sync.status`` (F-CON-04) stoesst zusaetzlich die Invalidierung an.
 */
export function useSyncJobs(jobIds: readonly string[]): SyncJob[] {
  return useQueries({
    queries: jobIds.map((jobId) => ({
      queryKey: queryKeys.sync.job(jobId),
      queryFn: () => fetchSyncJob(jobId),
      refetchInterval: (query: { state: { data?: SyncJob } }) =>
        isSyncJobActive(query.state.data?.status ?? '') ? ACTIVE_JOB_INTERVAL_MS : false,
    })),
    combine: (results) =>
      results
        .map((result) => result.data)
        .filter((data): data is SyncJob => data !== undefined),
  })
}

/** Klartext eines Fehlers fuer den Toast; nie ein Geheimnis (N-SEC-02). */
export function syncErrorMessage(error: unknown): string {
  if (error instanceof ApiError && error.message !== '') {
    return error.message
  }
  return GENERIC_ERROR
}

/**
 * Aktion fuer den Einzel-Sync eines Kontos (F-SYN-02).
 *
 * Wird vom "..."-Menue der Toolbar und vom Leerzustand genutzt. Verlangt der
 * Zugang eine PIN (F-SYN-08), antwortet der Server mit dem Klartext "PIN bitte
 * eingeben."; dieser erscheint als Hinweis (der PIN-Dialog gehoert zum
 * Batch-Anstoss in {@link SyncButton}).
 */
export function useStartAccountSync() {
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  return useCallback(
    async (accountId: number, pin?: string): Promise<SyncJob | null> => {
      try {
        const job = await startAccountSyncRequest(accountId, pin)
        showToast('Synchronisierung gestartet.', 'info')
        void queryClient.invalidateQueries({ queryKey: queryKeys.accounts.root })
        return job
      } catch (error) {
        showToast(syncErrorMessage(error), 'error')
        return null
      }
    },
    [showToast, queryClient],
  )
}
