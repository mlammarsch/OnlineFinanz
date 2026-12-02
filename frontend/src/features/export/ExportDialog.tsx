/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben dem Dialog die oeffnende
 * Funktion `openExportDialog` (T-152), damit der Export aus dem "..."-Menue der
 * Toolbar ohne zusaetzlichen Host geoeffnet werden kann - dasselbe Muster wie
 * `components/ui/ConflictDialog.tsx` (reine Funktion neben der Komponente). */
import { ClipboardCopy, Download } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { createRoot } from 'react-dom/client'

import type { CsvOptions, ExportFormat, ExportProfile, ExportScope, TransactionPeriod } from '../../api/types'
import { Button } from '../../components/ui/Button'
import { ConflictDialog, type ConflictField } from '../../components/ui/ConflictDialog'
import { Dialog, DialogClose } from '../../components/ui/Dialog'
import { useExport, type ProfileUpdateResult } from './useExport'
import {
  CSV_COLUMN_LABELS,
  CsvOptions as CsvOptionsForm,
  DEFAULT_CSV_OPTIONS,
  csvValueFromProfile,
  type CsvOptionsValue,
} from './CsvOptions'
import {
  buildExportRequest,
  exportScopeFor,
  type ExportRouteContext,
} from './exportRequest'
import { DEFAULT_VIEW_STATE, type ViewState } from '../view/useViewParams'

/**
 * Export-Dialog (F-EXP-01..05, F-CON-02).
 *
 * Der Dialog exportiert die aktuelle Ansicht (Konto, Gruppe, Suchtreffer oder -
 * aus der Auswahl, T-154) als CSV, JSON oder Markdown. Fuer CSV waehlt der
 * Nutzer ein Exportprofil (Standard zuerst), aendert Trennzeichen, Dezimal-,
 * Datumsformat, Kodierung und Spaltenauswahl/-reihenfolge und kann die Einstel-
 * lungen als Profil speichern oder ein Profil mit Versionspruefung aktualisieren
 * (Konfliktdialog mit beiden Staenden bei 409).
 *
 * Zeitraum und Filter der Ansicht gelten (F-EXP-02) und werden angezeigt.
 * Herunterladen laeuft als Blob mit Dateiname aus ``Content-Disposition``;
 * Markdown laesst sich zusaetzlich in die Zwischenablage kopieren (mit
 * markiertem Textfeld als Rueckfall, F-EXP-05). Eine zu grosse Menge meldet der
 * Server als 413 und der Dialog zeigt den Klartext (F-EXP-01).
 *
 * Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), UI-Texte Deutsch,
 * keine Anfragen an fremde Server.
 */

/** Deutsche Beschriftung je Zeitraum (F-EXP-02). */
const PERIOD_LABELS: Record<TransactionPeriod, string> = {
  '30': 'Letzte 30 Tage',
  '90': 'Letzte 90 Tage',
  '365': 'Letzte 365 Tage',
  current_year: 'Laufendes Jahr',
  previous_year: 'Vorjahr',
  custom: 'Frei von-bis',
  all: 'Alle',
}

/** Bereichsbeschreibung des Exports (F-EXP-01). */
function scopeLabel(scope: ExportScope, count: number): string {
  switch (scope) {
    case 'account':
      return 'Dieses Konto'
    case 'group':
      return 'Diese Gruppe'
    case 'search':
      return 'Suchtreffer'
    case 'selection':
      return `Auswahl (${count})`
    default:
      return 'Alle Konten'
  }
}

/** Sichtbare Zeitraumbeschreibung der Ansicht (F-EXP-02). */
function periodLabel(view: ViewState): string {
  if (view.period === 'custom') {
    return `${view.from ?? 'offen'} bis ${view.to ?? 'offen'}`
  }
  return PERIOD_LABELS[view.period]
}

/** Uebersetzt die Dialogwerte in CSV-Optionen fuer die Anfrage (F-EXP-03). */
function toCsvOptions(value: CsvOptionsValue): CsvOptions {
  return {
    delimiter: value.delimiter,
    decimal_separator: value.decimal_separator,
    date_format: value.date_format,
    encoding: value.encoding,
    columns: [...value.columns],
    guard_formulas: value.guard_formulas,
  }
}

/** Formatoptionen eines Profils ohne Spalten (Spalten stehen separat, F-EXP-03). */
function profileOptions(value: CsvOptionsValue): Record<string, unknown> {
  return {
    delimiter: value.delimiter,
    decimal_separator: value.decimal_separator,
    date_format: value.date_format,
    encoding: value.encoding,
    guard_formulas: value.guard_formulas,
  }
}

/** Kurzbeschreibung der Formatoptionen fuer den Konfliktdialog (F-CON-02). */
function describeOptions(value: CsvOptionsValue): string {
  return `Trennzeichen ${value.delimiter}, Dezimal ${value.decimal_separator}, Datum ${value.date_format}, ${value.encoding}`
}

/** Kurzbeschreibung der gespeicherten Optionen eines Profils (F-CON-02). */
function describeProfileOptions(profile: ExportProfile): string {
  const value = csvValueFromProfile(profile.options, profile.columns)
  return describeOptions(value)
}

/** Spaltennamen eines Profils als Text (F-CON-02). */
function describeColumns(columns: readonly string[]): string {
  return columns.map((key) => CSV_COLUMN_LABELS[key] ?? key).join(', ')
}

export interface ExportDialogProps {
  /** Steuerung von aussen. */
  open: boolean
  /** Sichtbarkeitswechsel (Radix). */
  onOpenChange: (open: boolean) => void
  /** Ansichtszustand der URL (F-EXP-02); Standard ist der Standardzustand. */
  view?: ViewState
  /** Routenbezug der Ansicht; Standard ohne Bezug (alle Konten). */
  route?: ExportRouteContext
  /** Erzwungener Umfang, z. B. `selection` (T-154). */
  scope?: ExportScope
  /** Explizite Buchungs-IDs fuer `scope=selection` (T-154). */
  transactionIds?: number[]
  /** Optionaler Ausloeser (direkte Verwendung, z. B. T-154). */
  trigger?: ReactNode
  className?: string
}

const NO_ROUTE: ExportRouteContext = { accountId: null, groupId: null, searchView: false }

export function ExportDialog({
  open,
  onOpenChange,
  view = DEFAULT_VIEW_STATE,
  route = NO_ROUTE,
  scope: forcedScope,
  transactionIds,
  trigger,
  className,
}: ExportDialogProps) {
  const exportState = useExport()
  const {
    profiles,
    profilesError,
    busy,
    message,
    error,
    reset,
    download,
    copyMarkdown,
    saveProfile,
    updateProfile,
  } = exportState

  const [format, setFormat] = useState<ExportFormat>('csv')
  const [selectedOverride, setSelectedOverride] = useState<ExportProfile | null>(null)
  const [csvOverride, setCsvOverride] = useState<CsvOptionsValue | null>(null)
  const [nameOverride, setNameOverride] = useState<string | null>(null)
  const [fallbackText, setFallbackText] = useState<string | null>(null)
  const [conflict, setConflict] = useState<ExportProfile | null>(null)

  const fallbackRef = useRef<HTMLTextAreaElement>(null)

  const ids = transactionIds ?? []
  const scope = exportScopeFor(route, forcedScope)

  // Standardprofil zuerst (F-EXP-03), bis der Nutzer selbst etwas waehlt; die
  // Auswahl wird abgeleitet, damit kein Zustand im Effekt gesetzt werden muss.
  const defaultProfile = useMemo(
    () => profiles.find((profile) => profile.is_default) ?? profiles[0] ?? null,
    [profiles],
  )
  const selected = selectedOverride ?? defaultProfile
  const csvValue =
    csvOverride ??
    (defaultProfile === null
      ? DEFAULT_CSV_OPTIONS
      : csvValueFromProfile(defaultProfile.options, defaultProfile.columns))
  const profileName = nameOverride ?? selected?.name ?? ''

  // Markiertes Rueckfall-Textfeld bei fehlendem Zwischenablage-Zugriff (F-EXP-05).
  useEffect(() => {
    if (fallbackText !== null) {
      fallbackRef.current?.focus()
      fallbackRef.current?.select()
    }
  }, [fallbackText])

  const request = useMemo(
    () =>
      buildExportRequest({
        view,
        route,
        format,
        scope: forcedScope,
        transactionIds,
        profileId: format === 'csv' && selected !== null ? selected.id : undefined,
        csv: format === 'csv' ? toCsvOptions(csvValue) : undefined,
      }),
    [view, route, format, forcedScope, transactionIds, selected, csvValue],
  )

  const selectFormat = (next: ExportFormat) => {
    reset()
    setFallbackText(null)
    setFormat(next)
  }

  const selectProfile = (profileId: number) => {
    const profile = profiles.find((item) => item.id === profileId)
    if (profile === undefined) {
      return
    }
    setSelectedOverride(profile)
    setCsvOverride(csvValueFromProfile(profile.options, profile.columns))
    setNameOverride(profile.name)
    reset()
  }

  const handleSave = async (): Promise<void> => {
    const profile = await saveProfile({
      name: profileName.trim(),
      options: profileOptions(csvValue),
      columns: [...csvValue.columns],
    })
    if (profile !== null) {
      setSelectedOverride(profile)
      setNameOverride(profile.name)
    }
  }

  const applyUpdate = async (version: number): Promise<ProfileUpdateResult> => {
    if (selected === null) {
      return { ok: false, conflict: null }
    }
    return updateProfile(selected.id, {
      version,
      name: profileName.trim(),
      options: profileOptions(csvValue),
      columns: [...csvValue.columns],
    })
  }

  const handleUpdate = async (): Promise<void> => {
    if (selected === null) {
      return
    }
    const result = await applyUpdate(selected.version)
    if (result.ok) {
      setSelectedOverride(result.profile)
      setNameOverride(result.profile.name)
    } else if (result.conflict !== null) {
      setConflict(result.conflict)
    }
  }

  const handleDownload = (): void => {
    setFallbackText(null)
    void download(request)
  }

  const handleCopy = async (): Promise<void> => {
    const text = await copyMarkdown(request)
    setFallbackText(text)
  }

  const conflictFields: ConflictField[] =
    conflict === null
      ? []
      : [
          { key: 'name', label: 'Name', mine: profileName, current: conflict.name },
          {
            key: 'options',
            label: 'Formatoptionen',
            mine: describeOptions(csvValue),
            current: describeProfileOptions(conflict),
          },
          {
            key: 'columns',
            label: 'Spalten',
            mine: describeColumns(csvValue.columns),
            current: describeColumns(conflict.columns),
          },
        ]

  const handleOpenChange = (next: boolean): void => {
    if (!next) {
      setSelectedOverride(null)
      setCsvOverride(null)
      setNameOverride(null)
      setFallbackText(null)
      setConflict(null)
      reset()
    }
    onOpenChange(next)
  }

  return (
    <>
      <Dialog
        trigger={trigger}
        open={open}
        onOpenChange={handleOpenChange}
        title="Exportieren"
        description="Aktuelle Ansicht als CSV, JSON oder Markdown"
        className={className}
        footer={
          <>
            {format === 'md' ? (
              <Button
                variant="secondary"
                data-testid="export-copy-md"
                disabled={busy}
                className="touch:w-full"
                onClick={() => {
                  void handleCopy()
                }}
              >
                <ClipboardCopy aria-hidden="true" className="size-4" />
                In Zwischenablage kopieren
              </Button>
            ) : null}
            <DialogClose>
              <Button variant="ghost" className="touch:w-full">
                Abbrechen
              </Button>
            </DialogClose>
            <Button
              data-testid="export-download"
              disabled={busy || (scope === 'selection' && ids.length === 0)}
              className="touch:w-full"
              onClick={handleDownload}
            >
              <Download aria-hidden="true" className="size-4" />
              Herunterladen
            </Button>
          </>
        }
      >
        <div className="flex flex-col gap-4">
          <div data-testid="export-scope" className="flex flex-wrap gap-x-4 gap-y-1 text-body text-text-secondary">
            <span>
              Umfang: <span className="text-text-primary">{scopeLabel(scope, ids.length)}</span>
            </span>
            <span data-testid="export-period">
              Zeitraum: <span className="text-text-primary">{periodLabel(view)}</span>
            </span>
          </div>

          <fieldset className="flex flex-col gap-2">
            <legend className="text-small font-semibold text-text-secondary">Format</legend>
            <div className="flex flex-wrap gap-2">
              {(
                [
                  ['csv', 'CSV'],
                  ['json', 'JSON'],
                  ['md', 'Markdown'],
                ] as const
              ).map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  data-testid={`export-format-${value}`}
                  aria-pressed={format === value}
                  disabled={busy}
                  onClick={() => selectFormat(value)}
                  className={
                    format === value
                      ? 'rounded-pill border border-accent bg-accent px-3 py-1 text-small text-on-accent touch:min-h-12 touch:px-4'
                      : 'rounded-pill border border-line bg-surface-2 px-3 py-1 text-small text-text-secondary touch:min-h-12 touch:px-4'
                  }
                >
                  {label}
                </button>
              ))}
            </div>
          </fieldset>

          {format === 'csv' ? (
            <div className="flex flex-col gap-3">
              <label className="flex flex-col gap-1 text-small text-text-secondary">
                Profil
                <select
                  data-testid="export-profile-select"
                  disabled={busy || profiles.length === 0}
                  value={selected === null ? '' : String(selected.id)}
                  onChange={(event) => selectProfile(Number(event.target.value))}
                  className="min-h-10 rounded-control border border-line bg-surface-2 px-2 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
                >
                  {profiles.length === 0 ? <option value="">Kein Profil</option> : null}
                  {profiles.map((profile) => (
                    <option key={profile.id} value={profile.id}>
                      {profile.name}
                      {profile.is_default ? ' (Standard)' : ''}
                    </option>
                  ))}
                </select>
              </label>

              <CsvOptionsForm value={csvValue} onChange={setCsvOverride} disabled={busy} />

              <div className="flex flex-wrap items-end gap-2 border-t border-line pt-3">
                <label className="flex min-w-40 flex-1 flex-col gap-1 text-small text-text-secondary">
                  Als Profil speichern
                  <input
                    type="text"
                    data-testid="export-profile-name"
                    value={profileName}
                    disabled={busy}
                    placeholder="Profilname"
                    onChange={(event) => setNameOverride(event.target.value)}
                    className="min-h-10 rounded-control border border-line bg-surface-2 px-3 text-input text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent touch:min-h-12"
                  />
                </label>
                <Button
                  variant="secondary"
                  data-testid="export-save-profile"
                  disabled={busy || profileName.trim() === ''}
                  onClick={() => {
                    void handleSave()
                  }}
                >
                  Als Profil speichern
                </Button>
                <Button
                  variant="secondary"
                  data-testid="export-update-profile"
                  disabled={busy || selected === null}
                  onClick={() => {
                    void handleUpdate()
                  }}
                >
                  Profil aktualisieren
                </Button>
              </div>
            </div>
          ) : null}

          {profilesError !== null ? (
            <p className="text-small text-error">Profile konnten nicht geladen werden: {profilesError}</p>
          ) : null}

          {error !== null ? (
            <p role="alert" data-testid="export-error" className="text-body text-error">
              {error}
            </p>
          ) : null}

          {message !== null ? (
            <p data-testid="export-message" className="text-small text-text-secondary">
              {message}
            </p>
          ) : null}

          {fallbackText !== null ? (
            <label className="flex flex-col gap-1 text-small text-text-secondary">
              Markdown (bitte kopieren)
              <textarea
                ref={fallbackRef}
                data-testid="export-fallback-text"
                readOnly
                value={fallbackText}
                className="h-32 rounded-control border border-line bg-surface-2 p-2 font-mono text-small text-text-primary"
              />
            </label>
          ) : null}
        </div>
      </Dialog>

      {conflict !== null ? (
        <ConflictDialog
          open={conflict !== null}
          onOpenChange={(next: boolean) => {
            if (!next) {
              setConflict(null)
            }
          }}
          fields={conflictFields}
          onTakeMine={() => {
            void (async () => {
              const result = await applyUpdate(conflict.version)
              if (result.ok) {
                setSelectedOverride(result.profile)
                setNameOverride(result.profile.name)
              }
              setConflict(null)
            })()
          }}
          onKeepCurrent={() => {
            setSelectedOverride(conflict)
            setCsvOverride(csvValueFromProfile(conflict.options, conflict.columns))
            setNameOverride(conflict.name)
            setConflict(null)
          }}
        />
      ) : null}
    </>
  )
}

/** Kontext zum Oeffnen des Export-Dialogs aus dem "..."-Menue (F-EXP-01). */
export interface ExportDialogContext {
  /** Ansichtszustand der aktuellen URL (F-EXP-02). */
  view: ViewState
  /** Routenbezug der aktuellen Ansicht. */
  route: ExportRouteContext
  /** Erzwungener Umfang (z. B. `selection`). */
  scope?: ExportScope
  /** Explizite Buchungs-IDs fuer `scope=selection` (T-154). */
  transactionIds?: number[]
}

/** Steuert den imperativ geoeffneten Dialog und raeumt ihn beim Schliessen ab. */
function ExportDialogController({
  context,
  onClose,
}: {
  context: ExportDialogContext
  onClose: () => void
}) {
  const [open, setOpen] = useState(true)
  useEffect(() => {
    if (!open) {
      onClose()
    }
  }, [open, onClose])
  return (
    <ExportDialog
      open={open}
      onOpenChange={setOpen}
      view={context.view}
      route={context.route}
      scope={context.scope}
      transactionIds={context.transactionIds}
    />
  )
}

/**
 * Oeffnet den Export-Dialog aus dem "..."-Menue der Toolbar (F-EXP-01/02).
 *
 * Der Dialog braucht den Router-Kontext der aufrufenden Ansicht (Ansichtszustand
 * und Kontobezug); weil er aus einem Menue-Eintrag ohne eigenen Host geoeffnet
 * wird, haengt diese Funktion ihn in einen eigenen Wurzelknoten am Dokument.
 * Beim Schliessen wird der Knoten wieder entfernt.
 */
export function openExportDialog(context: ExportDialogContext): void {
  const container = document.createElement('div')
  document.body.appendChild(container)
  const root = createRoot(container)
  const close = (): void => {
    root.unmount()
    container.remove()
  }
  root.render(<ExportDialogController context={context} onClose={close} />)
}

export default ExportDialog
