/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben dem Assistenten die oeffnende
 * Funktion `openImportWizard` (T-155), damit der Import aus dem "..."-Menue der
 * Toolbar und aus dem Leerzustand ohne zusaetzlichen Host geoeffnet werden kann -
 * dasselbe Muster wie `features/export/ExportDialog.tsx` (T-152). */
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { createRoot } from 'react-dom/client'

import { Button } from '../../components/ui/Button'
import { Dialog, DialogClose } from '../../components/ui/Dialog'
import { effectiveCorrection, nextStep, previousStep, STEP_LABELS, wizardSteps, type ImportStep } from './wizardModel'
import { StepDetect } from './StepDetect'
import { StepFile } from './StepFile'
import { StepMapping } from './StepMapping'
import { StepPreview } from './StepPreview'
import { StepResult } from './StepResult'
import { useImportWizard } from './useImportWizard'

export interface ImportWizardProps {
  /** Steuerung von aussen (Radix). */
  open: boolean
  /** Sichtbarkeitswechsel (Radix). */
  onOpenChange: (open: boolean) => void
  /** Zielkonto des Imports; ``null`` ohne Kontobezug. */
  accountId: number | null
  /** Optionaler Ausloeser (direkte Verwendung). */
  trigger?: ReactNode
  className?: string
}

/** Schrittleiste Datei -> Erkennung -> Zuordnung -> Vorschau -> Import (F-IMP-01). */
function WizardStepBar({ kind, current }: { kind: string | null; current: ImportStep }) {
  const steps = wizardSteps(kind)
  return (
    <ol data-testid="import-stepbar" className="flex flex-wrap gap-2 text-small">
      {steps.map((step, index) => {
        const active = step === current
        return (
          <li
            key={step}
            aria-current={active ? 'step' : undefined}
            className={
              active
                ? 'rounded-pill border border-accent bg-accent px-3 py-1 text-on-accent'
                : 'rounded-pill border border-line bg-surface-2 px-3 py-1 text-text-secondary'
            }
          >
            {index + 1}. {STEP_LABELS[step]}
          </li>
        )
      })}
    </ol>
  )
}

/**
 * Import-Assistent (F-IMP-01/02/04, T-155).
 *
 * Fuehrt durch Datei -> Erkennung -> Zuordnung -> Vorschau -> Import; die
 * Zuordnung entfaellt beim eigenen JSON-Format (F-IMP-04). Nur Design-Tokens
 * (F-DES-09), UI-Texte Deutsch, Symbole nur Lucide (F-DES-07).
 */
export function ImportWizard({ open, onOpenChange, accountId, trigger, className }: ImportWizardProps) {
  const wizard = useImportWizard(accountId)
  const {
    step,
    kind,
    detection,
    overrides,
    previewLines,
    mapping,
    mappingValid,
    busy,
    error,
    expired,
    preview,
    previewBusy,
    previewError,
    run,
    importBusy,
    importError,
    restoreAvailable,
    restoreExisting,
    setStep,
    setMapping,
    applyTemplate,
    chooseFile,
    applyOverrides,
    retryDetect,
    loadPreview,
    executeImport,
    setRestoreExisting,
    restart,
  } = wizard

  const correction =
    detection !== null && detection.csv !== null ? effectiveCorrection(detection.csv, overrides) : null
  const next = nextStep(kind, step)
  const previous = previousStep(kind, step)
  // "Weiter" erst bei gueltiger Zuordnung (F-IMP-03).
  const canProceed = detection !== null && !busy && (step !== 'mapping' || mappingValid)

  const handleOpenChange = (nextOpen: boolean): void => {
    if (!nextOpen) {
      restart()
    }
    onOpenChange(nextOpen)
  }

  /** "Weiter" laedt beim Wechsel in die Vorschau die Zeilen-Klassifikation (F-IMP-06). */
  const goNext = (): void => {
    if (next === null) {
      return
    }
    if (next === 'preview') {
      loadPreview()
    }
    setStep(next)
  }

  return (
    <Dialog
      trigger={trigger}
      open={open}
      onOpenChange={handleOpenChange}
      title="Datei importieren"
      description="CSV oder JSON mit Formaterkennung importieren"
      className={className}
      footer={
        <>
          <DialogClose>
            <Button variant="ghost" className="touch:w-full">
              Abbrechen
            </Button>
          </DialogClose>
          {previous !== null ? (
            <Button
              variant="secondary"
              data-testid="import-back"
              disabled={busy}
              className="touch:w-full"
              onClick={() => setStep(previous)}
            >
              Zurueck
            </Button>
          ) : null}
          {next !== null ? (
            <Button
              data-testid="import-next"
              disabled={!canProceed}
              className="touch:w-full"
              onClick={goNext}
            >
              Weiter
            </Button>
          ) : null}
        </>
      }
    >
      <div data-testid="import-wizard" data-account-id={accountId ?? undefined} className="flex flex-col gap-4">
        <WizardStepBar kind={kind} current={step} />
        {step === 'file' ? (
          <StepFile
            fileName={wizard.fileName}
            fileSizeBytes={wizard.fileSizeBytes}
            busy={busy}
            error={error}
            expired={expired}
            onChoose={chooseFile}
            onRestart={restart}
          />
        ) : null}
        {step === 'detect' ? (
          <StepDetect
            kind={kind}
            correction={correction}
            previewLines={previewLines}
            busy={busy}
            error={error}
            expired={expired}
            onOverride={applyOverrides}
            onRetry={retryDetect}
            onRestart={restart}
          />
        ) : null}
        {step === 'mapping' ? (
          <StepMapping
            kind={kind}
            mapping={mapping}
            accountId={accountId}
            previewLines={previewLines}
            hasHeader={correction?.has_header ?? true}
            correction={correction}
            onChange={setMapping}
            onApplyTemplate={applyTemplate}
          />
        ) : null}
        {step === 'preview' ? (
          <StepPreview
            preview={preview}
            busy={previewBusy}
            error={previewError}
            expired={expired}
            restoreAvailable={restoreAvailable}
            restoreExisting={restoreExisting}
            onRestoreChange={setRestoreExisting}
            onReload={loadPreview}
            onRestart={restart}
          />
        ) : null}
        {step === 'import' ? (
          <StepResult
            run={run}
            busy={importBusy}
            error={importError}
            expired={expired}
            canExecute={detection !== null && accountId !== null}
            onExecute={executeImport}
            onRestart={restart}
            onFinish={() => handleOpenChange(false)}
          />
        ) : null}
      </div>
    </Dialog>
  )
}

/** Steuert den imperativ geoeffneten Assistenten und raeumt ihn beim Schliessen ab. */
function ImportWizardController({ accountId, onClose }: { accountId: number | null; onClose: () => void }) {
  const [open, setOpen] = useState(true)
  useEffect(() => {
    if (!open) {
      onClose()
    }
  }, [open, onClose])
  return <ImportWizard open={open} onOpenChange={setOpen} accountId={accountId} />
}

/**
 * Oeffnet den Import-Assistenten (F-IMP-01).
 *
 * Der Assistent wird aus dem "..."-Menue der Toolbar und aus dem Leerzustand
 * ohne eigenen Host geoeffnet; diese Funktion haengt ihn in einen eigenen
 * Wurzelknoten am Dokument und entfernt ihn beim Schliessen wieder.
 */
export function openImportWizard(context: { accountId: number | null }): void {
  const container = document.createElement('div')
  document.body.appendChild(container)
  const root = createRoot(container)
  const close = (): void => {
    root.unmount()
    container.remove()
  }
  root.render(<ImportWizardController accountId={context.accountId} onClose={close} />)
}

export default ImportWizard
