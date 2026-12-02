/**
 * Vitest der reinen Batch-Logik (T-154, F-SEL-03, F-ABS-02, F-CON-02/03).
 *
 * Belegt ohne React: die Blockbildung bis `MAX_BATCH_SIZE`, die Anfragekoerper
 * (`note_set` mit Versionen, Kennzeichen/`note_append` ohne), die
 * Zusammenfassung je Buchung (geaendert/unveraendert/Konflikt/Fehler) samt
 * Klartext und die Versionen fuer die Wiederholung auf den aktuellen Stand.
 */

import { describe, expect, it } from 'vitest'

import type { BatchItemResult } from '../../api/types'
import {
  MAX_BATCH_SIZE,
  batchItemText,
  batchRequestsFor,
  batchSummaryText,
  conflictIds,
  retryVersions,
  selectionIds,
  selectionVersions,
  splitIntoChunks,
  summarizeBatchResults,
} from './batchResult'
import type { SelectedEntry, SelectionEntries } from './selectionModel'

/** Baut eine Auswahl aus Zahlen (Version = Index + 1). */
function selection(ids: number[]): SelectionEntries {
  const entries = new Map<number, SelectedEntry>()
  ids.forEach((id, index) => {
    entries.set(id, { version: index + 1, amountCents: -100, currency: 'EUR', status: 'gebucht' })
  })
  return entries
}

function result(id: number, outcome: BatchItemResult['outcome'], extra: Partial<BatchItemResult> = {}): BatchItemResult {
  return { id, outcome, current: null, message: null, ...extra }
}

describe('splitIntoChunks (F-CON-03)', () => {
  it('zerlegt in Bloecke der Groesse MAX_BATCH_SIZE', () => {
    const ids = Array.from({ length: 2500 }, (_, index) => index + 1)
    const chunks = splitIntoChunks(ids)
    expect(chunks.map((chunk) => chunk.length)).toEqual([1000, 1000, 500])
    expect(chunks[0][0]).toBe(1)
    expect(chunks[2][chunks[2].length - 1]).toBe(2500)
  })

  it('liefert bei leerer Eingabe keine Bloecke', () => {
    expect(splitIntoChunks([])).toEqual([])
  })

  it('erzwingt mindestens einen Eintrag je Block', () => {
    expect(splitIntoChunks([1, 2], 0)).toEqual([[1], [2]])
  })
})

describe('selectionIds/selectionVersions (F-CON-02)', () => {
  it('liest IDs und Versionen der Auswahl', () => {
    const entries = selection([7, 9])
    expect(selectionIds(entries)).toEqual([7, 9])
    expect(selectionVersions(entries)).toEqual({ 7: 1, 9: 2 })
  })
})

describe('batchRequestsFor (F-SEL-03, F-CON-02)', () => {
  it('traegt bei note_set die Versionen der Auswahl mit', () => {
    const requests = batchRequestsFor('note_set', 'Text', [7, 9], { 7: 3, 9: 4 })
    expect(requests).toHaveLength(1)
    expect(requests[0]).toMatchObject({ ids: [7, 9], action: 'note_set', value: 'Text' })
    expect(requests[0].versions).toEqual({ 7: 3, 9: 4 })
  })

  it('sendet Kennzeichen und note_append ohne Versionen (Setz-Semantik)', () => {
    const checked = batchRequestsFor('checked', true, [1, 2], { 1: 5, 2: 6 })
    expect(checked[0].versions).toBeUndefined()
    const append = batchRequestsFor('note_append', 'Zeile', [1], { 1: 5 })
    expect(append[0].versions).toBeUndefined()
  })

  it('bildet bei ueberschreitender Auswahl mehrere Bloecke', () => {
    const ids = Array.from({ length: MAX_BATCH_SIZE + 2 }, (_, index) => index + 1)
    const requests = batchRequestsFor('reconciled', true, ids, {})
    expect(requests.map((request) => request.ids.length)).toEqual([1000, 2])
  })
})

describe('summarizeBatchResults (F-CON-03)', () => {
  it('zaehlt die Ergebnisarten und sammelt Konflikte und Fehler', () => {
    const summary = summarizeBatchResults([
      result(1, 'geaendert'),
      result(2, 'unveraendert'),
      result(3, 'konflikt', {
        message: 'Die Buchung wurde zwischenzeitlich geaendert.',
        current: { id: 3, version: 8 },
      }),
      result(4, 'fehler', { message: 'Die vorgemerkte Buchung 4 laesst sich nicht abstimmen.' }),
    ])
    expect(summary.total).toBe(4)
    expect(summary.changed).toBe(1)
    expect(summary.unchanged).toBe(1)
    expect(summary.conflict).toBe(1)
    expect(summary.error).toBe(1)
    expect(conflictIds(summary)).toEqual([3])
    expect(summary.errors[0].message).toContain('abstimmen')
  })

  it('liefert fuer eine leere Ergebnismenge lauter Nullen', () => {
    const summary = summarizeBatchResults([])
    expect(summary).toMatchObject({ total: 0, changed: 0, unchanged: 0, conflict: 0, error: 0 })
    expect(batchSummaryText(summary)).toBe('Keine Buchung bearbeitet.')
  })
})

describe('batchSummaryText (F-CON-03)', () => {
  it('nennt alle vier Zahlen in fester Reihenfolge', () => {
    const summary = summarizeBatchResults([
      result(1, 'geaendert'),
      result(2, 'geaendert'),
      result(3, 'geaendert'),
      result(4, 'unveraendert'),
      result(5, 'konflikt'),
      result(6, 'fehler'),
    ])
    expect(batchSummaryText(summary)).toBe('3 geaendert, 1 unveraendert, 1 Konflikte, 1 Fehler.')
  })
})

describe('retryVersions (F-CON-02)', () => {
  it('nutzt den aktuellen Stand der Konflikte, sonst die zuletzt gesendete Version', () => {
    const summary = summarizeBatchResults([
      result(3, 'konflikt', { current: { id: 3, version: 8 } }),
      result(4, 'konflikt', { current: null }),
    ])
    expect(retryVersions(summary, { 3: 5, 4: 9 })).toEqual({ 3: 8, 4: 9 })
  })
})

describe('batchItemText (F-CON-03)', () => {
  it('gibt den Server-Klartext aus, sonst einen festen Satz', () => {
    expect(batchItemText('fehler', result(1, 'fehler', { message: 'Klartext der Bank.' }))).toBe(
      'Klartext der Bank.',
    )
    expect(batchItemText('konflikt', result(2, 'konflikt'))).toBe(
      'Die Buchung wurde zwischenzeitlich geaendert.',
    )
  })
})
