import { describe, expect, it } from 'vitest'

import { TIME_ZONE, formatAmount, formatDate, formatDateTime, formatIban } from './format'

// Reine Funktionen ohne DOM: deutsche Formatierung fuer die Anzeige
// (F-UI-04, F-DES-05). Das geschuetzte Leerzeichen der Waehrungsausgabe ist
// U+00A0 (de-DE), deshalb die benannten Konstanten.
const NBSP = '\u00A0'
const EURO = '\u20AC'
const DOLLAR = '$'

describe('formatAmount (F-UI-04, F-DES-05)', () => {
  it('zeigt Null mit Vorzeichen', () => {
    expect(formatAmount(0, 'EUR')).toBe(`+0,00${NBSP}${EURO}`)
  })

  it('setzt bei positiven Betraegen ein Plus und trennt Tausender', () => {
    expect(formatAmount(123456, 'EUR')).toBe(`+1.234,56${NBSP}${EURO}`)
    expect(formatAmount(123456789, 'EUR')).toBe(`+1.234.567,89${NBSP}${EURO}`)
  })

  it('zeigt negative Betraege mit Minus', () => {
    expect(formatAmount(-5000, 'EUR')).toBe(`-50,00${NBSP}${EURO}`)
    expect(formatAmount(-1, 'EUR')).toBe(`-0,01${NBSP}${EURO}`)
  })

  it('formatiert Fremdwaehrungen deutsch', () => {
    expect(formatAmount(123456, 'USD')).toBe(`+1.234,56${NBSP}${DOLLAR}`)
  })
})

describe('formatDate und formatDateTime (F-UI-04)', () => {
  it('formatiert ein reines Datum als TT.MM.JJJJ ohne Zeitzonenverschiebung', () => {
    expect(formatDate('2026-01-05')).toBe('05.01.2026')
    expect(formatDate('2026-12-31')).toBe('31.12.2026')
  })

  it('rechnet Zeitstempel auf Europe/Berlin um', () => {
    expect(TIME_ZONE).toBe('Europe/Berlin')
    // 30.06.2026 22:30 UTC ist in Berlin (Sommerzeit UTC+2) der 01.07.2026.
    expect(formatDate(new Date('2026-06-30T22:30:00Z'))).toBe('01.07.2026')
    expect(formatDateTime('2026-06-30T22:30:00Z')).toBe('01.07.2026, 00:30')
    // Winterzeit (UTC+1): 05:04 UTC bleibt 06:04 am selben Tag.
    expect(formatDateTime('2026-01-02T05:04:00Z')).toBe('02.01.2026, 06:04')
  })
})

describe('formatIban (F-UI-04)', () => {
  it('gruppiert die IBAN in Vierergruppen', () => {
    expect(formatIban('DE89370400440532013000')).toBe('DE89 3704 0044 0532 0130 00')
  })

  it('entfernt vorhandene Leerzeichen und schreibt gross', () => {
    expect(formatIban('de89 3704 0044 0532 0130 00')).toBe('DE89 3704 0044 0532 0130 00')
  })

  it('behaelt eine kurze Restgruppe', () => {
    expect(formatIban('DE8937')).toBe('DE89 37')
  })

  it('liefert fuer eine leere Eingabe einen leeren Text', () => {
    expect(formatIban('')).toBe('')
  })
})
