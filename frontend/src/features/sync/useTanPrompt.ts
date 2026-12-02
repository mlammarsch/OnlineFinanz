/**
 * App-weite TAN-Abfrage fuer alle Sitzungen (T-153; F-SYN-04, F-SYN-10, D3).
 *
 * Der Zustand haengt einmal in der Provider-Kette (`app/providers.tsx`, ueber
 * `TanPromptProvider` aus `TanDialog.tsx`) und beobachtet den vorhandenen
 * Ereignisstrom (F-UI-07). Trifft ein ``sync.tan_required`` ein, oeffnet sich der
 * Dialog in **jeder** Sitzung:
 *
 * - Die Challenge wird **nie** aus dem Ereignis gelesen, sondern ueber
 *   ``GET /api/sync/jobs/{job_id}`` geladen (F-SYN-04, N-SEC-02). Das Ereignis
 *   traegt nur IDs.
 * - ``tan_kind=text``: TAN-Feld und Senden (``POST .../tan``). Die erste Antwort
 *   gewinnt; ein 409 heisst, dass eine andere Sitzung schneller war
 *   ({@link TAN_CONFLICT_HINT}).
 * - ``tan_kind=app``: "In der App bestaetigen" mit Fortschritt; der Lauf wird
 *   periodisch ueber ``POST .../approve-poll`` weitergetrieben (F-SYN-04).
 * - Abbrechen beendet den Dialog mit der Bank (``POST .../cancel``, F-SYN-10).
 * - Bei ``sync.tan_answered`` bzw. einem Status ungleich ``wartet_auf_tan``
 *   schliesst sich der Dialog (F-SYN-04). Nach Abbruch/Zeitueberschreitung
 *   nennt ein Hinweis den Status und welche Konten gespeichert wurden (F-SYN-10).
 *
 * Die TAN lebt **nur** im Eingabefeld des Dialogs und wird nach dem Absenden
 * geleert; sie erscheint nie in URL, ``localStorage``, Query-Cache oder einem
 * Ereignis (N-SEC-02). Der Dialog selbst liegt in ``TanDialog.tsx``.
 */

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'

import { ApiError, apiFetch } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { SseEvent, SseEventPayload, SyncJob } from '../../api/types'
import { useToast } from '../../components/ui/Toast'
import { isSyncJobActive, syncJobTone, syncStatusLabel } from './syncModel'
import { fetchSyncJob } from './useSyncJobs'

/** Frist der TAN-Abfrage (F-SYN-04): nach 5 Minuten gilt sie als abgelaufen. */
export const TAN_TIMEOUT_MS = 5 * 60 * 1000

/** Abfrage-/Fortschrittsintervall der offenen Abfrage in Millisekunden. */
const POLL_INTERVAL_MS = 1000

/** Hinweis der zweiten Antwort auf eine bereits beantwortete TAN (F-SYN-04). */
export const TAN_CONFLICT_HINT = 'Bereits in einer anderen Sitzung beantwortet.'

/** Fester Ersatztext bei einem sonstigen Fehler (N-SEC-02, kein Geheimnis). */
export const TAN_GENERIC_ERROR = 'Die TAN-Antwort ist fehlgeschlagen.'

/** Schluessel des Platzhalter-Query-Keys, solange keine Abfrage offen ist. */
const INACTIVE_JOB_KEY = '__inactive__'

/** Status, in dem der Sync auf eine TAN oder App-Freigabe wartet (F-SYN-04). */
const AWAITING_STATUS = 'wartet_auf_tan'

/** True, solange der Job auf eine TAN oder App-Freigabe wartet (F-SYN-04). */
export function isTanAwaitingStatus(status: string): boolean {
  return status === AWAITING_STATUS
}

/** Liest die Job-ID aus der Ereignisnutzlast; nur IDs, keine Geheimnisse (T-144). */
export function jobIdFromPayload(payload: SseEventPayload): string | null {
  const value = payload.job_id
  return typeof value === 'string' && value !== '' ? value : null
}

/**
 * Formatiert die Restzeit der TAN-Abfrage als ``M:SS`` (F-SYN-04).
 *
 * Negative Werte werden auf ``0:00`` begrenzt; die Anzeige rundet auf ganze
 * Sekunden auf, damit unmittelbar nach dem Oeffnen ``5:00`` erscheint.
 */
export function formatRemaining(remainingMs: number): string {
  const totalSeconds = Math.max(0, Math.ceil(remainingMs / 1000))
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return `${minutes}:${String(seconds).padStart(2, '0')}`
}

/**
 * Klartext eines abgebrochenen oder abgelaufenen Laufs (F-SYN-10).
 *
 * Nennt den Status nach F-SYN-07 und welche Konten uebernommen wurden: Konten
 * mit Ergebnis ``erfolgreich`` bleiben gespeichert, alle anderen nicht.
 */
export function tanOutcomeText(job: SyncJob): string {
  const label = syncStatusLabel(job.status)
  const saved = job.account_results
    .filter((result) => result.status === 'erfolgreich')
    .map((result) => `Konto ${result.account_id}`)
  const savedText = saved.length === 0 ? 'Gespeicherte Konten: keine.' : `Gespeicherte Konten: ${saved.join(', ')}.`
  return `${label} ${savedText}`
}

/** Klartext eines TAN-Fehlers fuer den Hinweis; nie ein Geheimnis (N-SEC-02). */
export function tanErrorMessage(error: unknown): string {
  if (error instanceof ApiError && error.message !== '') {
    return error.message
  }
  return TAN_GENERIC_ERROR
}

/** Zustand und Aktionen des app-weiten TAN-Dialogs (F-SYN-04/10). */
export interface TanPromptValue {
  /** True, solange eine TAN-Abfrage offen ist (Dialog sichtbar). */
  open: boolean
  /** Anzuzeigender Challenge-Text; nie aus dem Ereignis, immer per GET (F-SYN-04). */
  challenge: string | null
  /** Art der Abfrage: ``text`` oder ``app``. */
  tanKind: string | null
  /** Anzahl der App-Freigabe-Abfragen (Fortschritt, F-SYN-04). */
  approvalPolls: number
  /** Restzeit bis zur Frist in Millisekunden (F-SYN-04). */
  remainingMs: number
  /** True, solange eine Antwort laeuft. */
  busy: boolean
  /** Sendet eine eingegebene TAN (nur ``tan_kind=text``). */
  submitTan: (tan: string) => void
  /** Bricht den Lauf ab und beendet den Bankdialog (F-SYN-10). */
  cancel: () => void
  /** Zusatzempfaenger des Ereignisstroms (in `providers.tsx` verdrahtet). */
  onServerEvent: (event: SseEvent) => void
}

export const TanPromptContext = createContext<TanPromptValue | null>(null)

/**
 * Stellt die app-weite TAN-Abfrage als Controller bereit (F-SYN-04, F-SYN-10).
 *
 * Muss innerhalb von `QueryClientProvider` und `ToastProvider` laufen (der
 * Controller liest den Job und meldet Ergebnisse als Hinweis). Den
 * Context-Provider als Komponente liefert `TanPromptProvider` in `TanDialog.tsx`
 * (JSX gehoert nicht in diese `.ts`-Datei).
 */
export function useTanPromptController(): TanPromptValue {
  const queryClient = useQueryClient()
  const { showToast } = useToast()
  const [activeJobId, setActiveJobIdState] = useState<string | null>(null)
  const [startedAt, setStartedAt] = useState<number | null>(null)
  const [now, setNow] = useState<number>(() => Date.now())
  const [busy, setBusy] = useState(false)
  // Aktuelle Job-ID auch fuer Ereignis-Rueckrufe ohne Re-Render (stabiler
  // Ereignisempfaenger: die Verbindung darf nicht bei jeder Antwort neu aufgehen).
  const activeJobIdRef = useRef<string | null>(null)
  // Je Job nur ein Ergebnis-Hinweis, auch wenn Ereignis und Poll zugleich melden.
  const reportedRef = useRef<Set<string>>(new Set())

  const openJob = useCallback((jobId: string) => {
    activeJobIdRef.current = jobId
    setActiveJobIdState(jobId)
    setStartedAt(Date.now())
    setNow(Date.now())
  }, [])

  const closeJob = useCallback(() => {
    activeJobIdRef.current = null
    setActiveJobIdState(null)
    setStartedAt(null)
  }, [])

  /** Uebernimmt ein Ergebnis und schliesst den Dialog; Abbruch/Timeout mit Hinweis. */
  const finish = useCallback(
    (finished: SyncJob) => {
      queryClient.setQueryData(queryKeys.sync.job(finished.job_id), finished)
      if (
        (finished.status === 'abgebrochen' || finished.status === 'zeitueberschreitung') &&
        !reportedRef.current.has(finished.job_id)
      ) {
        reportedRef.current.add(finished.job_id)
        showToast(tanOutcomeText(finished), syncJobTone(finished))
      }
      closeJob()
    },
    [queryClient, showToast, closeJob],
  )

  const jobQuery = useQuery({
    queryKey: queryKeys.sync.job(activeJobId ?? INACTIVE_JOB_KEY),
    queryFn: () => fetchSyncJob(activeJobId ?? ''),
    enabled: activeJobId !== null,
    refetchInterval: (query) => {
      const data = query.state.data as SyncJob | undefined
      if (activeJobId === null || data === undefined) {
        return false
      }
      // App-Freigabe wird ueber approve-poll fortgesetzt (Effekt unten).
      if (data.tan_kind === 'app') {
        return false
      }
      return isTanAwaitingStatus(data.status) ? POLL_INTERVAL_MS : false
    },
  })

  const job = jobQuery.data ?? null

  const submitTan = useCallback(
    async (tan: string) => {
      const jobId = activeJobIdRef.current
      if (jobId === null) {
        return
      }
      setBusy(true)
      try {
        const updated = await apiFetch<SyncJob>(`/api/sync/jobs/${jobId}/tan`, {
          method: 'POST',
          body: { tan },
        })
        queryClient.setQueryData(queryKeys.sync.job(jobId), updated)
        if (!isTanAwaitingStatus(updated.status)) {
          finish(updated)
        }
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) {
          showToast(TAN_CONFLICT_HINT, 'info')
          closeJob()
        } else {
          showToast(tanErrorMessage(error), 'error')
        }
      } finally {
        setBusy(false)
      }
    },
    [queryClient, finish, showToast, closeJob],
  )

  const pollApproval = useCallback(async () => {
    const jobId = activeJobIdRef.current
    if (jobId === null) {
      return
    }
    try {
      const updated = await apiFetch<SyncJob>(`/api/sync/jobs/${jobId}/approve-poll`, { method: 'POST' })
      queryClient.setQueryData(queryKeys.sync.job(jobId), updated)
      if (!isTanAwaitingStatus(updated.status)) {
        finish(updated)
      }
    } catch (error) {
      // Die erste Antwort gewinnt: hatte eine andere Sitzung Erfolg, ist die
      // Abfrage bereits beantwortet (F-SYN-04). Sonst weiter pollen.
      if (error instanceof ApiError && error.status === 409) {
        showToast(TAN_CONFLICT_HINT, 'info')
        closeJob()
      }
    }
  }, [queryClient, finish, showToast, closeJob])

  const cancel = useCallback(async () => {
    const jobId = activeJobIdRef.current
    if (jobId === null) {
      return
    }
    setBusy(true)
    try {
      const updated = await apiFetch<SyncJob>(`/api/sync/jobs/${jobId}/cancel`, { method: 'POST' })
      finish(updated)
    } catch (error) {
      showToast(tanErrorMessage(error), 'error')
    } finally {
      setBusy(false)
    }
  }, [finish, showToast])

  // App-Freigabe: periodisch nachfragen, solange die Abfrage offen ist (F-SYN-04).
  const appAwaiting =
    activeJobId !== null && job !== null && job.tan_kind === 'app' && isTanAwaitingStatus(job.status)
  useEffect(() => {
    if (!appAwaiting) {
      return
    }
    const handle = window.setInterval(() => {
      void pollApproval()
    }, POLL_INTERVAL_MS)
    return () => window.clearInterval(handle)
  }, [appAwaiting, pollApproval])

  // Restzeit ticken, solange eine Abfrage offen ist (F-SYN-04).
  useEffect(() => {
    if (activeJobId === null) {
      return
    }
    const handle = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(handle)
  }, [activeJobId])

  const onServerEvent = useCallback(
    (event: SseEvent) => {
      const jobId = jobIdFromPayload(event.payload)
      if (event.type === 'sync.tan_required') {
        if (jobId !== null) {
          openJob(jobId)
        }
        return
      }
      if (event.type === 'sync.tan_answered') {
        if (jobId !== null && jobId === activeJobIdRef.current) {
          closeJob()
        }
        return
      }
      if (event.type === 'sync.status' && jobId !== null && jobId === activeJobIdRef.current) {
        // Die Nutzlast des Ereignisses traegt den internen (englischen) Zustand
        // (z. B. ``awaiting_tan``), nicht den deutschen API-Status. Deshalb den
        // Job frisch laden und anhand dessen entscheiden (F-SYN-04/07).
        void (async () => {
          try {
            const current = await fetchSyncJob(jobId)
            if (!isSyncJobActive(current.status)) {
              finish(current)
            }
          } catch {
            closeJob()
          }
        })()
      }
    },
    [openJob, closeJob, finish],
  )

  const remainingMs = startedAt === null ? 0 : Math.max(0, startedAt + TAN_TIMEOUT_MS - now)

  const value = useMemo<TanPromptValue>(
    () => ({
      open: activeJobId !== null && (job === null || isTanAwaitingStatus(job.status)),
      challenge: job?.challenge ?? null,
      tanKind: job?.tan_kind ?? null,
      approvalPolls: job?.approval_polls ?? 0,
      remainingMs,
      busy,
      submitTan: (tan: string) => void submitTan(tan),
      cancel: () => void cancel(),
      onServerEvent,
    }),
    [activeJobId, job, remainingMs, busy, submitTan, cancel, onServerEvent],
  )

  return value
}

/** Zugriff auf die app-weite TAN-Abfrage (nur innerhalb von {@link TanPromptProvider}). */
export function useTanPrompt(): TanPromptValue {
  const value = useContext(TanPromptContext)
  if (value === null) {
    throw new Error('useTanPrompt muss innerhalb von <TanPromptProvider> verwendet werden.')
  }
  return value
}
