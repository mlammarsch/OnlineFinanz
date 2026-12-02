/**
 * Vitest der reinen Funktionen `parseViewState`/`serializeViewState` (T-145,
 * F-SUC-01/04/07, F-ABS-04, F-EXP-02).
 *
 * Belegt die Standardwerte (`period=365`, `sort=date`, `direction=desc`), das
 * Lesen gueltiger Parameter, das Verwerfen unbekannter Werte (manipulierte URL)
 * sowie den stabilen Roundtrip zwischen Serialisierung und Zerlegung.
 */

import { describe, expect, it } from 'vitest'

import {
  DEFAULT_VIEW_STATE,
  parseViewState,
  serializeViewState,
} from './useViewParams'

/** Baut `URLSearchParams` aus einem Query-String (ohne fuehrendes `?`). */
const params = (query: string): URLSearchParams => new URLSearchParams(query)

describe('parseViewState (F-SUC-04/05)', () => {
  it('liefert bei leerer URL die Standardwerte (period 365, sort date desc)', () => {
    expect(parseViewState(params(''))).toEqual(DEFAULT_VIEW_STATE)
    expect(DEFAULT_VIEW_STATE.period).toBe('365')
    expect(DEFAULT_VIEW_STATE.sort).toBe('date')
    expect(DEFAULT_VIEW_STATE.direction).toBe('desc')
    expect(DEFAULT_VIEW_STATE.scope).toBe('all')
  })

  it('liest alle erfassten Felder', () => {
    const state = parseViewState(
      params('q=Miete&period=custom&from=2026-01-01&to=2026-03-31&checked=true&reconciled=false&with_note=true&sort=amount&direction=asc&scope=group'),
    )
    expect(state).toEqual({
      q: 'Miete',
      period: 'custom',
      from: '2026-01-01',
      to: '2026-03-31',
      checked: true,
      reconciled: false,
      with_note: true,
      sort: 'amount',
      direction: 'asc',
      scope: 'group',
    })
  })

  it('verwirft unbekannte Werte und faellt auf den Standard zurueck', () => {
    const state = parseViewState(
      params('period=7&checked=ja&reconciled=1&sort=foo&direction=sideways&scope=bank&with_note=true&from=01.02.2026'),
    )
    expect(state.period).toBe(DEFAULT_VIEW_STATE.period)
    expect(state.checked).toBeNull()
    expect(state.reconciled).toBeNull()
    expect(state.sort).toBe(DEFAULT_VIEW_STATE.sort)
    expect(state.direction).toBe(DEFAULT_VIEW_STATE.direction)
    expect(state.scope).toBe(DEFAULT_VIEW_STATE.scope)
    // with_note ist nur bei genau "true" gesetzt.
    expect(state.with_note).toBe(true)
    // Ein ungueltiges Datum wird verworfen.
    expect(state.from).toBeNull()
  })

  it('behandelt with_note nur bei "true" als gesetzt', () => {
    expect(parseViewState(params('with_note=1')).with_note).toBe(false)
    expect(parseViewState(params('with_note=false')).with_note).toBe(false)
    expect(parseViewState(params('with_note=true')).with_note).toBe(true)
  })
})

describe('serializeViewState (F-EXP-02)', () => {
  it('laesst den Standardzustand ohne Parameter', () => {
    expect(serializeViewState(DEFAULT_VIEW_STATE)).toBe('')
  })

  it('serialisiert nur die vom Standard abweichenden Felder in fester Reihenfolge', () => {
    const query = serializeViewState({
      q: 'Miete',
      period: '90',
      from: '2026-01-01',
      to: null,
      checked: false,
      reconciled: null,
      with_note: true,
      sort: 'amount',
      direction: 'asc',
      scope: 'account',
    })
    expect(query).toBe('q=Miete&period=90&from=2026-01-01&checked=false&with_note=true&sort=amount&direction=asc&scope=account')
  })

  it('ist rueckverlustfrei zum Zerlegen (Roundtrip)', () => {
    const query = 'q=Rewe&period=current_year&to=2026-12-31&reconciled=true&scope=group'
    const state = parseViewState(params(query))
    expect(parseViewState(params(serializeViewState(state)))).toEqual(state)
  })

  it('normalisiert die Parameterreihenfolge identisch zur Zerlegung', () => {
    // Eine URL mit vertauschter Reihenfolge erzeugt dieselbe kanonische Query.
    const shuffled = params('direction=asc&q=Rent&period=30')
    expect(serializeViewState(parseViewState(shuffled))).toBe('q=Rent&period=30&direction=asc')
  })
})
