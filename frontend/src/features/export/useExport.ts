/**
 * Zustand und Aktionen des Export-Dialogs (F-EXP-01..03, F-CON-02).
 *
 * Der Hook kapselt die HTTP-Aufrufe des Dialogs:
 *
 * - die Exportprofilliste (`GET /api/export-profiles`, Standard zuerst),
 * - den Export selbst (`POST /api/export`) als **Blob-Download** mit Dateiname
 *   aus ``Content-Disposition`` (F-EXP-02),
 * - Markdown in die Zwischenablage (`download=false`, `text/plain`, F-EXP-05)
 *   mit Rueckfall auf ein markiertes Textfeld, wenn der Zugriff auf die
 *   Zwischenablage fehlt,
 * - "Als Profil speichern" (`POST /api/export-profiles`) und Profil
 *   aktualisieren (`PATCH`) mit Versionspruefung; ein Versionskonflikt (409)
 *   wird als ``ConflictError`` mit dem aktuellen Stand zurueckgegeben
 *   (F-CON-02).
 *
 * Es werden keine Farben, Radien oder Abstaende beruehrt (F-DES-09). Fehler
 * kommen als deutscher Klartext aus der Antwort (eine zu grosse Menge als 413,
 * F-EXP-01); gibt es keinen Klartext, greift ein fester Satz.
 */

import { useCallback, useEffect, useState } from 'react'

import { ApiError, ConflictError, apiFetch, apiGet } from '../../api/client'
import type {
  ExportFormat,
  ExportProfile,
  ExportProfileCreateRequest,
  ExportProfileListResponse,
  ExportProfileUpdateRequest,
  ExportRequest,
} from '../../api/types'

/**
 * Ergebnis einer Profil-Aktualisierung mit Versionspruefung (F-CON-02).
 *
 * `conflict` traegt den aktuellen Serverstand bei einem Versionskonflikt (409);
 * bei einem anderen Fehler steht der Klartext bereits in `error`.
 */
export type ProfileUpdateResult =
  | { ok: true; profile: ExportProfile }
  | { ok: false; conflict: ExportProfile | null }

/** Dateiendung je Format fuer den Rueckfall-Dateinamen (F-EXP-02). */
const FORMAT_EXTENSION: Record<ExportFormat, string> = { json: 'json', md: 'md', csv: 'csv' }

/**
 * Liest den Dateinamen aus ``Content-Disposition`` (reine Funktion, F-EXP-02).
 *
 * Unterstuetzt ``filename*=UTF-8''...`` (prozentkodiert), ``filename="..."`` und
 * das blanke ``filename=...``. Ohne Treffer ``null``.
 */
export function filenameFromDisposition(header: string | null): string | null {
  if (header === null) {
    return null
  }
  const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(header)
  if (utf8 !== null) {
    try {
      return decodeURIComponent(utf8[1].trim())
    } catch {
      return utf8[1].trim()
    }
  }
  const quoted = /filename="([^"]+)"/i.exec(header)
  if (quoted !== null) {
    return quoted[1]
  }
  const bare = /filename=([^;]+)/i.exec(header)
  return bare === null ? null : bare[1].trim()
}

/** Liefert den Klartext einer Fehlerantwort des Exports (413 eingeschlossen). */
async function readExportError(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    if (
      typeof body === 'object' &&
      body !== null &&
      typeof (body as { message?: unknown }).message === 'string' &&
      (body as { message: string }).message !== ''
    ) {
      return (body as { message: string }).message
    }
  } catch {
    // Kein JSON-Koerper; der Status entscheidet.
  }
  if (response.status === 413) {
    return 'Der Export ist zu gross. Bitte den Zeitraum oder die Filter einschraenken.'
  }
  return `Der Export ist fehlgeschlagen (Status ${response.status}).`
}

/** Uebersetzt eine Ausnahme in deutschen Klartext (F-SYN-05-Muster). */
function describeError(cause: unknown): string {
  if (cause instanceof ApiError) {
    return cause.message
  }
  return 'Der Server ist nicht erreichbar. Bitte die Verbindung pruefen.'
}

/** Kopiert Text in die Zwischenablage; ``false``, wenn nicht moeglich (F-EXP-05). */
async function copyToClipboard(text: string): Promise<boolean> {
  if (typeof navigator !== 'undefined' && typeof navigator.clipboard?.writeText === 'function') {
    try {
      await navigator.clipboard.writeText(text)
      return true
    } catch {
      return false
    }
  }
  return false
}

/** Loest einen Blob-Download ueber ein temporaeres ``<a download>``-Element (F-EXP-02). */
function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

/** Zustand und Aktionen des Export-Dialogs. */
export interface UseExport {
  /** Geladene Exportprofile, Standard zuerst (F-EXP-03). */
  profiles: ExportProfile[]
  /** Ladefehler der Profilliste als Klartext; sonst ``null``. */
  profilesError: string | null
  /** True, solange eine Aktion laeuft. */
  busy: boolean
  /** Erfolgshinweis (Klartext); sonst ``null``. */
  message: string | null
  /** Fehlerklartext des letzten Aufrufs (413 eingeschlossen); sonst ``null``. */
  error: string | null
  /** Setzt Hinweis und Fehler zurueck. */
  reset: () => void
  /** Laedt die Exportprofile neu. */
  reloadProfiles: () => Promise<void>
  /** Exportiert als Blob-Download; ``true`` bei Erfolg (F-EXP-02). */
  download: (request: ExportRequest) => Promise<boolean>
  /**
   * Kopiert Markdown in die Zwischenablage (F-EXP-05).
   *
   * Gibt bei fehlendem Zwischenablage-Zugriff den Markdown-Text fuer das
   * markierte Rueckfall-Textfeld zurueck, sonst ``null``.
   */
  copyMarkdown: (request: ExportRequest) => Promise<string | null>
  /** Legt ein Profil an; ``null`` bei Fehler (F-EXP-03). */
  saveProfile: (body: ExportProfileCreateRequest) => Promise<ExportProfile | null>
  /** Aktualisiert ein Profil mit Versionspruefung (F-EXP-03, F-CON-02). */
  updateProfile: (profileId: number, body: ExportProfileUpdateRequest) => Promise<ProfileUpdateResult>
}

export function useExport(): UseExport {
  const [profiles, setProfiles] = useState<ExportProfile[]>([])
  const [profilesError, setProfilesError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const reloadProfiles = useCallback(async () => {
    try {
      const data = await apiGet<ExportProfileListResponse>('/api/export-profiles', { query: { limit: 100 } })
      setProfiles(data.items)
      setProfilesError(null)
    } catch (cause) {
      setProfilesError(describeError(cause))
    }
  }, [])

  useEffect(() => {
    let active = true
    apiGet<ExportProfileListResponse>('/api/export-profiles', { query: { limit: 100 } })
      .then((data) => {
        if (active) {
          setProfiles(data.items)
          setProfilesError(null)
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setProfilesError(describeError(cause))
        }
      })
    return () => {
      active = false
    }
  }, [])

  const reset = useCallback(() => {
    setMessage(null)
    setError(null)
  }, [])

  const download = useCallback(async (request: ExportRequest): Promise<boolean> => {
    setBusy(true)
    setMessage(null)
    setError(null)
    try {
      const response = await fetch('/api/export?download=true', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      })
      if (!response.ok) {
        setError(await readExportError(response))
        return false
      }
      const blob = await response.blob()
      const filename =
        filenameFromDisposition(response.headers.get('Content-Disposition')) ??
        `export.${FORMAT_EXTENSION[request.format ?? 'json']}`
      downloadBlob(blob, filename)
      setMessage('Export erstellt.')
      return true
    } catch (cause) {
      setError(describeError(cause))
      return false
    } finally {
      setBusy(false)
    }
  }, [])

  const copyMarkdown = useCallback(async (request: ExportRequest): Promise<string | null> => {
    setBusy(true)
    setMessage(null)
    setError(null)
    try {
      const response = await fetch('/api/export?download=false', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', Accept: 'text/plain' },
        body: JSON.stringify({ ...request, format: 'md' }),
      })
      if (!response.ok) {
        setError(await readExportError(response))
        return null
      }
      const text = await response.text()
      if (await copyToClipboard(text)) {
        setMessage('Markdown in die Zwischenablage kopiert.')
        return null
      }
      setMessage('Kopieren nicht moeglich: der Text ist markiert, bitte mit Tastenkombination kopieren.')
      return text
    } catch (cause) {
      setError(describeError(cause))
      return null
    } finally {
      setBusy(false)
    }
  }, [])

  const saveProfile = useCallback(
    async (body: ExportProfileCreateRequest): Promise<ExportProfile | null> => {
      setBusy(true)
      setMessage(null)
      setError(null)
      try {
        const profile = await apiFetch<ExportProfile>('/api/export-profiles', { method: 'POST', body })
        await reloadProfiles()
        setMessage(`Profil "${profile.name}" gespeichert.`)
        return profile
      } catch (cause) {
        setError(describeError(cause))
        return null
      } finally {
        setBusy(false)
      }
    },
    [reloadProfiles],
  )

  const updateProfile = useCallback(
    async (profileId: number, body: ExportProfileUpdateRequest): Promise<ProfileUpdateResult> => {
      setBusy(true)
      setMessage(null)
      setError(null)
      try {
        const profile = await apiFetch<ExportProfile>(`/api/export-profiles/${profileId}`, {
          method: 'PATCH',
          body,
        })
        await reloadProfiles()
        setMessage(`Profil "${profile.name}" aktualisiert.`)
        return { ok: true, profile }
      } catch (cause) {
        if (cause instanceof ConflictError) {
          return { ok: false, conflict: cause.current as ExportProfile }
        }
        setError(describeError(cause))
        return { ok: false, conflict: null }
      } finally {
        setBusy(false)
      }
    },
    [reloadProfiles],
  )

  return {
    profiles,
    profilesError,
    busy,
    message,
    error,
    reset,
    reloadProfiles,
    download,
    copyMarkdown,
    saveProfile,
    updateProfile,
  }
}
