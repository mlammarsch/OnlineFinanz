/**
 * Vitest der reinen TAN-Helfer (T-153; F-SYN-04, F-SYN-10).
 *
 * Geprueft werden die ohne DOM testbaren Teile der app-weiten TAN-Abfrage:
 * Restzeit-Format, Statuspruefung, Ereignisnutzlast, Ergebnis-Klartext nach
 * Abbruch (F-SYN-10) und der 409-Hinweis (F-SYN-04). Die Verdrahtung im App-Baum
 * belegt der Browser-E2E-Test ``tests/e2e/m6/test_tan_dialog.py``.
 */

import { describe, expect, it } from 'vitest'

import { ApiError } from '../../api/client'
import type { SyncJob } from '../../api/types'
import {
  TAN_CONFLICT_HINT,
  TAN_TIMEOUT_MS,
  formatRemaining,
  isTanAwaitingStatus,
  jobIdFromPayload,
  tanErrorMessage,
  tanOutcomeText,
} from './useTanPrompt'

function job(overrides: Partial<SyncJob> = {}): SyncJob {
  return {
    job_id: 'job-1',
    bank_access_id: 1,
    status: 'wartet_auf_tan',
    account_ids: [7],
    account_results: [],
    challenge: 'Bitte TAN eingeben (erfunden).',
    tan_kind: 'text',
    approval_polls: 0,
    message: null,
    started_at: '2026-11-30T00:00:00Z',
    discovery: null,
    ...overrides,
  }
}

describe('TAN-Frist und Status (F-SYN-04)', () => {
  it('nutzt die 5-Minuten-Frist', () => {
    expect(TAN_TIMEOUT_MS).toBe(300_000)
  })

  it('formatiert die Restzeit als M:SS und rundet auf', () => {
    expect(formatRemaining(TAN_TIMEOUT_MS)).toBe('5:00')
    expect(formatRemaining(61_000)).toBe('1:01')
    expect(formatRemaining(59_000)).toBe('0:59')
    expect(formatRemaining(0)).toBe('0:00')
    // Abgelaufene Frist bleibt bei 0:00.
    expect(formatRemaining(-5000)).toBe('0:00')
  })

  it('erkennt nur den wartenden Status als offen', () => {
    expect(isTanAwaitingStatus('wartet_auf_tan')).toBe(true)
    expect(isTanAwaitingStatus('erfolgreich')).toBe(false)
    expect(isTanAwaitingStatus('abgebrochen')).toBe(false)
    expect(isTanAwaitingStatus('zeitueberschreitung')).toBe(false)
  })
})

describe('Ereignisnutzlast (T-144, N-SEC-02)', () => {
  it('liest die Job-ID aus der Nutzlast', () => {
    expect(jobIdFromPayload({ job_id: 'abc' })).toBe('abc')
    expect(jobIdFromPayload({})).toBeNull()
    expect(jobIdFromPayload({ job_id: 5 })).toBeNull()
    expect(jobIdFromPayload({ job_id: '' })).toBeNull()
  })
})

describe('Ergebnis-Klartext nach Abbruch (F-SYN-10)', () => {
  it('nennt Status und dass kein Konto gespeichert wurde', () => {
    const text = tanOutcomeText(
      job({ status: 'abgebrochen', account_results: [{ account_id: 7, status: 'abgebrochen', import_run_id: 3, attempts: 1, message: null }] }),
    )
    expect(text).toContain('abgebrochen')
    expect(text).toContain('keine')
  })

  it('nennt die vor dem Abbruch gespeicherten Konten', () => {
    const text = tanOutcomeText(
      job({
        status: 'zeitueberschreitung',
        account_results: [
          { account_id: 7, status: 'erfolgreich', import_run_id: 1, attempts: 1, message: null },
          { account_id: 8, status: 'zeitueberschreitung', import_run_id: 0, attempts: 1, message: null },
        ],
      }),
    )
    expect(text).toContain('Zeitueberschreitung')
    expect(text).toContain('Konto 7')
    expect(text).not.toContain('Konto 8')
  })
})

describe('Fehler-Klartext (F-SYN-04, N-SEC-02)', () => {
  it('meldet den 409-Hinweis der zweiten Antwort', () => {
    expect(TAN_CONFLICT_HINT).toBe('Bereits in einer anderen Sitzung beantwortet.')
  })

  it('reicht den Server-Klartext durch, sonst einen festen Ersatztext', () => {
    expect(tanErrorMessage(new ApiError(500, 'internal_error', 'Kaputt.'))).toBe('Kaputt.')
    expect(tanErrorMessage(new Error('roh'))).toBe('Die TAN-Antwort ist fehlgeschlagen.')
  })
})
