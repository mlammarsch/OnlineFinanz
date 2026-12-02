/**
 * Reine Rechenregeln der Batch-Aktionen auf eine Auswahl (T-154, F-SEL-03,
 * F-ABS-02, F-CON-02/03).
 *
 * Die Auswahl wird in Bloecken von hoechstens `MAX_BATCH_SIZE` Eintraegen an
 * `POST /api/transactions/batch` gesendet; je Block liefert der Server ein
 * Ergebnis je Buchung (`geaendert`, `unveraendert`, `konflikt`, `fehler`). Ein
 * Konflikt oder Fehler eines Eintrags bricht den Rest nicht ab (F-CON-03);
 * `summarizeBatchResults` zaehlt die Ergebnisse zusammen und haelt Konflikte und
 * Fehler samt Klartext fuer die Anzeige bereit.
 *
 * `note_set` traegt die bekannten Versionen der Auswahl mit (optimistisches
 * Sperren, F-CON-02/Improve-Eintrag T-110); `checked`, `reconciled` und
 * `note_append` folgen der Setz-Semantik und senden **keine** Versionen.
 *
 * Alle Funktionen hier sind rein (gleiche Eingabe -> gleiche Ausgabe),
 * unabhaengig von React und in `batchResult.test.ts` geprueft.
 */

import type {
  BatchAction,
  BatchItemResult,
  BatchOutcome,
  TransactionBatchRequest,
} from '../../api/types'
import type { SelectionEntries } from './selectionModel'

/**
 * Hoechstzahl von Eintraegen je Batch-Aufruf (F-CON-03).
 *
 * Entspricht dem Server-Standard `api_max_batch_size`
 * (`backend/finue/config.py`, Standard 1000). Der Server begrenzt die Auswahl
 * "Alle" bereits auf diesen Wert, sodass eine Auswahl in der Regel in einen
 * Block passt; groessere Auswahlmengen (etwa aus einer spaeteren Quelle) werden
 * hier trotzdem blockweise gesendet, damit kein Aufruf die Grenze ueberschreitet.
 */
export const MAX_BATCH_SIZE = 1000

/** Zerlegt eine Liste in Bloecke der Groesse `size` (reine Funktion, F-CON-03). */
export function splitIntoChunks<T>(items: readonly T[], size: number = MAX_BATCH_SIZE): T[][] {
  const width = Math.max(1, Math.floor(size))
  const chunks: T[][] = []
  for (let start = 0; start < items.length; start += width) {
    chunks.push(items.slice(start, start + width))
  }
  return chunks
}

/** Die IDs der Auswahl in Einfuegereihenfolge (reine Funktion). */
export function selectionIds(entries: SelectionEntries): number[] {
  return [...entries.keys()]
}

/** Die bekannten Versionen der Auswahl als Abbildung ID -> Version (F-CON-02). */
export function selectionVersions(entries: SelectionEntries): Record<number, number> {
  const versions: Record<number, number> = {}
  for (const [id, entry] of entries) {
    versions[id] = entry.version
  }
  return versions
}

/**
 * Baut die Anfragekoerper von `POST /api/transactions/batch` (reine Funktion).
 *
 * Die IDs werden blockweise aufgeteilt (`MAX_BATCH_SIZE`). Nur `note_set` traegt
 * die Versionen der Auswahl mit, damit der Server je Eintrag optimistisch prueft
 * (F-CON-02/03); die uebrigen Aktionen folgen der Setz-Semantik ohne Versionen.
 */
export function batchRequestsFor(
  action: BatchAction,
  value: boolean | string | null,
  ids: readonly number[],
  versions: Readonly<Record<number, number>>,
): TransactionBatchRequest[] {
  return splitIntoChunks(ids).map((chunk) => {
    const request: TransactionBatchRequest = { ids: [...chunk], action, value }
    if (action === 'note_set') {
      const chunkVersions: Record<number, number> = {}
      for (const id of chunk) {
        const version = versions[id]
        if (version !== undefined) {
          chunkVersions[id] = version
        }
      }
      request.versions = chunkVersions
    }
    return request
  })
}

/** Zusammenfassung einer Batch-Ausfuehrung nach Ergebnisart (F-CON-03). */
export interface BatchSummary {
  /** Zahl aller Ergebniszeilen. */
  total: number
  /** Zahl erfolgreich geaenderter Buchungen (`changed` True). */
  changed: number
  /** Zahl bereits im Zielzustand befindlicher Buchungen (Setz-Semantik). */
  unchanged: number
  /** Zahl der Versionskonflikte (F-CON-02). */
  conflict: number
  /** Zahl der Fehler (z. B. Vormerkung beim Abstimmen, F-ABS-01). */
  error: number
  /** Die Konfliktzeilen mit Klartext und aktuellem Stand (F-CON-02). */
  conflicts: BatchItemResult[]
  /** Die Fehlerzeilen mit deutschem Klartext (F-ABS-01). */
  errors: BatchItemResult[]
}

/** Zaehlt die Ergebnisse eines Batches nach Ausgang zusammen (reine Funktion). */
export function summarizeBatchResults(results: readonly BatchItemResult[]): BatchSummary {
  const summary: BatchSummary = {
    total: results.length,
    changed: 0,
    unchanged: 0,
    conflict: 0,
    error: 0,
    conflicts: [],
    errors: [],
  }
  for (const item of results) {
    switch (item.outcome) {
      case 'geaendert':
        summary.changed += 1
        break
      case 'unveraendert':
        summary.unchanged += 1
        break
      case 'konflikt':
        summary.conflict += 1
        summary.conflicts.push(item)
        break
      case 'fehler':
        summary.error += 1
        summary.errors.push(item)
        break
      default:
        break
    }
  }
  return summary
}

/**
 * Deutscher Klartext der Zusammenfassung (F-CON-03).
 *
 * Immer alle vier Zahlen in fester Reihenfolge, damit die Anzeige und der Test
 * deterministisch bleiben: "n geaendert, m unveraendert, k Konflikte, f Fehler".
 */
export function batchSummaryText(summary: BatchSummary): string {
  if (summary.total === 0) {
    return 'Keine Buchung bearbeitet.'
  }
  const parts = [
    `${summary.changed} geaendert`,
    `${summary.unchanged} unveraendert`,
    `${summary.conflict} Konflikte`,
    `${summary.error} Fehler`,
  ]
  return `${parts.join(', ')}.`
}

/** Die IDs der Konfliktzeilen in Ergebnisreihenfolge (reine Funktion). */
export function conflictIds(summary: BatchSummary): number[] {
  return summary.conflicts.map((item) => item.id)
}

/**
 * Baut die Versionen fuer eine Wiederholung auf den aktuellen Stand (F-CON-02).
 *
 * Je Konflikt stammt die Version aus dem vom Server mitgelieferten aktuellen
 * Stand (`current.version`); fehlt er, greift die zuletzt gesendete Version.
 * Damit trifft die Wiederholung ("Erneut auf aktuellen Stand anwenden") den
 * neuen Stand und laeuft nicht erneut in denselben Konflikt.
 */
export function retryVersions(
  summary: BatchSummary,
  fallbackVersions: Readonly<Record<number, number>>,
): Record<number, number> {
  const versions: Record<number, number> = {}
  for (const item of summary.conflicts) {
    const current = item.current
    const currentVersion = current === null ? undefined : current['version']
    const version =
      typeof currentVersion === 'number' ? currentVersion : fallbackVersions[item.id]
    if (version !== undefined) {
      versions[item.id] = version
    }
  }
  return versions
}

/** Beschreibt ein einzelnes Ergebnis (Klartext) fuer die Liste der Ausnahmen. */
export function batchItemText(outcome: BatchOutcome, item: BatchItemResult): string {
  const fallback =
    outcome === 'konflikt'
      ? 'Die Buchung wurde zwischenzeitlich geaendert.'
      : 'Die Aenderung konnte nicht angewendet werden.'
  return item.message ?? fallback
}
