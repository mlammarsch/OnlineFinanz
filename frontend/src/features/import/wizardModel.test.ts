/**
 * Vitest der reinen Import-Assistent-Helfer (T-155; F-IMP-01/02/04).
 *
 * Geprueft werden die ohne DOM testbaren Teile: die Schrittfolge je erkanntem
 * Format (eigenes JSON ueberspringt die Zuordnung, F-IMP-04), die Aufloesung der
 * CSV-Korrekturwerte (F-IMP-02), die Abfrageparameter der erneuten Erkennung und
 * die Rohvorschau der ersten Zeilen (F-IMP-01). Die Verdrahtung im App-Baum
 * belegt der Browser-E2E-Test ``tests/e2e/m6/test_import_detect.py``.
 */

import { describe, expect, it } from 'vitest'

import type { CsvSuggestion } from '../../api/types'
import {
  correctionQueryParams,
  effectiveCorrection,
  kindLabel,
  nextStep,
  previousStep,
  rawPreviewRows,
  wizardSteps,
} from './wizardModel'

/** Beispielvorschlag der CSV-Erkennung. */
function suggestion(overrides: Partial<CsvSuggestion> = {}): CsvSuggestion {
  return {
    encoding: 'cp1252',
    delimiter: ';',
    decimal_separator: 'comma',
    date_format: 'TT.MM.JJJJ',
    has_header: true,
    skip_rows: 0,
    ...overrides,
  }
}

describe('Schrittfolge je erkanntem Format (F-IMP-01/04)', () => {
  it('zeigt ohne und bei CSV die volle Folge', () => {
    expect(wizardSteps(null)).toEqual(['file', 'detect', 'mapping', 'preview', 'import'])
    expect(wizardSteps('csv')).toEqual(['file', 'detect', 'mapping', 'preview', 'import'])
    expect(wizardSteps('json')).toEqual(['file', 'detect', 'mapping', 'preview', 'import'])
  })

  it('ueberspringt die Zuordnung beim eigenen JSON-Format', () => {
    expect(wizardSteps('own_json')).toEqual(['file', 'detect', 'preview', 'import'])
    expect(nextStep('own_json', 'detect')).toBe('preview')
    expect(previousStep('own_json', 'preview')).toBe('detect')
  })

  it('geht bei CSV von der Erkennung zur Zuordnung', () => {
    expect(nextStep('csv', 'detect')).toBe('mapping')
  })

  it('endet am letzten Schritt mit null', () => {
    expect(nextStep('own_json', 'import')).toBeNull()
    expect(nextStep('csv', 'import')).toBeNull()
    expect(previousStep('csv', 'file')).toBeNull()
  })
})

describe('Deutsche Beschriftung der Art (F-IMP-01)', () => {
  it('uebersetzt die bekannten Arten', () => {
    expect(kindLabel('csv')).toBe('CSV')
    expect(kindLabel('json')).toBe('Fremdes JSON')
    expect(kindLabel('own_json')).toBe('Eigenes Format')
  })

  it('nennt unbekannte Werte Unbekannt', () => {
    expect(kindLabel(null)).toBe('Unbekannt')
    expect(kindLabel('xml')).toBe('Unbekannt')
  })
})

describe('CSV-Korrekturwerte (F-IMP-02)', () => {
  it('fuehrt Erkennung und Korrekturen zusammen (Korrektur hat Vorrang)', () => {
    const merged = effectiveCorrection(suggestion(), { delimiter: ',', skip_rows: 2 })
    expect(merged.delimiter).toBe(',')
    expect(merged.skip_rows).toBe(2)
    expect(merged.encoding).toBe('cp1252')
    expect(merged.date_format).toBe('TT.MM.JJJJ')
  })

  it('setzt ein fehlendes Datumsformat auf einen leeren String', () => {
    const merged = effectiveCorrection(suggestion({ date_format: null }), {})
    expect(merged.date_format).toBe('')
  })
})

describe('Abfrageparameter der erneuten Erkennung (F-IMP-02)', () => {
  it('uebernimmt alle Werte und kodiert Kopfzeile sowie Vorspann als Strings', () => {
    const params = correctionQueryParams(effectiveCorrection(suggestion(), { skip_rows: 1 }))
    expect(params).toEqual({
      encoding: 'cp1252',
      delimiter: ';',
      decimal_separator: 'comma',
      has_header: 'true',
      skip_rows: '1',
      date_format: 'TT.MM.JJJJ',
    })
  })

  it('laesst ein nicht erkanntes Datumsformat aus', () => {
    const params = correctionQueryParams(effectiveCorrection(suggestion({ date_format: null }), {}))
    expect(params).not.toHaveProperty('date_format')
  })
})

describe('Rohvorschau der ersten Zeilen (F-IMP-01)', () => {
  it('spaltet nach Trennzeichen, zeigt die Kopfzeile und begrenzt die Zeilen', () => {
    const text = 'Datum;Betrag\n01.01.2024;1,00\n02.01.2024;2,00\n03.01.2024;3,00\n'
    const rows = rawPreviewRows(text, { delimiter: ';', skipRows: 0, hasHeader: true, maxRows: 2 })
    expect(rows).toEqual([
      ['Datum', 'Betrag'],
      ['01.01.2024', '1,00'],
      ['02.01.2024', '2,00'],
    ])
  })

  it('ueberspringt Vorspann-Zeilen ohne Kopfzeile', () => {
    const text = 'Kontoauszug\nDatum;Betrag\n01.01.2024;1,00\n'
    const rows = rawPreviewRows(text, { delimiter: ';', skipRows: 1, hasHeader: false, maxRows: 5 })
    expect(rows).toEqual([
      ['Datum', 'Betrag'],
      ['01.01.2024', '1,00'],
    ])
  })
})
