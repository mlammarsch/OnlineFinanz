/**
 * Schritt "Zuordnung" des Import-Assistenten (T-156; F-IMP-03/05).
 *
 * Bietet je Zielfeld aus {@link ./mappingModel.ts} ein Quellfeld an (mit
 * Vorschlaegen aus der Kopfzeile der CSV bzw. freier Eingabe fuer Punkt-Pfade
 * fremden JSON). Der Betrag kommt wahlweise aus einer einzelnen Spalte oder aus
 * getrennten Soll/Haben-Spalten; die Vorzeichenumkehr (Kreditkarte) ist eine
 * eigene Option. Pflichtfelder (Buchungstag, Betrag) sind markiert; der
 * Assistent laesst "Weiter" erst bei gueltiger Zuordnung zu. Vorlagen schlaegt
 * der {@link ./TemplatePicker.tsx} vor (F-IMP-05).
 *
 * Kein Kategorie-Zielfeld (Nicht-Ziel). Nur Design-Tokens (F-DES-09), Symbole
 * nur Lucide (F-DES-07), UI-Texte Deutsch, keine fremden Anfragen.
 */

import type { ChangeEvent } from 'react'

import { focusRing } from '../../components/ui/focusRing'
import {
  SOURCE_TARGET_FIELDS,
  sourceOptions,
  validateMapping,
  type AmountMode,
  type MappingState,
} from './mappingModel'
import { TemplatePicker } from './TemplatePicker'
import type { ImportCorrections } from './wizardModel'

const INPUT_CLASS = `min-h-10 rounded-control border border-line bg-surface-2 px-2 text-input text-text-primary ${focusRing} touch:min-h-12`

/** Kennung der Vorschlagsliste fuer die Quellfeld-Eingaben (F-IMP-03). */
const SOURCE_OPTIONS_ID = 'import-source-options'

export interface StepMappingProps {
  /** Erkannte Art (``csv``/``json``); steuert den Vorlagentyp. */
  kind: string | null
  /** Aktuelle Zuordnung. */
  mapping: MappingState
  /** Zielkonto fuer den Vorlagenvorschlag (F-IMP-05). */
  accountId: number | null
  /** Rohvorschau-Zeilen (Kopfzeile + erste Datenzeilen). */
  previewLines: readonly string[][]
  /** True, wenn die erste Zeile eine Kopfzeile ist. */
  hasHeader: boolean
  /** Aufgeloeste CSV-Formatwerte fuer die Vorlage; ``null`` bei JSON. */
  correction: ImportCorrections | null
  /** Uebernimmt eine geaenderte Zuordnung in den Assistenten. */
  onChange: (next: MappingState) => void
  /** Uebernimmt das Mapping einer Vorlage in den Assistenten (F-IMP-05). */
  onApplyTemplate: (mapping: Record<string, unknown>) => void
}

export function StepMapping({
  kind,
  mapping,
  accountId,
  previewLines,
  hasHeader,
  correction,
  onChange,
  onApplyTemplate,
}: StepMappingProps) {
  const options = sourceOptions(previewLines, hasHeader)
  const validation = validateMapping(mapping)

  const setSource = (key: string, value: string): void => {
    onChange({ ...mapping, sources: { ...mapping.sources, [key]: value } })
  }

  const setMode = (mode: AmountMode): void => {
    onChange({ ...mapping, amountMode: mode })
  }

  return (
    <div data-testid="import-step-mapping" className="flex flex-col gap-4">
      <p className="text-body text-text-secondary">
        Ordnen Sie die Quellfelder den Buchungsfeldern zu. Pflicht sind Buchungstag und Betrag.
      </p>

      <datalist id={SOURCE_OPTIONS_ID}>
        {options.map((option) => (
          <option key={option} value={option} />
        ))}
      </datalist>

      <fieldset className="flex flex-col gap-3">
        <legend className="text-small font-semibold text-text-secondary">Buchungsfelder</legend>
        {SOURCE_TARGET_FIELDS.map((field) => (
          <label key={field.key} className="flex flex-col gap-1 text-small text-text-secondary">
            {field.label}
            {field.required ? <span className="text-error"> (Pflicht)</span> : null}
            <input
              type="text"
              list={SOURCE_OPTIONS_ID}
              data-testid={`mapping-${field.key}`}
              value={mapping.sources[field.key] ?? ''}
              onChange={(event: ChangeEvent<HTMLInputElement>) => setSource(field.key, event.target.value)}
              className={INPUT_CLASS}
            />
          </label>
        ))}
      </fieldset>

      <fieldset className="flex flex-col gap-3">
        <legend className="text-small font-semibold text-text-secondary">
          Betrag <span className="text-error">(Pflicht)</span>
        </legend>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            data-testid="mapping-amount-mode-single"
            aria-pressed={mapping.amountMode === 'single'}
            onClick={() => setMode('single')}
            className={
              mapping.amountMode === 'single'
                ? 'rounded-pill border border-accent bg-accent px-3 py-1 text-small text-on-accent touch:min-h-12 touch:px-4'
                : 'rounded-pill border border-line bg-surface-2 px-3 py-1 text-small text-text-secondary touch:min-h-12 touch:px-4'
            }
          >
            Eine Spalte
          </button>
          <button
            type="button"
            data-testid="mapping-amount-mode-split"
            aria-pressed={mapping.amountMode === 'split'}
            onClick={() => setMode('split')}
            className={
              mapping.amountMode === 'split'
                ? 'rounded-pill border border-accent bg-accent px-3 py-1 text-small text-on-accent touch:min-h-12 touch:px-4'
                : 'rounded-pill border border-line bg-surface-2 px-3 py-1 text-small text-text-secondary touch:min-h-12 touch:px-4'
            }
          >
            Soll/Haben
          </button>
        </div>

        {mapping.amountMode === 'single' ? (
          <label className="flex flex-col gap-1 text-small text-text-secondary">
            Betragsspalte
            <input
              type="text"
              list={SOURCE_OPTIONS_ID}
              data-testid="mapping-amount_cents"
              value={mapping.amountSource}
              onChange={(event: ChangeEvent<HTMLInputElement>) =>
                onChange({ ...mapping, amountSource: event.target.value })
              }
              className={INPUT_CLASS}
            />
          </label>
        ) : (
          <div className="grid grid-cols-2 gap-3 touch:grid-cols-1">
            <label className="flex flex-col gap-1 text-small text-text-secondary">
              Soll (Ausgabe)
              <input
                type="text"
                list={SOURCE_OPTIONS_ID}
                data-testid="mapping-amount-soll"
                value={mapping.sollSource}
                onChange={(event: ChangeEvent<HTMLInputElement>) =>
                  onChange({ ...mapping, sollSource: event.target.value })
                }
                className={INPUT_CLASS}
              />
            </label>
            <label className="flex flex-col gap-1 text-small text-text-secondary">
              Haben (Eingang)
              <input
                type="text"
                list={SOURCE_OPTIONS_ID}
                data-testid="mapping-amount-haben"
                value={mapping.habenSource}
                onChange={(event: ChangeEvent<HTMLInputElement>) =>
                  onChange({ ...mapping, habenSource: event.target.value })
                }
                className={INPUT_CLASS}
              />
            </label>
          </div>
        )}

        <label className="flex items-center gap-2 text-small text-text-secondary">
          <input
            type="checkbox"
            data-testid="mapping-invert-sign"
            checked={mapping.invertSign}
            onChange={(event: ChangeEvent<HTMLInputElement>) =>
              onChange({ ...mapping, invertSign: event.target.checked })
            }
            className={focusRing}
          />
          Vorzeichen umkehren (Kreditkartenabrechnung)
        </label>
      </fieldset>

      {validation.valid ? (
        <p data-testid="mapping-validation" className="text-small text-success">
          Die Zuordnung ist vollstaendig.
        </p>
      ) : (
        <p role="alert" data-testid="mapping-validation" className="text-small text-error">
          Pflichtfelder fehlen: {validation.missing.join(', ')}.
        </p>
      )}

      <TemplatePicker
        accountId={accountId}
        kind={kind}
        mapping={mapping}
        correction={correction}
        onApply={onApplyTemplate}
      />
    </div>
  )
}

export default StepMapping
