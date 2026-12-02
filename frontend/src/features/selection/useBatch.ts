/**
 * Ausfuehrung der Batch-Aktionen auf die Auswahl (T-154, F-SEL-03, F-ABS-02,
 * F-CON-02/03).
 *
 * Der Hook liest die Auswahl (`useSelection`), zerlegt sie ueber
 * `batchRequestsFor` in Bloecke bis `MAX_BATCH_SIZE` und sendet sie an
 * `POST /api/transactions/batch`. Die Ergebnisse aller Bloecke werden zu einer
 * Zusammenfassung gebuendelt; Konflikte und Fehler brechen die uebrigen
 * Eintraege nicht ab (F-CON-03).
 *
 * `note_set` traegt die Versionen der Auswahl mit (F-CON-02); `checked`,
 * `reconciled` und `note_append` folgen der Setz-Semantik ohne Versionen. Nach
 * einer Aenderung laedt der Hook die betroffenen Abfragen neu (Buchungs- und
 * Suchlisten, Abstimmungskopf, Kontokennzeichen; F-UI-07). `retry` wendet die
 * Aktion nur auf die Konfliktzeilen mit dem aktuellen Stand erneut an
 * ("Erneut auf aktuellen Stand anwenden", F-CON-02).
 */

import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useState } from 'react'

import { ApiError, apiFetch } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { BatchAction, BatchItemResult, BatchResponse } from '../../api/types'
import {
  batchRequestsFor,
  conflictIds,
  retryVersions,
  selectionIds,
  selectionVersions,
  summarizeBatchResults,
  type BatchSummary,
} from './batchResult'
import { useSelection } from './useSelection'

/** Zustand und Aktionen der Batch-Ausfuehrung. */
export interface UseBatch {
  /** True, solange ein Batch laeuft. */
  busy: boolean
  /** Ergebnis der letzten Ausfuehrung; sonst `null`. */
  summary: BatchSummary | null
  /** Fehlerklartext, wenn der Aufruf selbst fehlschlug; sonst `null`. */
  error: string | null
  /** True, wenn es Konflikte gibt, die sich auf den aktuellen Stand anwenden lassen. */
  canRetry: boolean
  /** Fuehrt eine Batch-Aktion auf die gesamte Auswahl aus (F-SEL-03). */
  run: (action: BatchAction, value: boolean | string | null) => Promise<void>
  /** Wiederholt die Aktion auf den Konfliktzeilen mit dem aktuellen Stand (F-CON-02). */
  retry: () => Promise<void>
  /** Setzt Ergebnis und Fehler zurueck. */
  reset: () => void
}

/** Ein gespeicherter Lauf fuer die Wiederholung auf den aktuellen Stand. */
interface BatchRun {
  action: BatchAction
  value: boolean | string | null
  ids: number[]
  versions: Record<number, number>
}

export function useBatch(): UseBatch {
  const { entries } = useSelection()
  const client = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [summary, setSummary] = useState<BatchSummary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [lastRun, setLastRun] = useState<BatchRun | null>(null)

  /** Sendet einen Lauf blockweise und fasst die Ergebnisse zusammen. */
  const send = useCallback(
    async (run: BatchRun): Promise<void> => {
      setBusy(true)
      setError(null)
      try {
        const results: BatchItemResult[] = []
        for (const request of batchRequestsFor(run.action, run.value, run.ids, run.versions)) {
          const response = await apiFetch<BatchResponse>('/api/transactions/batch', {
            method: 'POST',
            body: request,
          })
          results.push(...response.results)
        }
        const next = summarizeBatchResults(results)
        setSummary(next)
        setLastRun(run)
        // Nur eine echte Aenderung (oder ein Konflikt) macht ein Neuladen noetig;
        // "unveraendert"-Laeufe der Setz-Semantik brauchen es nicht.
        if (next.changed > 0 || next.conflict > 0) {
          void client.invalidateQueries({ queryKey: queryKeys.transactions.root })
          void client.invalidateQueries({ queryKey: queryKeys.search.root })
          void client.invalidateQueries({ queryKey: queryKeys.reconciliation.root })
          void client.invalidateQueries({ queryKey: queryKeys.accounts.root })
        }
      } catch (cause) {
        setError(
          cause instanceof ApiError ? cause.message : 'Die Batch-Aktion ist fehlgeschlagen.',
        )
      } finally {
        setBusy(false)
      }
    },
    [client],
  )

  const run = useCallback(
    async (action: BatchAction, value: boolean | string | null): Promise<void> => {
      const ids = selectionIds(entries)
      if (ids.length === 0) {
        setSummary(null)
        setError(null)
        return
      }
      setSummary(null)
      await send({ action, value, ids, versions: selectionVersions(entries) })
    },
    [entries, send],
  )

  const retry = useCallback(async (): Promise<void> => {
    if (summary === null || lastRun === null) {
      return
    }
    const ids = conflictIds(summary)
    if (ids.length === 0) {
      return
    }
    const versions = retryVersions(summary, lastRun.versions)
    setSummary(null)
    await send({ action: lastRun.action, value: lastRun.value, ids, versions })
  }, [summary, lastRun, send])

  const reset = useCallback(() => {
    setSummary(null)
    setError(null)
  }, [])

  return {
    busy,
    summary,
    error,
    canRetry: summary !== null && summary.conflict > 0,
    run,
    retry,
    reset,
  }
}
