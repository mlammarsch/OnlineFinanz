/**
 * Reines Modell der Import-Zuordnung (T-156; F-IMP-03/05).
 *
 * Bildet die Zuordnung Quellfeld -> Buchungsfeld als DOM-freie Abbildungen ab,
 * damit Validierung, Soll/Haben-Auswertung und die Uebersetzung in das
 * Server-Mapping ohne Browser testbar sind (Vitest). Die Engine des Servers
 * (``backend/finue/services/mapping.py``) kennt genau die Zielfelder aus
 * {@link TARGET_FIELDS}; ein Kategorie-Zielfeld gibt es bewusst nicht
 * (Nicht-Ziel, F-IMP-03).
 *
 * Bei CSV sind die Quellfelder die Spaltennamen (ohne Kopfzeile ``spalte_1``
 * usw., siehe ``backend/finue/services/import_detect.py``), bei fremdem JSON die
 * Schluessel der Objekte in einer Liste. Verschachtelte JSON-Schluessel werden
 * als Punkt-Pfad angegeben (z. B. ``amount.value``); das Modell reicht den Pfad
 * unveraendert durch, die Aufloesung uebernimmt der Server.
 *
 * Der Betrag kommt wahlweise aus einer einzelnen Spalte oder aus getrennten
 * Soll/Haben-Spalten (je Zeile genau eine gefuellt); die Vorzeichenumkehr
 * (Kreditkartenabrechnung) ist eine eigene Option. Nur Fachlogik und deutsche
 * Klartexte, keine Farben/Radien (F-DES-09).
 */

/** Zielfelder des Mappings (F-IMP-03); identisch zu ``TARGET_FIELDS`` des Servers. */
export type TargetFieldKey =
  | 'booking_date'
  | 'value_date'
  | 'amount_cents'
  | 'currency'
  | 'counterparty'
  | 'counterparty_iban'
  | 'purpose'

/** Zielfelder ohne den Sonderfall Betrag (eigene Soll/Haben-Logik). */
export type MappingFieldKey = Exclude<TargetFieldKey, 'amount_cents'>

/** Ein Zielfeld mit Beschriftung und Pflicht-Kennzeichen (F-IMP-03). */
export interface TargetField {
  key: TargetFieldKey
  label: string
  required: boolean
}

/**
 * Alle zulaessigen Zielfelder in Anzeigereihenfolge (F-IMP-03).
 *
 * Pflicht sind Buchungstag und Betrag. Kein Kategorie-Zielfeld (Nicht-Ziel).
 */
export const TARGET_FIELDS: readonly TargetField[] = [
  { key: 'booking_date', label: 'Buchungstag', required: true },
  { key: 'value_date', label: 'Wertstellung', required: false },
  { key: 'amount_cents', label: 'Betrag', required: true },
  { key: 'currency', label: 'Waehrung', required: false },
  { key: 'counterparty', label: 'Gegenpartei', required: false },
  { key: 'counterparty_iban', label: 'IBAN', required: false },
  { key: 'purpose', label: 'Verwendungszweck', required: false },
]

/** Zielfelder ausser dem Betrag (Basis der einfachen Zuordnungsfelder). */
export const SOURCE_TARGET_FIELDS: readonly (TargetField & { key: MappingFieldKey })[] =
  TARGET_FIELDS.filter(
    (field): field is TargetField & { key: MappingFieldKey } => field.key !== 'amount_cents',
  )

/** Quelle des Betrags: eine Spalte oder getrennte Soll/Haben-Spalten (F-IMP-03). */
export type AmountMode = 'single' | 'split'

/** Standardwaehrung, wenn die Quelle keine Waehrung liefert (F-IMP-03). */
export const DEFAULT_CURRENCY = 'EUR'

/** Bearbeitbarer Zustand der Zuordnung. */
export interface MappingState {
  /** Quellfeld je Zielfeld ohne Betrag; leere Werte gelten als nicht gesetzt. */
  sources: Partial<Record<MappingFieldKey, string>>
  /** Betrag aus einer Spalte oder aus Soll/Haben. */
  amountMode: AmountMode
  /** Quellfeld des Betrags bei {@link amountMode} ``single``. */
  amountSource: string
  /** Quellfeld der Soll-Spalte bei {@link amountMode} ``split`` (negativ). */
  sollSource: string
  /** Quellfeld der Haben-Spalte bei {@link amountMode} ``split`` (positiv). */
  habenSource: string
  /** Vorzeichen umkehren (Kreditkartenabrechnung). */
  invertSign: boolean
}

/** Leere Zuordnung (kein Feld gesetzt, Betrag einzeln, Vorzeichen normal). */
export function emptyMapping(): MappingState {
  return {
    sources: {},
    amountMode: 'single',
    amountSource: '',
    sollSource: '',
    habenSource: '',
    invertSign: false,
  }
}

/** Ergebnis der Zuordnungspruefung (F-IMP-03). */
export interface MappingValidation {
  /** True, wenn alle Pflichtfelder gesetzt sind. */
  valid: boolean
  /** Deutsche Beschriftung der fehlenden Pflichtfelder. */
  missing: string[]
}

/**
 * Prueft die Pflichtfelder (F-IMP-03).
 *
 * Pflicht sind der Buchungstag und der Betrag: bei {@link AmountMode} ``single``
 * eine Betragsquelle, bei ``split`` beide Spalten (Soll und Haben).
 */
export function validateMapping(state: MappingState): MappingValidation {
  const missing: string[] = []
  if ((state.sources.booking_date ?? '').trim() === '') {
    missing.push('Buchungstag')
  }
  if (state.amountMode === 'single') {
    if (state.amountSource.trim() === '') {
      missing.push('Betrag')
    }
  } else if (state.sollSource.trim() === '' || state.habenSource.trim() === '') {
    missing.push('Betrag (Soll und Haben)')
  }
  return { valid: missing.length === 0, missing }
}

/** Quellfelder als Vorschlaege fuer die Zuordnung (F-IMP-03). */
export function sourceOptions(rows: readonly string[][], hasHeader: boolean): string[] {
  const first = rows[0]
  if (first === undefined || first.length === 0) {
    return []
  }
  if (hasHeader) {
    return first.map((cell) => cell.trim()).filter((cell) => cell !== '')
  }
  return first.map((_, index) => `spalte_${index + 1}`)
}

/** Mapping-Objekt des Servers (F-IMP-03); Form siehe ``apply_mapping``. */
export type ImportMapping = Record<string, unknown>

/**
 * Uebersetzt den Zustand in das Server-Mapping (F-IMP-03).
 *
 * Einzelbetrag wird zu ``fields.amount_cents = <Quellfeld>``, Soll/Haben zu
 * ``fields.amount_cents = {"soll": ..., "haben": ...}``. Nur gesetzte Felder
 * erscheinen; Punkt-Pfade (fremdes JSON) bleiben unveraendert.
 */
export function toMappingRequest(state: MappingState, kind: string | null): ImportMapping {
  const fields: Record<string, unknown> = {}
  for (const field of SOURCE_TARGET_FIELDS) {
    const value = (state.sources[field.key] ?? '').trim()
    if (value !== '') {
      fields[field.key] = value
    }
  }
  if (state.amountMode === 'single') {
    const value = state.amountSource.trim()
    if (value !== '') {
      fields.amount_cents = value
    }
  } else {
    fields.amount_cents = { soll: state.sollSource.trim(), haben: state.habenSource.trim() }
  }
  return {
    fields,
    kind: kind === 'json' ? 'json' : 'csv',
    invert_sign: state.invertSign,
    currency_default: DEFAULT_CURRENCY,
  }
}

/** True, wenn ``value`` ein einfaches Objekt ist. */
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/**
 * Stellt den bearbeitbaren Zustand aus einem gespeicherten Mapping her
 * (F-IMP-05).
 *
 * Versteht das kanonische Format (``fields`` samt ``amount_cents`` als String
 * oder Soll/Haben-Objekt), die invertierte Kurzform ohne ``fields`` und die
 * Option ``amount``. Unbekannte Eintraege werden ignoriert.
 */
export function mappingFromTemplate(mapping: Record<string, unknown>): MappingState {
  const state = emptyMapping()
  const fields = isRecord(mapping.fields) ? mapping.fields : mapping
  let invert = mapping.invert_sign === true

  for (const field of SOURCE_TARGET_FIELDS) {
    const value = fields[field.key]
    if (typeof value === 'string' && value.trim() !== '') {
      state.sources[field.key] = value.trim()
    }
  }

  let amount: unknown = fields.amount_cents
  if (amount === undefined && isRecord(mapping.amount)) {
    amount = mapping.amount
  }
  if (typeof amount === 'string' && amount.trim() !== '') {
    state.amountMode = 'single'
    state.amountSource = amount.trim()
  } else if (isRecord(amount)) {
    state.amountMode = 'split'
    if (typeof amount.soll === 'string') {
      state.sollSource = amount.soll
    }
    if (typeof amount.haben === 'string') {
      state.habenSource = amount.haben
    }
    if (amount.invert_sign === true) {
      invert = true
    }
  }
  state.invertSign = invert
  return state
}

/** Kurzbeschreibung der Zuordnung fuer den Konfliktdialog (F-CON-02). */
export function describeMapping(state: MappingState): string {
  const parts: string[] = []
  for (const field of SOURCE_TARGET_FIELDS) {
    const source = (state.sources[field.key] ?? '').trim()
    if (source !== '') {
      parts.push(`${field.label}: ${source}`)
    }
  }
  if (state.amountMode === 'single') {
    if (state.amountSource.trim() !== '') {
      parts.push(`Betrag: ${state.amountSource.trim()}`)
    }
  } else {
    parts.push(`Betrag: Soll ${state.sollSource.trim() || '\u2014'} / Haben ${state.habenSource.trim() || '\u2014'}`)
  }
  if (state.invertSign) {
    parts.push('Vorzeichen umkehren')
  }
  return parts.length === 0 ? 'Keine Zuordnung' : parts.join('; ')
}
