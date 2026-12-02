/**
 * CSV-Optionen des Export-Dialogs (F-EXP-03).
 *
 * Trennzeichen, Dezimal- und Datumsformat, Kodierung sowie Spaltenauswahl und
 * -reihenfolge. Die Reihenfolge aendert der Nutzer mit **Hoch-/Runter-Schalt-
 * flaechen** (kein Drag-only, F-MOB-02/F-MOB-09); im Touch-Modus sind die
 * Schaltflaechen mindestens 48 px hoch. Zusatzspalten (Notiz, geprueft,
 * abgestimmt, externe Referenz) lassen sich direkt zuschalten.
 *
 * Die Spaltenkennungen und -beschriftungen spiegeln den Server
 * (`finue/services/export.py`, `CSV_COLUMN_LABELS`); die Kopfzeilen sind ASCII
 * (Umlaute ausgeschrieben), damit cp1252-Exporte ohne Sonderzeichen auskommen.
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), UI-Texte Deutsch.
 */

/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben dem Formular den Spaltenkatalog
 * (Kennungen und deutsche Kopfzeilen) sowie reine Helfer (Spaltenverschiebung,
 * Profil-Uebersetzung), damit Vitest sie ohne DOM pruefen kann - dasselbe Muster
 * wie `components/ui/ConflictDialog.tsx`. */
import { ArrowDown, ArrowUp, X } from 'lucide-react'

import type { CsvDateFormat, CsvDecimalSeparator, CsvDelimiter, CsvEncoding } from '../../api/types'
import { IconButton } from '../../components/ui/IconButton'
import { cn } from '../../components/ui/focusRing'

/** Spaltenkennung -> deutsche Kopfzeile (Spiegel des Servers, F-EXP-03). */
export const CSV_COLUMN_LABELS: Readonly<Record<string, string>> = {
  booking_date: 'Buchungstag',
  value_date: 'Wertstellung',
  counterparty: 'Gegenpartei',
  counterparty_iban: 'IBAN Gegenpartei',
  purpose: 'Verwendungszweck',
  amount: 'Betrag',
  currency: 'Waehrung',
  note: 'Notiz',
  checked: 'Geprueft',
  reconciled: 'Abgestimmt',
  external_ref: 'Externe Referenz',
  status: 'Status',
  account: 'Konto',
}

/** Erlaubte Spalten in Anzeigereihenfolge (Spiegel des Servers). */
export const CSV_COLUMN_ORDER: readonly string[] = Object.keys(CSV_COLUMN_LABELS)

/** Standardspalten des CSV-Exports (Spiegel des Standardprofils). */
export const DEFAULT_CSV_COLUMNS: readonly string[] = [
  'booking_date',
  'value_date',
  'counterparty',
  'counterparty_iban',
  'purpose',
  'amount',
  'currency',
  'note',
  'checked',
  'reconciled',
  'external_ref',
]

/** Zusatzspalten, die F-EXP-03 ausdruecklich nennt (schnell zuschaltbar). */
export const EXTRA_COLUMNS: readonly string[] = ['note', 'checked', 'reconciled', 'external_ref']

/** Bearbeitbare CSV-Optionen des Dialogs (F-EXP-03). */
export interface CsvOptionsValue {
  delimiter: CsvDelimiter
  decimal_separator: CsvDecimalSeparator
  date_format: CsvDateFormat
  encoding: CsvEncoding
  columns: string[]
  guard_formulas: boolean
}

/** Standardwerte ohne Profil (entsprechen dem Standardprofil). */
export const DEFAULT_CSV_OPTIONS: CsvOptionsValue = {
  delimiter: ';',
  decimal_separator: 'comma',
  date_format: 'TT.MM.JJJJ',
  encoding: 'utf-8',
  columns: [...DEFAULT_CSV_COLUMNS],
  guard_formulas: true,
}

/** Uebersetzt die gespeicherten Optionen eines Profils in Dialogwerte (F-EXP-03). */
export function csvValueFromProfile(
  options: Record<string, unknown>,
  columns: string[],
): CsvOptionsValue {
  const text = (key: string, fallback: string): string =>
    typeof options[key] === 'string' ? (options[key] as string) : fallback
  return {
    delimiter: text('delimiter', DEFAULT_CSV_OPTIONS.delimiter) as CsvDelimiter,
    decimal_separator: text('decimal_separator', DEFAULT_CSV_OPTIONS.decimal_separator) as CsvDecimalSeparator,
    date_format: text('date_format', DEFAULT_CSV_OPTIONS.date_format) as CsvDateFormat,
    encoding: text('encoding', DEFAULT_CSV_OPTIONS.encoding) as CsvEncoding,
    columns: columns.length > 0 ? [...columns] : [...DEFAULT_CSV_COLUMNS],
    guard_formulas: options.guard_formulas !== false,
  }
}

/** Verschiebt eine Spalte um `delta` Positionen (reine Funktion, F-EXP-03). */
export function moveColumn(columns: readonly string[], key: string, delta: -1 | 1): string[] {
  const index = columns.indexOf(key)
  const target = index + delta
  if (index < 0 || target < 0 || target >= columns.length) {
    return [...columns]
  }
  const next = [...columns]
  next.splice(index, 1)
  next.splice(target, 0, key)
  return next
}

/** Ein Auswahlfeld der CSV-Optionen. */
function Field({
  label,
  testId,
  value,
  options,
  disabled,
  onChange,
}: {
  label: string
  testId: string
  value: string
  options: readonly { value: string; label: string }[]
  disabled: boolean
  onChange: (value: string) => void
}) {
  return (
    <label className="flex flex-col gap-1 text-small text-text-secondary">
      {label}
      <select
        data-testid={testId}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        className="min-h-10 rounded-control border border-line bg-surface-2 px-2 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}

export interface CsvOptionsProps {
  /** Aktuelle CSV-Optionen. */
  value: CsvOptionsValue
  /** Aenderung der Optionen (Setz-Semantik). */
  onChange: (value: CsvOptionsValue) => void
  /** Sperrt die Bedienung, solange eine Aktion laeuft. */
  disabled?: boolean
}

export function CsvOptions({ value, onChange, disabled = false }: CsvOptionsProps) {
  const patch = (part: Partial<CsvOptionsValue>) => onChange({ ...value, ...part })

  const toggleColumn = (key: string): void => {
    if (value.columns.includes(key)) {
      patch({ columns: value.columns.filter((column) => column !== key) })
    } else {
      patch({ columns: [...value.columns, key] })
    }
  }

  const available = CSV_COLUMN_ORDER.filter((key) => !value.columns.includes(key))

  return (
    <div data-testid="csv-options" className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3 touch:grid-cols-1">
        <Field
          label="Trennzeichen"
          testId="csv-delimiter"
          value={value.delimiter}
          disabled={disabled}
          onChange={(next) => patch({ delimiter: next as CsvDelimiter })}
          options={[
            { value: ';', label: 'Semikolon (;)' },
            { value: ',', label: 'Komma (,)' },
            { value: '\t', label: 'Tabulator' },
          ]}
        />
        <Field
          label="Dezimalformat"
          testId="csv-decimal"
          value={value.decimal_separator}
          disabled={disabled}
          onChange={(next) => patch({ decimal_separator: next as CsvDecimalSeparator })}
          options={[
            { value: 'comma', label: 'Komma (1.234,56)' },
            { value: 'point', label: 'Punkt (1,234.56)' },
          ]}
        />
        <Field
          label="Datumsformat"
          testId="csv-date-format"
          value={value.date_format}
          disabled={disabled}
          onChange={(next) => patch({ date_format: next as CsvDateFormat })}
          options={[
            { value: 'TT.MM.JJJJ', label: 'TT.MM.JJJJ' },
            { value: 'JJJJ-MM-TT', label: 'JJJJ-MM-TT' },
          ]}
        />
        <Field
          label="Kodierung"
          testId="csv-encoding"
          value={value.encoding}
          disabled={disabled}
          onChange={(next) => patch({ encoding: next as CsvEncoding })}
          options={[
            { value: 'utf-8', label: 'UTF-8' },
            { value: 'utf-8-sig', label: 'UTF-8 mit BOM' },
            { value: 'cp1252', label: 'Windows-1252' },
          ]}
        />
      </div>

      <div className="flex flex-col gap-2">
        <span className="text-small font-semibold text-text-secondary">Spalten (Reihenfolge)</span>
        <ul data-testid="csv-column-list" className="flex flex-col gap-2">
          {value.columns.map((key, index) => (
            <li
              key={key}
              data-testid={`csv-column-${key}`}
              className="flex items-center gap-2 rounded-control border border-line bg-surface-2 px-3 py-1.5"
            >
              <span className="min-w-0 flex-1 truncate text-body text-text-primary">
                {CSV_COLUMN_LABELS[key] ?? key}
              </span>
              <IconButton
                label={`${CSV_COLUMN_LABELS[key] ?? key} nach oben`}
                data-testid={`csv-move-up-${key}`}
                disabled={disabled || index === 0}
                onClick={() => patch({ columns: moveColumn(value.columns, key, -1) })}
              >
                <ArrowUp aria-hidden="true" className="size-4" />
              </IconButton>
              <IconButton
                label={`${CSV_COLUMN_LABELS[key] ?? key} nach unten`}
                data-testid={`csv-move-down-${key}`}
                disabled={disabled || index === value.columns.length - 1}
                onClick={() => patch({ columns: moveColumn(value.columns, key, 1) })}
              >
                <ArrowDown aria-hidden="true" className="size-4" />
              </IconButton>
              <IconButton
                label={`${CSV_COLUMN_LABELS[key] ?? key} entfernen`}
                data-testid={`csv-remove-${key}`}
                disabled={disabled}
                onClick={() => toggleColumn(key)}
              >
                <X aria-hidden="true" className="size-4" />
              </IconButton>
            </li>
          ))}
        </ul>
      </div>

      <div className="flex flex-col gap-2">
        <span className="text-small font-semibold text-text-secondary">Zusatzspalten</span>
        <div className="flex flex-wrap gap-2">
          {EXTRA_COLUMNS.map((key) => {
            const active = value.columns.includes(key)
            return (
              <button
                key={key}
                type="button"
                data-testid={`csv-extra-${key}`}
                aria-pressed={active}
                disabled={disabled}
                onClick={() => toggleColumn(key)}
                className={cn(
                  'rounded-pill border px-3 py-1 text-small touch:min-h-12 touch:px-4',
                  active
                    ? 'border-accent bg-accent text-on-accent'
                    : 'border-line bg-surface-2 text-text-secondary',
                )}
              >
                {CSV_COLUMN_LABELS[key]}
              </button>
            )
          })}
        </div>
      </div>

      {available.length > 0 ? (
        <details className="text-small text-text-secondary">
          <summary className="cursor-pointer">Weitere Spalten</summary>
          <div className="mt-2 flex flex-wrap gap-2">
            {available.map((key) => (
              <button
                key={key}
                type="button"
                data-testid={`csv-add-${key}`}
                disabled={disabled}
                onClick={() => toggleColumn(key)}
                className="rounded-pill border border-line bg-surface-2 px-3 py-1 text-small touch:min-h-12 touch:px-4"
              >
                + {CSV_COLUMN_LABELS[key]}
              </button>
            ))}
          </div>
        </details>
      ) : null}
    </div>
  )
}

export default CsvOptions
