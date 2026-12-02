/**
 * Zustand und Netzzugriff des Import-Assistenten (T-155/T-158; F-IMP-01..07).
 *
 * Der Assistent traegt keinen Serverzustand: Die gewaehlte Datei liegt nur im
 * Arbeitsspeicher des Browsers, die Bytes gehen bei jeder Erkennung erneut als
 * Anfragekoerper an ``POST /api/import/detect`` (T-100-Entscheidung). Manuelle
 * Korrekturwerte (F-IMP-02) werden als Abfrageparameter mitgeschickt und loesen
 * ein erneutes ``detect`` aus; die Antwort traegt einen neuen Upload-Token.
 *
 * Vorschau und Ausfuehrung (T-158, F-IMP-06/07) laufen ueber denselben
 * Upload-Token: ``POST /api/import/preview`` klassifiziert jede Zeile
 * (neu/vorhanden/Verdachtsdublette) und ``POST /api/import/execute`` legt den
 * Import-Lauf an. Die Wiederherstellungsoption (F-IMP-07) wird nur angeboten,
 * wenn die Datei Notiz, Kennzeichen oder externe Referenz traegt (eigenes
 * JSON-Format); sie ist standardmaessig aus.
 *
 * Die Gr-Entscheidung: Ein Upload-Token kann nach seiner Frist ablaufen
 * (Standard 300 s, T-100). Meldet der Server "Der Upload ist abgelaufen ..."
 * (Klartext, ``details.field = token``), setzt der Assistent den Zustand
 * ``expired`` und bietet den erneuten Upload an, statt die rohe Meldung zu
 * zeigen (F-IMP-01).
 *
 * Der Zustand ist eine reine React-Zustandsmaschine; die reine Logik liegt in
 * {@link ./wizardModel.ts} und {@link ./mappingModel.ts}. Die Verdrahtung im
 * App-Baum belegen die Browser-E2E-Tests ``tests/e2e/m6/test_import_detect.py``
 * (T-155) und ``tests/e2e/m6/test_import_preview.py`` (T-158).
 */

import { useCallback, useState } from 'react'

import { ApiError, apiFetch } from '../../api/client'
import { queryKeys } from '../../api/keys'
import { queryClient } from '../../api/queryClient'
import type {
  ImportDetection,
  ImportExecuteRequest,
  ImportPreviewResponse,
  ImportRun,
  ImportSourceRequest,
} from '../../api/types'
import {
  emptyMapping,
  mappingFromTemplate,
  toMappingRequest,
  validateMapping,
  type MappingState,
} from './mappingModel'
import {
  correctionQueryParams,
  effectiveCorrection,
  rawPreviewRows,
  type ImportCorrections,
  type ImportStep,
} from './wizardModel'

/** Fester Ersatztext, wenn ein Fehler keinen Klartext traegt (F-IMP-01). */
const GENERIC_ERROR = 'Die Datei konnte nicht erkannt werden.'

/** Fester Ersatztext fuer Vorschau und Ausfuehrung (F-IMP-06). */
const GENERIC_PREVIEW_ERROR = 'Die Vorschau konnte nicht erstellt werden.'
const GENERIC_IMPORT_ERROR = 'Der Import konnte nicht ausgefuehrt werden.'

/** Klartext bei fehlender Verbindung (gleiche Quelle wie der API-Wrapper). */
const NETWORK_ERROR = 'Der Server ist nicht erreichbar. Bitte die Verbindung pruefen.'

/** TextDecoder-Kennungen je API-Kodierung (cp1252 heisst dort windows-1252). */
const TEXT_DECODER_LABELS: Record<string, string> = {
  'utf-8': 'utf-8',
  'utf-8-sig': 'utf-8',
  cp1252: 'windows-1252',
}

/** Oeffentliche Steuerflaeche des Assistenten fuer die Komponenten. */
export interface ImportWizardController {
  step: ImportStep
  fileName: string | null
  fileSizeBytes: number | null
  kind: string | null
  detection: ImportDetection | null
  /** Upload-Token aus ``POST /api/import/detect`` (F-IMP-01). */
  token: string | null
  overrides: Partial<ImportCorrections>
  previewLines: string[][]
  /** Zuordnung Quellfeld -> Buchungsfeld (F-IMP-03). */
  mapping: MappingState
  /** True, wenn die Zuordnung alle Pflichtfelder traegt (F-IMP-03). */
  mappingValid: boolean
  busy: boolean
  error: string | null
  expired: boolean
  /** Vorschau je Zeile (F-IMP-06); ``null`` vor dem Laden. */
  preview: ImportPreviewResponse | null
  previewBusy: boolean
  previewError: string | null
  /** Ausgeführter Import-Lauf mit Zaehlern und Fehlerzeilen (F-IMP-06). */
  run: ImportRun | null
  importBusy: boolean
  importError: string | null
  /** True, wenn die Datei Notiz/Kennzeichen/externe Referenz traegt (F-IMP-07). */
  restoreAvailable: boolean
  /** Wiederherstellung fuer bereits vorhandene Buchungen (Standard aus, F-IMP-07). */
  restoreExisting: boolean
  setStep: (step: ImportStep) => void
  /** Uebernimmt eine geaenderte Zuordnung (F-IMP-03). */
  setMapping: (mapping: MappingState) => void
  /** Uebernimmt das Mapping einer angewendeten Vorlage (F-IMP-05). */
  applyTemplate: (mapping: Record<string, unknown>) => void
  chooseFile: (file: File) => void
  applyOverrides: (patch: Partial<ImportCorrections>) => void
  retryDetect: () => void
  /** Laedt die Zeilen-Vorschau (F-IMP-06). */
  loadPreview: () => void
  /** Fuehrt den Import aus (F-IMP-06/07). */
  executeImport: () => void
  /** Schaltet die Wiederherstellung um (F-IMP-07). */
  setRestoreExisting: (value: boolean) => void
  restart: () => void
}

/** Baut die Detect-URL samt Korrekturparametern (F-IMP-02). */
function detectUrl(corrections: ImportCorrections | null): string {
  if (corrections === null) {
    return '/api/import/detect'
  }
  const query = new URLSearchParams(correctionQueryParams(corrections)).toString()
  return query === '' ? '/api/import/detect' : `/api/import/detect?${query}`
}

/** Uebersetzt eine Fehlerantwort in einen ``ApiError`` mit dem Server-Klartext. */
async function readError(response: Response): Promise<ApiError> {
  let message = `Der Upload ist fehlgeschlagen (Status ${response.status}).`
  let details: Record<string, unknown> = {}
  try {
    const body: unknown = await response.json()
    if (typeof body === 'object' && body !== null) {
      const record = body as Record<string, unknown>
      if (typeof record.message === 'string' && record.message !== '') {
        message = record.message
      }
      if (typeof record.details === 'object' && record.details !== null) {
        details = record.details as Record<string, unknown>
      }
    }
  } catch {
    // Kein JSON-Koerper; der Standardtext bleibt erhalten.
  }
  return new ApiError(response.status, 'import_error', message, details)
}

/**
 * Sendet die Datei an ``POST /api/import/detect`` (F-IMP-01/02/04).
 *
 * Der Anfragekoerper sind die rohen Bytes (nicht JSON), deshalb nutzt diese
 * Funktion ``fetch`` direkt statt des JSON-Wrappers; Fehler werden in einen
 * ``ApiError`` mit dem Server-Klartext uebersetzt.
 */
export async function detectImportRequest(
  file: File,
  corrections: ImportCorrections | null,
): Promise<ImportDetection> {
  let response: Response
  try {
    response = await fetch(detectUrl(corrections), {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/octet-stream' },
      body: file,
    })
  } catch {
    throw new ApiError(0, 'network_error', NETWORK_ERROR)
  }
  if (!response.ok) {
    throw await readError(response)
  }
  return (await response.json()) as ImportDetection
}

/** Klartext eines Fehlers; nie ein Geheimnis (N-SEC-02). */
function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiError && error.message !== '') {
    return error.message
  }
  return fallback
}

/** True, wenn der Upload-Token abgelaufen oder unbekannt ist (F-IMP-01, T-100). */
export function isUploadExpired(error: unknown): boolean {
  if (error instanceof ApiError) {
    return error.details.field === 'token' || error.message.includes('abgelaufen')
  }
  return false
}

/** Dekodiert die Datei mit der gewaehlten Kodierung fuer die Rohvorschau (F-IMP-02). */
async function decodeFile(file: File, encoding: string): Promise<string> {
  const buffer = await file.arrayBuffer()
  const label = TEXT_DECODER_LABELS[encoding] ?? 'utf-8'
  try {
    return new TextDecoder(label).decode(buffer)
  } catch {
    return new TextDecoder('utf-8').decode(buffer)
  }
}

/**
 * Prueft, ob das eigene JSON-Dokument Notiz, Kennzeichen oder externe Referenz
 * traegt (F-IMP-07).
 *
 * Nur dann bietet der Assistent die Wiederherstellung an; gemappte CSV- und
 * Fremd-JSON-Dateien tragen diese Felder nicht. Die Pruefung ist rein lesend und
 * veraendert die Datei nicht.
 */
export async function fileCarriesRestoreValues(file: File): Promise<boolean> {
  let parsed: unknown
  try {
    parsed = JSON.parse(await decodeFile(file, 'utf-8'))
  } catch {
    return false
  }
  if (typeof parsed !== 'object' || parsed === null) {
    return false
  }
  const transactions = (parsed as Record<string, unknown>).transactions
  if (!Array.isArray(transactions)) {
    return false
  }
  return transactions.some((entry) => {
    if (typeof entry !== 'object' || entry === null) {
      return false
    }
    const transaction = entry as Record<string, unknown>
    const note = transaction.note
    const externalRef = transaction.external_ref
    return (
      (typeof note === 'string' && note.trim() !== '') ||
      transaction.checked === true ||
      transaction.reconciled === true ||
      (typeof externalRef === 'string' && externalRef.trim() !== '')
    )
  })
}

/** Invalidiert die vom Import betroffenen Abfragen (F-IMP-06, F-UI-07). */
function invalidateAfterImport(): void {
  void queryClient.invalidateQueries({ queryKey: queryKeys.transactions.root })
  void queryClient.invalidateQueries({ queryKey: queryKeys.accounts.root })
  void queryClient.invalidateQueries({ queryKey: queryKeys.groups.root })
  void queryClient.invalidateQueries({ queryKey: queryKeys.reconciliation.root })
}

/**
 * Zustandsmaschine des Import-Assistenten (F-IMP-01..07).
 *
 * ``chooseFile`` legt die Datei ab, springt auf den Schritt "Erkennung" und
 * erkennt ohne Korrektur. ``applyOverrides`` und ``retryDetect`` loesen mit den
 * aktuellen Korrekturwerten ein erneutes ``detect`` aus. ``loadPreview`` und
 * ``executeImport`` nutzen den Upload-Token; ``restart`` setzt den Assistenten
 * auf den Anfang zurueck (auch fuer den abgelaufenen Token).
 */
export function useImportWizard(accountId: number | null): ImportWizardController {
  const [step, setStep] = useState<ImportStep>('file')
  const [file, setFile] = useState<File | null>(null)
  const [detection, setDetection] = useState<ImportDetection | null>(null)
  const [kind, setKind] = useState<string | null>(null)
  const [overrides, setOverrides] = useState<Partial<ImportCorrections>>({})
  const [previewLines, setPreviewLines] = useState<string[][]>([])
  const [mapping, setMapping] = useState<MappingState>(emptyMapping)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [expired, setExpired] = useState(false)
  const [preview, setPreview] = useState<ImportPreviewResponse | null>(null)
  const [previewBusy, setPreviewBusy] = useState(false)
  const [previewError, setPreviewError] = useState<string | null>(null)
  const [run, setRun] = useState<ImportRun | null>(null)
  const [importBusy, setImportBusy] = useState(false)
  const [importError, setImportError] = useState<string | null>(null)
  const [restoreAvailable, setRestoreAvailable] = useState(false)
  const [restoreExisting, setRestoreExisting] = useState(false)

  const runDetect = useCallback(
    async (
      target: File,
      corrections: ImportCorrections | null,
      patch: Partial<ImportCorrections>,
    ): Promise<void> => {
      setBusy(true)
      setError(null)
      setExpired(false)
      setPreview(null)
      setPreviewError(null)
      setRun(null)
      setImportError(null)
      setRestoreExisting(false)
      try {
        const result = await detectImportRequest(target, corrections)
        const merged = result.csv === null ? null : effectiveCorrection(result.csv, patch)
        setDetection(result)
        setKind(result.kind)
        setRestoreAvailable(result.kind === 'own_json' ? await fileCarriesRestoreValues(target) : false)
        if (merged === null) {
          setPreviewLines([])
        } else {
          const text = await decodeFile(target, merged.encoding)
          setPreviewLines(
            rawPreviewRows(text, {
              delimiter: merged.delimiter,
              skipRows: merged.skip_rows,
              hasHeader: merged.has_header,
            }),
          )
        }
      } catch (err) {
        setDetection(null)
        setKind(null)
        setPreviewLines([])
        setRestoreAvailable(false)
        setExpired(isUploadExpired(err))
        setError(errorMessage(err, GENERIC_ERROR))
      } finally {
        setBusy(false)
      }
    },
    [],
  )

  const chooseFile = useCallback(
    (target: File): void => {
      setFile(target)
      setOverrides({})
      setStep('detect')
      void runDetect(target, null, {})
    },
    [runDetect],
  )

  const applyOverrides = useCallback(
    (patch: Partial<ImportCorrections>): void => {
      if (file === null) {
        return
      }
      const nextOverrides = { ...overrides, ...patch }
      setOverrides(nextOverrides)
      const corrections =
        detection !== null && detection.csv !== null
          ? effectiveCorrection(detection.csv, nextOverrides)
          : null
      if (corrections !== null) {
        void runDetect(file, corrections, nextOverrides)
      }
    },
    [file, overrides, detection, runDetect],
  )

  const retryDetect = useCallback((): void => {
    if (file === null) {
      return
    }
    const corrections =
      detection !== null && detection.csv !== null
        ? effectiveCorrection(detection.csv, overrides)
        : null
    void runDetect(file, corrections, overrides)
  }, [file, detection, overrides, runDetect])

  /** Baut den Anfragekoerper fuer Vorschau/Ausfuehrung (F-IMP-03/04/06). */
  const buildSource = useCallback((): ImportSourceRequest | null => {
    const currentToken = detection === null ? null : detection.token
    if (currentToken === null || accountId === null) {
      return null
    }
    if (kind === 'own_json') {
      // Eigenes Format ohne Zuordnung (F-IMP-04).
      return { token: currentToken, account_id: accountId }
    }
    const body: ImportSourceRequest = {
      token: currentToken,
      account_id: accountId,
      kind: kind === 'json' ? 'json' : 'csv',
      mapping: toMappingRequest(mapping, kind),
    }
    if (detection !== null && detection.csv !== null) {
      const correction = effectiveCorrection(detection.csv, overrides)
      body.format = {
        encoding: correction.encoding,
        delimiter: correction.delimiter,
        decimal_separator: correction.decimal_separator,
        date_format: correction.date_format === '' ? undefined : correction.date_format,
        has_header: correction.has_header,
        skip_rows: correction.skip_rows,
      }
    }
    return body
  }, [detection, kind, accountId, mapping, overrides])

  const loadPreview = useCallback((): void => {
    const body = buildSource()
    if (body === null) {
      return
    }
    setPreviewBusy(true)
    setPreviewError(null)
    setExpired(false)
    void apiFetch<ImportPreviewResponse>('/api/import/preview', { method: 'POST', body })
      .then((data) => setPreview(data))
      .catch((err: unknown) => {
        setPreview(null)
        setExpired(isUploadExpired(err))
        setPreviewError(errorMessage(err, GENERIC_PREVIEW_ERROR))
      })
      .finally(() => setPreviewBusy(false))
  }, [buildSource])

  const executeImport = useCallback((): void => {
    const body = buildSource()
    if (body === null) {
      return
    }
    const payload: ImportExecuteRequest = {
      ...body,
      restore_flags_for_existing: restoreAvailable && restoreExisting,
    }
    setImportBusy(true)
    setImportError(null)
    setExpired(false)
    void apiFetch<ImportRun>('/api/import/execute', { method: 'POST', body: payload })
      .then((data) => {
        setRun(data)
        invalidateAfterImport()
      })
      .catch((err: unknown) => {
        setRun(null)
        setExpired(isUploadExpired(err))
        setImportError(errorMessage(err, GENERIC_IMPORT_ERROR))
      })
      .finally(() => setImportBusy(false))
  }, [buildSource, restoreAvailable, restoreExisting])

  const restart = useCallback((): void => {
    setStep('file')
    setFile(null)
    setDetection(null)
    setKind(null)
    setOverrides({})
    setPreviewLines([])
    setMapping(emptyMapping())
    setBusy(false)
    setError(null)
    setExpired(false)
    setPreview(null)
    setPreviewBusy(false)
    setPreviewError(null)
    setRun(null)
    setImportBusy(false)
    setImportError(null)
    setRestoreAvailable(false)
    setRestoreExisting(false)
  }, [])

  const applyTemplate = useCallback((stored: Record<string, unknown>): void => {
    setMapping(mappingFromTemplate(stored))
  }, [])

  return {
    step,
    fileName: file === null ? null : file.name,
    fileSizeBytes: file === null ? null : file.size,
    kind,
    detection,
    token: detection === null ? null : detection.token,
    overrides,
    previewLines,
    mapping,
    mappingValid: validateMapping(mapping).valid,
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
  }
}
