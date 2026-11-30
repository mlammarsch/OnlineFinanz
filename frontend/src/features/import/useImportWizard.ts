/**
 * Zustand und Netzzugriff des Import-Assistenten (T-155; F-IMP-01/02/04).
 *
 * Der Assistent traegt keinen Serverzustand: Die gewaehlte Datei liegt nur im
 * Arbeitsspeicher des Browsers, die Bytes gehen bei jeder Erkennung erneut als
 * Anfragekoerper an ``POST /api/import/detect`` (T-100-Entscheidung). Manuelle
 * Korrekturwerte (F-IMP-02) werden als Abfrageparameter mitgeschickt und loesen
 * ein erneutes ``detect`` aus; die Antwort traegt einen neuen Upload-Token.
 *
 * Die Gr-Entscheidung: Ein Upload-Token kann nach seiner Frist ablaufen
 * (Standard 300 s, T-100). Meldet der Server "Der Upload ist abgelaufen ..."
 * (Klartext, ``details.field = token``), setzt der Assistent den Zustand
 * ``expired`` und bietet den erneuten Upload an, statt die rohe Meldung zu
 * zeigen (F-IMP-01).
 *
 * Der Zustand ist eine reine React-Zustandsmaschine; die reine Logik liegt in
 * {@link ./wizardModel.ts}. Die Verdrahtung im App-Baum belegt der Browser-E2E
 * ``tests/e2e/m6/test_import_detect.py``.
 */

import { useCallback, useState } from 'react'

import { ApiError } from '../../api/client'
import type { ImportDetection } from '../../api/types'
import {
  emptyMapping,
  mappingFromTemplate,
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
  overrides: Partial<ImportCorrections>
  previewLines: string[][]
  /** Zuordnung Quellfeld -> Buchungsfeld (F-IMP-03). */
  mapping: MappingState
  /** True, wenn die Zuordnung alle Pflichtfelder traegt (F-IMP-03). */
  mappingValid: boolean
  busy: boolean
  error: string | null
  expired: boolean
  setStep: (step: ImportStep) => void
  /** Uebernimmt eine geaenderte Zuordnung (F-IMP-03). */
  setMapping: (mapping: MappingState) => void
  /** Uebernimmt das Mapping einer angewendeten Vorlage (F-IMP-05). */
  applyTemplate: (mapping: Record<string, unknown>) => void
  chooseFile: (file: File) => void
  applyOverrides: (patch: Partial<ImportCorrections>) => void
  retryDetect: () => void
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
function errorMessage(error: unknown): string {
  if (error instanceof ApiError && error.message !== '') {
    return error.message
  }
  return GENERIC_ERROR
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
 * Zustandsmaschine des Import-Assistenten (F-IMP-01/02/04).
 *
 * ``chooseFile`` legt die Datei ab, springt auf den Schritt "Erkennung" und
 * erkennt ohne Korrektur. ``applyOverrides`` und ``retryDetect`` loesen mit den
 * aktuellen Korrekturwerten ein erneutes ``detect`` aus. ``restart`` setzt den
 * Assistenten auf den Anfang zurueck (auch fuer den abgelaufenen Token).
 */
export function useImportWizard(): ImportWizardController {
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

  const runDetect = useCallback(
    async (
      target: File,
      corrections: ImportCorrections | null,
      patch: Partial<ImportCorrections>,
    ): Promise<void> => {
      setBusy(true)
      setError(null)
      setExpired(false)
      try {
        const result = await detectImportRequest(target, corrections)
        const merged = result.csv === null ? null : effectiveCorrection(result.csv, patch)
        setDetection(result)
        setKind(result.kind)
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
        setExpired(isUploadExpired(err))
        setError(errorMessage(err))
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
    overrides,
    previewLines,
    mapping,
    mappingValid: validateMapping(mapping).valid,
    busy,
    error,
    expired,
    setStep,
    setMapping,
    applyTemplate,
    chooseFile,
    applyOverrides,
    retryDetect,
    restart,
  }
}
