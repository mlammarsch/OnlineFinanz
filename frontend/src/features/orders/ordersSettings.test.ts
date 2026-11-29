import { describe, expect, it } from 'vitest'

import {
  horizonLabel,
  isStandingOrderHorizon,
  ORDERS_HORIZON_DEFAULT,
  parseStoredHorizon,
} from './ordersSettings'

// Anzeige-Einstellung des Vorschauzeitraums (F-AUF-01): nur 30, 60 und 90 Tage
// sind zulaessig; ohne Treffer gilt 30. Reine Funktionen, kein DOM.
describe('isStandingOrderHorizon (F-AUF-01)', () => {
  it('akzeptiert nur 30, 60 und 90', () => {
    expect(isStandingOrderHorizon(30)).toBe(true)
    expect(isStandingOrderHorizon(60)).toBe(true)
    expect(isStandingOrderHorizon(90)).toBe(true)
  })

  it('verwirft andere Werte', () => {
    expect(isStandingOrderHorizon(0)).toBe(false)
    expect(isStandingOrderHorizon(45)).toBe(false)
    expect(isStandingOrderHorizon('30')).toBe(false)
    expect(isStandingOrderHorizon(null)).toBe(false)
    expect(isStandingOrderHorizon(undefined)).toBe(false)
  })
})

describe('parseStoredHorizon (F-AUF-01)', () => {
  it('liest einen gueltigen gespeicherten Wert', () => {
    expect(parseStoredHorizon('60')).toBe(60)
    expect(parseStoredHorizon('90')).toBe(90)
  })

  it('faellt ohne oder bei ungueltigem Wert auf den Standard zurueck', () => {
    expect(parseStoredHorizon(null)).toBe(ORDERS_HORIZON_DEFAULT)
    expect(parseStoredHorizon('7')).toBe(ORDERS_HORIZON_DEFAULT)
    expect(parseStoredHorizon('kaputt')).toBe(ORDERS_HORIZON_DEFAULT)
  })
})

describe('horizonLabel (F-AUF-01)', () => {
  it('nennt den Zeitraum in Tagen, immer sichtbar im Kopf', () => {
    expect(horizonLabel(30)).toBe('naechste 30 Tage')
    expect(horizonLabel(60)).toBe('naechste 60 Tage')
    expect(horizonLabel(90)).toBe('naechste 90 Tage')
  })
})
