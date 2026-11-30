/**
 * Reines Modell des Import-Assistenten (T-155; F-IMP-01/02/04).
 *
 * Der Assistent fuehrt durch die Schritte Datei -> Erkennung -> Zuordnung ->
 * Vorschau -> Import. Das erkannte Format entscheidet ueber die Schrittfolge:
 * Das eigene JSON-Format (F-IMP-04) ueberspringt die Zuordnung. Die Funktionen
 * hier sind reine Abbildungen (gleiche Eingabe -> gleiche Ausgabe) und ohne DOM
 * testbar; die Verdrahtung liefert {@link ../import/useImportWizard.ts} und der
 * Browser-E2E-Test ``tests/e2e/m6/test_import_detect.py``.
 *
 * Nur Design-Tokens werden in den Komponenten verwendet (F-DES-09); dieses
 * Modul traegt nur Fachlogik und deutsche Klartexte.
 */

import type { CsvSuggestion } from '../../api/types'

/** Schritt des Assistenten (Reihenfolge siehe {@link wizardSteps}). */
export type ImportStep = 'file' | 'detect' | 'mapping' | 'preview' | 'import'

/** Erkannte Import-Art nach ``POST /api/import/detect`` (F-IMP-01/04). */
export type ImportKind = 'csv' | 'json' | 'own_json'

/** Deutsche Beschriftung der Schritte in der Schrittleiste (F-IMP-01). */
export const STEP_LABELS: Record<ImportStep, string> = {
  file: 'Datei',
  detect: 'Erkennung',
  mapping: 'Zuordnung',
  preview: 'Vorschau',
  import: 'Import',
}

/** Deutsche Beschriftung der erkannten Art (F-IMP-01/04). */
export const KIND_LABELS: Record<ImportKind, string> = {
  csv: 'CSV',
  json: 'Fremdes JSON',
  own_json: 'Eigenes Format',
}

/** Unbekannte oder fehlende Art (vor der Erkennung). */
export const UNKNOWN_KIND_LABEL = 'Unbekannt'

/** Kodierungen der CSV-Erkennung samt Klartext (F-IMP-02). */
export const ENCODING_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: 'utf-8', label: 'UTF-8' },
  { value: 'utf-8-sig', label: 'UTF-8 mit BOM' },
  { value: 'cp1252', label: 'Windows-1252 (cp1252)' },
]

/** Trennzeichen der CSV-Erkennung (F-IMP-02). */
export const DELIMITER_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: ';', label: 'Semikolon (;)' },
  { value: ',', label: 'Komma (,)' },
  { value: '\t', label: 'Tabulator' },
]

/** Dezimalformat der CSV-Erkennung (F-IMP-02). */
export const DECIMAL_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: 'comma', label: 'Deutsch (1.234,56)' },
  { value: 'point', label: 'Englisch (1,234.56)' },
]

/** Datumsformat der CSV-Erkennung; der leere Wert bedeutet "nicht erkannt" (F-IMP-02). */
export const DATE_FORMAT_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: '', label: 'Nicht erkannt' },
  { value: 'TT.MM.JJJJ', label: 'TT.MM.JJJJ' },
  { value: 'JJJJ-MM-TT', label: 'JJJJ-MM-TT' },
  { value: 'MM/TT/JJJJ', label: 'MM/TT/JJJJ' },
  { value: 'TT/MM/JJJJ', label: 'TT/MM/JJJJ' },
]

/** Prueft, ob ``value`` eine bekannte Import-Art ist (F-IMP-01/04). */
export function isImportKind(value: string | null | undefined): value is ImportKind {
  return value === 'csv' || value === 'json' || value === 'own_json'
}

/** Deutsche Beschriftung der erkannten Art; ``Unbekannt`` fuer unbekannte Werte. */
export function kindLabel(kind: string | null | undefined): string {
  return isImportKind(kind) ? KIND_LABELS[kind] : UNKNOWN_KIND_LABEL
}

/**
 * Schrittfolge je erkanntem Format (F-IMP-01/04).
 *
 * Ohne erkannte Art gilt die volle Folge; das eigene JSON-Format ueberspringt
 * die Zuordnung (F-IMP-04).
 */
export function wizardSteps(kind: string | null): ImportStep[] {
  if (kind === 'own_json') {
    return ['file', 'detect', 'preview', 'import']
  }
  return ['file', 'detect', 'mapping', 'preview', 'import']
}

/** Naechster Schritt oder ``null`` am Ende der Folge (F-IMP-01). */
export function nextStep(kind: string | null, step: ImportStep): ImportStep | null {
  const steps = wizardSteps(kind)
  const index = steps.indexOf(step)
  if (index < 0 || index >= steps.length - 1) {
    return null
  }
  return steps[index + 1] ?? null
}

/** Voriger Schritt oder ``null`` am Anfang der Folge (F-IMP-01). */
export function previousStep(kind: string | null, step: ImportStep): ImportStep | null {
  const steps = wizardSteps(kind)
  const index = steps.indexOf(step)
  if (index <= 0) {
    return null
  }
  return steps[index - 1] ?? null
}

/** Aufgeloeste Korrekturwerte der CSV-Erkennung (F-IMP-02). */
export interface ImportCorrections {
  encoding: string
  delimiter: string
  decimal_separator: string
  date_format: string
  has_header: boolean
  skip_rows: number
}

/**
 * Fuehrt den erkannten Vorschlag mit den manuellen Korrekturen zusammen
 * (F-IMP-02).
 *
 * Gesetzte Korrekturen haben Vorrang; fehlende Felder stammen aus der
 * Erkennung. ``date_format`` ist ein leerer String, wenn weder erkannt noch
 * vorgegeben wurde.
 */
export function effectiveCorrection(
  csv: CsvSuggestion,
  overrides: Partial<ImportCorrections>,
): ImportCorrections {
  return {
    encoding: overrides.encoding ?? csv.encoding,
    delimiter: overrides.delimiter ?? csv.delimiter,
    decimal_separator: overrides.decimal_separator ?? csv.decimal_separator,
    date_format: overrides.date_format ?? csv.date_format ?? '',
    has_header: overrides.has_header ?? csv.has_header,
    skip_rows: overrides.skip_rows ?? csv.skip_rows,
  }
}

/**
 * Uebersetzt die Korrekturwerte in die Abfrageparameter von
 * ``POST /api/import/detect`` (F-IMP-02).
 *
 * Der leere ``date_format`` wird ausgelassen, weil der Server nur die
 * unterstuetzten Formate kennt und ein leerer Wert sonst als Fehler gilt.
 */
export function correctionQueryParams(corrections: ImportCorrections): Record<string, string> {
  const params: Record<string, string> = {
    encoding: corrections.encoding,
    delimiter: corrections.delimiter,
    decimal_separator: corrections.decimal_separator,
    has_header: String(corrections.has_header),
    skip_rows: String(corrections.skip_rows),
  }
  if (corrections.date_format !== '') {
    params.date_format = corrections.date_format
  }
  return params
}

/** Optionen der Rohvorschau (F-IMP-01). */
export interface RawPreviewOptions {
  delimiter: string
  skipRows: number
  hasHeader: boolean
  /** Hoechstzahl der gezeigten Zeilen (Standard 5). */
  maxRows?: number
}

/**
 * Zerlegt den (bereits dekodierten) Dateitext in eine Rohvorschau der ersten
 * Zeilen (F-IMP-01).
 *
 * Die Vorschau zeigt den unveraenderten Inhalt, nur nach Trennzeichen gespalten
 * und um die Vorspann-Zeilen gekuerzt. Eine eventuelle Kopfzeile bleibt sichtbar
 * (sie beschreibt die Spalten); mehr als ``maxRows`` Zeilen werden abgeschnitten.
 */
export function rawPreviewRows(text: string, options: RawPreviewOptions): string[][] {
  const maxRows = options.maxRows ?? 5
  const lines = text.split(/\r?\n/).filter((line) => line.trim() !== '')
  const dataStart = options.skipRows + (options.hasHeader ? 1 : 0)
  const header = options.hasHeader ? lines.slice(options.skipRows, options.skipRows + 1) : []
  const data = lines.slice(dataStart, dataStart + maxRows)
  return [...header, ...data].map((line) => line.split(options.delimiter))
}
