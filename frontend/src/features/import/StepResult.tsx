/**
 * Schritt "Import" des Import-Assistenten (T-158; F-IMP-06/07).
 *
 * Fuehrt ``POST /api/import/execute`` aus und zeigt das Ergebnis des Laufs:
 * Laufstatus, Zaehler (neu / uebersprungen / Verdacht / fehlerhaft) und die
 * Fehlerzeilen (F-IMP-06). Nach einem erfolgreichen Lauf sind Liste und Konten
 * bereits neu geladen (Invalidierung, F-UI-07).
 *
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), UI-Texte Deutsch,
 * keine fremden Anfragen.
 */

import { AlertCircle, CheckCircle2, RefreshCw } from 'lucide-react'

import { Button } from '../../components/ui/Button'
import type { ImportRun } from '../../api/types'

/** Deutsche Beschriftung des Laufstatus (F-SYN-07, F-IMP-06). */
const RUN_STATUS_LABELS: Record<string, string> = {
  erfolgreich: 'Erfolgreich',
  teilweise: 'Teilweise abgeschlossen',
  fehler: 'Fehlerhaft',
  laeuft: 'Laeuft',
  abgebrochen: 'Abgebrochen',
  zeitueberschreitung: 'Zeitueberschreitung',
}

/** Deutsche Beschriftung eines Laufstatus; unbekannte Werte bleiben sichtbar. */
function runStatusLabel(status: string): string {
  return RUN_STATUS_LABELS[status] ?? status
}

export interface StepResultProps {
  /** Ausgeführter Lauf; ``null``, solange der Import nicht gestartet wurde. */
  run: ImportRun | null
  /** True, waehrend der Import laeuft. */
  busy: boolean
  /** Klartext eines Importfehlers. */
  error: string | null
  /** True, wenn der Upload-Token abgelaufen ist (F-IMP-01). */
  expired: boolean
  /** True, wenn der Import gestartet werden darf (Token und Konto vorhanden). */
  canExecute: boolean
  /** Startet den Import (F-IMP-06). */
  onExecute: () => void
  /** Beginnt mit einer neuen Datei (abgelaufener Token). */
  onRestart: () => void
  /** Schliesst den Assistenten nach getaner Arbeit. */
  onFinish: () => void
}

export function StepResult({
  run,
  busy,
  error,
  expired,
  canExecute,
  onExecute,
  onRestart,
  onFinish,
}: StepResultProps) {
  if (expired) {
    return (
      <div data-testid="import-step-result" className="flex flex-col gap-2">
        <p role="alert" data-testid="import-result-expired" className="text-body text-error">
          {error ?? 'Der Upload ist abgelaufen oder unbekannt.'}
        </p>
        <Button variant="secondary" data-testid="import-restart" onClick={onRestart} className="touch:w-full">
          Neue Datei waehlen
        </Button>
      </div>
    )
  }

  if (run === null) {
    return (
      <div data-testid="import-step-result" className="flex flex-col gap-3">
        <p className="text-body text-text-secondary">
          Der Import legt neue Buchungen an, ueberspringt bereits vorhandene und protokolliert den Lauf.
        </p>
        {error !== null ? (
          <p role="alert" data-testid="import-result-error" className="flex items-center gap-2 text-body text-error">
            <AlertCircle aria-hidden="true" className="size-4 shrink-0" />
            {error}
          </p>
        ) : null}
        <Button
          data-testid="import-execute"
          disabled={busy || !canExecute}
          onClick={onExecute}
          className="touch:w-full"
        >
          {busy ? 'Import laeuft ...' : 'Import ausfuehren'}
        </Button>
      </div>
    )
  }

  const ok = run.status === 'erfolgreich' || run.status === 'teilweise'
  return (
    <div data-testid="import-step-result" className="flex flex-col gap-3">
      <p
        data-testid="import-result-status"
        className={`flex items-center gap-2 text-body font-semibold ${ok ? 'text-success' : 'text-error'}`}
      >
        {ok ? (
          <CheckCircle2 aria-hidden="true" className="size-5 shrink-0" />
        ) : (
          <AlertCircle aria-hidden="true" className="size-5 shrink-0" />
        )}
        {runStatusLabel(run.status)}
      </p>

      {run.message !== null ? (
        <p data-testid="import-result-message" className="text-body text-text-secondary">
          {run.message}
        </p>
      ) : null}

      <div data-testid="import-result-summary" className="flex flex-wrap gap-3 text-small">
        <span data-testid="import-result-new" className="rounded-pill border border-line bg-surface-2 px-3 py-1">
          Neu: <span className="font-semibold">{run.new_count}</span>
        </span>
        <span data-testid="import-result-skipped" className="rounded-pill border border-line bg-surface-2 px-3 py-1">
          Uebersprungen: <span className="font-semibold">{run.skipped_count}</span>
        </span>
        <span data-testid="import-result-suspected" className="rounded-pill border border-line bg-surface-2 px-3 py-1">
          Verdacht: <span className="font-semibold">{run.suspected_count}</span>
        </span>
        <span data-testid="import-result-failed" className="rounded-pill border border-line bg-surface-2 px-3 py-1">
          Fehlerhaft: <span className="font-semibold">{run.failed_count}</span>
        </span>
      </div>

      {run.errors.length > 0 ? (
        <div className="flex flex-col gap-1">
          <p className="text-small font-semibold text-text-secondary">Fehlerzeilen</p>
          <ul data-testid="import-result-errors" className="flex flex-col gap-1 text-small text-error">
            {run.errors.map((entry) => (
              <li key={entry.id}>
                {entry.row_no === null ? entry.message : `Zeile ${entry.row_no}: ${entry.message}`}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="flex flex-wrap gap-2">
        <Button data-testid="import-finish" onClick={onFinish} className="touch:w-full">
          Fertig
        </Button>
        <Button variant="secondary" data-testid="import-again" onClick={onRestart} className="touch:w-full">
          <RefreshCw aria-hidden="true" className="size-4" />
          Weitere Datei importieren
        </Button>
      </div>
    </div>
  )
}

export default StepResult
