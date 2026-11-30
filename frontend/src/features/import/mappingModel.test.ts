/**
 * Vitest des reinen Zuordnungsmodells (T-156; F-IMP-03/05).
 *
 * Geprueft werden die ohne DOM testbaren Teile: die Zielfeldliste (kein
 * Kategorie-Zielfeld), die Pflichtfeldpruefung, die Uebersetzung in das
 * Server-Mapping samt Soll/Haben, Vorzeichenumkehr und Punkt-Pfaden (fremdes
 * JSON) sowie das Einlesen gespeicherter Vorlagen (F-IMP-05). Die Verdrahtung
 * im Browser belegt ``tests/e2e/m6/test_import_mapping.py``.
 */

import { describe, expect, it } from 'vitest'

import {
  DEFAULT_CURRENCY,
  emptyMapping,
  describeMapping,
  mappingFromTemplate,
  sourceOptions,
  TARGET_FIELDS,
  toMappingRequest,
  validateMapping,
  type MappingState,
} from './mappingModel'

/** Baut einen Zustand aus Patch-Teilen (Standardwerte aus {@link emptyMapping}). */
function state(patch: Partial<MappingState> = {}): MappingState {
  return { ...emptyMapping(), ...patch }
}

describe('Zielfelder (F-IMP-03)', () => {
  it('kennt genau die sieben Buchungsfelder des Servers', () => {
    expect(TARGET_FIELDS.map((field) => field.key)).toEqual([
      'booking_date',
      'value_date',
      'amount_cents',
      'currency',
      'counterparty',
      'counterparty_iban',
      'purpose',
    ])
  })

  it('fuehrt kein Kategorie-Zielfeld (Nicht-Ziel)', () => {
    expect(TARGET_FIELDS.some((field) => field.key === ('category' as never))).toBe(false)
    expect(TARGET_FIELDS.map((field) => field.key)).not.toContain('category')
  })
})

describe('Pflichtfeldpruefung (F-IMP-03)', () => {
  it('meldet Buchungstag und Betrag als fehlend', () => {
    const result = validateMapping(emptyMapping())
    expect(result.valid).toBe(false)
    expect(result.missing).toEqual(['Buchungstag', 'Betrag'])
  })

  it('ist mit Buchungstag und Einzelbetrag gueltig', () => {
    const result = validateMapping(
      state({ sources: { booking_date: 'Datum' }, amountSource: 'Betrag' }),
    )
    expect(result.valid).toBe(true)
    expect(result.missing).toEqual([])
  })

  it('verlangt bei Soll/Haben beide Spalten', () => {
    const onlySoll = validateMapping(
      state({
        sources: { booking_date: 'Datum' },
        amountMode: 'split',
        sollSource: 'Soll',
      }),
    )
    expect(onlySoll.valid).toBe(false)
    expect(onlySoll.missing).toEqual(['Betrag (Soll und Haben)'])

    const both = validateMapping(
      state({
        sources: { booking_date: 'Datum' },
        amountMode: 'split',
        sollSource: 'Soll',
        habenSource: 'Haben',
      }),
    )
    expect(both.valid).toBe(true)
  })

  it('ignoriert reine Leerzeichen als gesetzten Wert', () => {
    const result = validateMapping(state({ sources: { booking_date: '   ' }, amountSource: ' ' }))
    expect(result.valid).toBe(false)
  })
})

describe('Uebersetzung in das Server-Mapping (F-IMP-03)', () => {
  it('bildet den Einzelbetrag auf fields.amount_cents ab', () => {
    const mapping = toMappingRequest(
      state({
        sources: { booking_date: 'Datum', counterparty: 'Name' },
        amountSource: 'Betrag',
      }),
      'csv',
    )
    expect(mapping).toEqual({
      fields: { booking_date: 'Datum', counterparty: 'Name', amount_cents: 'Betrag' },
      kind: 'csv',
      invert_sign: false,
      currency_default: DEFAULT_CURRENCY,
    })
  })

  it('bildet Soll/Haben als verschachteltes Betrags-Mapping ab', () => {
    const mapping = toMappingRequest(
      state({
        sources: { booking_date: 'Datum' },
        amountMode: 'split',
        sollSource: 'Soll',
        habenSource: 'Haben',
      }),
      'csv',
    )
    expect(mapping.fields).toEqual({
      booking_date: 'Datum',
      amount_cents: { soll: 'Soll', haben: 'Haben' },
    })
  })

  it('nimmt die Vorzeichenumkehr auf und setzt json als Art', () => {
    const mapping = toMappingRequest(
      state({ sources: { booking_date: 'datum' }, amountSource: 'amount.value', invertSign: true }),
      'json',
    )
    expect(mapping.invert_sign).toBe(true)
    expect(mapping.kind).toBe('json')
    // Der Punkt-Pfad des fremden JSON bleibt unveraendert (F-IMP-03).
    expect((mapping.fields as Record<string, unknown>).amount_cents).toBe('amount.value')
  })

  it('laesst nicht gesetzte optionale Felder aus', () => {
    const mapping = toMappingRequest(state({ sources: { booking_date: 'Datum' }, amountSource: 'B' }), 'csv')
    expect(mapping.fields).toEqual({ booking_date: 'Datum', amount_cents: 'B' })
  })
})

describe('Einlesen gespeicherter Vorlagen (F-IMP-05)', () => {
  it('liest ein kanonisches Mapping mit Einzelbetrag', () => {
    const restored = mappingFromTemplate({
      fields: { booking_date: 'Booking Date', amount_cents: 'Amount (EUR)', counterparty: 'Partner Name' },
      kind: 'csv',
      invert_sign: true,
      currency_default: 'EUR',
    })
    expect(restored.sources.booking_date).toBe('Booking Date')
    expect(restored.sources.counterparty).toBe('Partner Name')
    expect(restored.amountMode).toBe('single')
    expect(restored.amountSource).toBe('Amount (EUR)')
    expect(restored.invertSign).toBe(true)
  })

  it('liest Soll/Haben aus dem verschachtelten Betrags-Mapping', () => {
    const restored = mappingFromTemplate({
      fields: { booking_date: 'Datum', amount_cents: { soll: 'Soll', haben: 'Haben' } },
      kind: 'csv',
    })
    expect(restored.amountMode).toBe('split')
    expect(restored.sollSource).toBe('Soll')
    expect(restored.habenSource).toBe('Haben')
  })

  it('liest die Option amount und eine invertierte Kurzform', () => {
    const restored = mappingFromTemplate({
      booking_date: 'Datum',
      amount: { soll: 'Soll', haben: 'Haben', invert_sign: true },
    })
    expect(restored.sources.booking_date).toBe('Datum')
    expect(restored.amountMode).toBe('split')
    expect(restored.invertSign).toBe(true)
  })

  it('geht den Weg Zustand -> Mapping -> Zustand verlustfrei', () => {
    const original = state({
      sources: { booking_date: 'Datum', value_date: 'Wert', purpose: 'Zweck' },
      amountMode: 'split',
      sollSource: 'Soll',
      habenSource: 'Haben',
      invertSign: true,
    })
    const restored = mappingFromTemplate(toMappingRequest(original, 'csv'))
    expect(restored).toEqual(original)
  })
})

describe('Quellfeld-Vorschlaege (F-IMP-03)', () => {
  it('nimmt bei Kopfzeile die Spaltennamen', () => {
    expect(sourceOptions([['Datum', ' Betrag ', ''], ['x', 'y', 'z']], true)).toEqual(['Datum', 'Betrag'])
  })

  it('erzeugt ohne Kopfzeile Ersatznamen spalte_1 .. spalte_n', () => {
    expect(sourceOptions([['a', 'b', 'c']], false)).toEqual(['spalte_1', 'spalte_2', 'spalte_3'])
  })

  it('liefert ohne Zeilen eine leere Liste', () => {
    expect(sourceOptions([], true)).toEqual([])
  })
})

describe('Kurzbeschreibung fuer den Konfliktdialog (F-CON-02)', () => {
  it('nennt die gesetzten Felder und die Vorzeichenumkehr', () => {
    const text = describeMapping(
      state({ sources: { booking_date: 'Datum' }, amountMode: 'split', sollSource: 'Soll', habenSource: 'Haben', invertSign: true }),
    )
    expect(text).toContain('Buchungstag: Datum')
    expect(text).toContain('Soll Soll / Haben Haben')
    expect(text).toContain('Vorzeichen umkehren')
  })

  it('meldet eine leere Zuordnung als solche', () => {
    expect(describeMapping(emptyMapping())).toBe('Keine Zuordnung')
  })
})
