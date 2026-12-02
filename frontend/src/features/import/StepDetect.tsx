/**
 * Schritt "Erkennung" des Import-Assistenten (T-155; F-IMP-01/02/04).
 *
 * Zeigt die erkannte Import-Art (CSV / fremdes JSON / eigenes Format) und bei
 * CSV die erkannten Werte samt manueller Korrektur (Kodierung, Trennzeichen,
 * Dezimalformat, Datumsformat, Kopfzeile, Vorspann-Zeilen, F-IMP-02): jede
 * Aenderung loest ein erneutes ``detect`` aus. Darunter steht die Rohvorschau
 * der ersten Zeilen (F-IMP-01). Fuer das eigene JSON-Format (F-IMP-04) entfaellt
 * die Zuordnung; der Hinweis nennt das ausdruecklich.
 *
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), UI-Texte Deutsch.
 * Ein abgelaufener Upload-Token wird als Klartext gezeigt und bietet den erneuten
 * Upload an (F-IMP-01).
 */

import type { ChangeEvent } from 'react'
import { AlertCircle } from 'lucide-react'

import { Button } from '../../components/ui/Button'
import { focusRing } from '../../components/ui/focusRing'
import {
  DATE_FORMAT_OPTIONS,
  DECIMAL_OPTIONS,
  DELIMITER_OPTIONS,
  ENCODING_OPTIONS,
  kindLabel,
  type ImportCorrections,
} from './wizardModel'

export interface StepDetectProps {
  /** Erkannte Art, ``null`` vor der Erkennung. */
  kind: string | null
  /** Aufgeloeste CSV-Korrekturwerte; ``null`` bei JSON/eigenem Format. */
  correction: ImportCorrections | null
  /** Rohvorschau der ersten Zeilen (je Zeile die Zellen). */
  previewLines: string[][]
  busy: boolean
  error: string | null
  expired: boolean
  onOverride: (patch: Partial<ImportCorrections>) => void
  onRetry: () => void
  onRestart: () => void
}

const SELECT_CLASS = `min-h-10 rounded-control border border-line bg-surface-2 px-2 text-input text-text-primary ${focusRing} touch:min-h-12`

export function StepDetect({
  kind,
  correction,
  previewLines,
  busy,
  error,
  expired,
  onOverride,
  onRetry,
  onRestart,
}: StepDetectProps) {
  if (expired) {
    return (
      <div className="flex flex-col gap-2">
        <p role="alert" data-testid="import-expired" className="text-body text-error">
          {error ?? 'Der Upload ist abgelaufen oder unbekannt.'}
        </p>
        <Button variant="secondary" data-testid="import-restart" onClick={onRestart} className="touch:w-full">
          Neue Datei waehlen
        </Button>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      <p data-testid="import-kind" className="text-body text-text-primary">
        Erkannte Art: <span className="font-semibold">{kindLabel(kind)}</span>
      </p>

      {busy ? <p className="text-small text-text-secondary">Die Datei wird erkannt ...</p> : null}

      {error !== null && !busy ? (
        <p role="alert" data-testid="import-error" className="flex items-center gap-2 text-body text-error">
          <AlertCircle aria-hidden="true" className="size-4 shrink-0" />
          {error}
        </p>
      ) : null}

      {kind === 'own_json' ? (
        <p data-testid="import-own-format-hint" className="text-small text-text-secondary">
          Eigenes Format: Die Zuordnung entfaellt und wird uebersprungen (F-IMP-04).
        </p>
      ) : null}

      {correction !== null ? (
        <fieldset className="flex flex-col gap-3">
          <legend className="text-small font-semibold text-text-secondary">Erkannte Werte korrigieren</legend>

          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Kodierung
            <select
              data-testid="import-encoding"
              disabled={busy}
              value={correction.encoding}
              onChange={(event: ChangeEvent<HTMLSelectElement>) => onOverride({ encoding: event.target.value })}
              className={SELECT_CLASS}
            >
              {ENCODING_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Trennzeichen
            <select
              data-testid="import-delimiter"
              disabled={busy}
              value={correction.delimiter}
              onChange={(event: ChangeEvent<HTMLSelectElement>) => onOverride({ delimiter: event.target.value })}
              className={SELECT_CLASS}
            >
              {DELIMITER_OPTIONS.map((option) => (
                <option key={option.label} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Dezimalformat
            <select
              data-testid="import-decimal"
              disabled={busy}
              value={correction.decimal_separator}
              onChange={(event: ChangeEvent<HTMLSelectElement>) =>
                onOverride({ decimal_separator: event.target.value })
              }
              className={SELECT_CLASS}
            >
              {DECIMAL_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Datumsformat
            <select
              data-testid="import-date-format"
              disabled={busy}
              value={correction.date_format}
              onChange={(event: ChangeEvent<HTMLSelectElement>) => onOverride({ date_format: event.target.value })}
              className={SELECT_CLASS}
            >
              {DATE_FORMAT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-2 text-small text-text-secondary">
            <input
              type="checkbox"
              data-testid="import-header"
              disabled={busy}
              checked={correction.has_header}
              onChange={(event: ChangeEvent<HTMLInputElement>) => onOverride({ has_header: event.target.checked })}
              className={focusRing}
            />
            Erste Zeile ist eine Kopfzeile
          </label>

          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Vorspann-Zeilen ueberspringen
            <input
              type="number"
              min={0}
              data-testid="import-skip-rows"
              disabled={busy}
              value={correction.skip_rows}
              onChange={(event: ChangeEvent<HTMLInputElement>) => {
                const value = Number(event.target.value)
                if (Number.isFinite(value) && value >= 0) {
                  onOverride({ skip_rows: value })
                }
              }}
              className={SELECT_CLASS}
            />
          </label>

          <Button variant="secondary" data-testid="import-redetect" disabled={busy} onClick={onRetry}>
            Erneut erkennen
          </Button>
        </fieldset>
      ) : null}

      {previewLines.length > 0 ? (
        <div data-testid="import-raw-preview" className="flex flex-col gap-1">
          <p className="text-small font-semibold text-text-secondary">Rohvorschau der ersten Zeilen</p>
          <table className="w-full border-collapse text-small">
            <tbody>
              {previewLines.map((row, rowIndex) => (
                <tr key={rowIndex} className="border-b border-line last:border-0">
                  {row.map((cell, cellIndex) => (
                    <td key={cellIndex} className="px-2 py-1 text-text-primary">
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}

export default StepDetect
