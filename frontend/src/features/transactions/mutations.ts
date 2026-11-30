/**
 * Schreibende Aenderungen an einer Buchung (F-ABS-01/02, F-CON-01/02, F-ABS-05).
 *
 * Die Haken buendeln die Kennzeichen-, Notiz- und Referenz-Routen der
 * Einzelbuchung und werden von der Buchungsliste (T-132) mitgenutzt. Die
 * Kennzeichen folgen der **Setz-Semantik** (F-CON-01): die Oberflaeche sendet
 * den Zielwert, der Server schaltet nie um. Die Notiz (ersetzen) und die externe
 * Referenz tragen die bekannte Version mit (F-CON-02); das Anhaengen an die Notiz
 * ist dagegen atomar und ohne Version (F-CON-01).
 *
 * Nach einem Erfolg schreibt der jeweilige Haken den zurueckgegebenen Stand in
 * den Detail-Cache und laedt die Buchungslisten neu (F-UI-07-faehig). Bei einem
 * Versionskonflikt (HTTP 409) legt er den **aktuellen** Stand aus der Antwort in
 * den Cache und ruft `onConflict(error)`; die Fachkomponente liest daraus mit
 * {@link conflictDetail} den aktuellen Stand und oeffnet den Konfliktdialog
 * (F-CON-02). Der Entwurf des Nutzers bleibt in der Fachkomponente erhalten (der
 * Editor haelt ihn in seinem eigenen Zustand).
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'

import { ConflictError, apiFetch } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { FlagRequest, NoteAppendRequest, NoteReplaceRequest, TransactionDetail } from '../../api/types'

/** Klartext des Konflikts (F-CON-02); identisch zum Hinweis-Toast und -Dialog. */
export const CONFLICT_TOAST_TEXT = 'Wurde zwischenzeitlich auf einem anderen Geraet geaendert.'

/**
 * Koerper zum Setzen der externen Referenz; `version` ist Pflicht (F-CON-02,
 * F-ABS-05). Der Typ gehoert zum T-145-Vertrag in `api/types.ts`; er liegt hier
 * lokal, weil die Referenz-Pflege (T-157) `api/types.ts` nicht aendern darf.
 */
export interface ExternalRefRequest {
  value: string | null
  version: number
}

/** Variablen des Kennzeichen-Setzens. */
export interface SetFlagVars {
  id: number
  value: boolean
}

/** Variablen des Notiz-Ersetzens. */
export interface SetNoteVars {
  id: number
  text: string
  version: number
}

/** Variablen des atomaren Notiz-Anhaengens (ohne Version, F-CON-01). */
export interface AppendNoteVars {
  id: number
  text: string
}

/** Variablen des Referenz-Setzens; `value=null` loescht die Referenz (F-ABS-05). */
export interface SetExternalRefVars {
  id: number
  value: string | null
  version: number
}

/** Optionen der Haken; `onConflict(error)` meldet einen 409 an die aufrufende Stelle. */
export interface MutationHookOptions {
  onConflict?: (error: unknown) => void
}

/** Prueft, ob ein unbekannter Wert ein Buchungsdetail ist (F-CON-02). */
function isDetail(value: unknown): value is TransactionDetail {
  return typeof value === 'object' && value !== null && 'id' in value && 'version' in value
}

/**
 * Liefert den aktuellen Stand aus einem Versionskonflikt oder `null` (F-CON-02).
 *
 * Der Konfliktdialog braucht neben dem eigenen Stand den des Servers; der Wert
 * steckt im `current`-Feld der 409-Antwort ({@link ConflictError}).
 */
export function conflictDetail(error: unknown): TransactionDetail | null {
  return error instanceof ConflictError && isDetail(error.current) ? error.current : null
}

/** Schreibt den neuen Stand in den Detail-Cache und laedt die Listen neu. */
function writeDetail(client: QueryClient, detail: TransactionDetail): void {
  client.setQueryData(queryKeys.transactions.detail(detail.id), detail)
  void client.invalidateQueries({ queryKey: queryKeys.transactions.root })
}

/** Reagiert auf einen 409: aktueller Stand in den Cache, Listen neu laden (F-CON-02). */
function applyConflict(client: QueryClient, error: unknown, onConflict?: (error: unknown) => void): void {
  if (!(error instanceof ConflictError)) {
    return
  }
  if (isDetail(error.current)) {
    client.setQueryData(queryKeys.transactions.detail(error.current.id), error.current)
  }
  void client.invalidateQueries({ queryKey: queryKeys.transactions.root })
  onConflict?.(error)
}

async function putFlag(flag: 'checked' | 'reconciled', vars: SetFlagVars): Promise<TransactionDetail> {
  const body: FlagRequest = { value: vars.value }
  return apiFetch<TransactionDetail>(`/api/transactions/${vars.id}/${flag}`, { method: 'PUT', body })
}

/** Setzt das "geprueft"-Kennzeichen (Setz-Semantik, F-ABS-01/02, F-CON-01). */
export function useSetChecked(options: MutationHookOptions = {}) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (vars: SetFlagVars) => putFlag('checked', vars),
    onSuccess: (detail) => writeDetail(client, detail),
    onError: (error) => applyConflict(client, error, options.onConflict),
  })
}

/** Setzt das "abgestimmt"-Kennzeichen (Setz-Semantik, F-ABS-01/02, F-CON-01). */
export function useSetReconciled(options: MutationHookOptions = {}) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (vars: SetFlagVars) => putFlag('reconciled', vars),
    onSuccess: (detail) => writeDetail(client, detail),
    onError: (error) => applyConflict(client, error, options.onConflict),
  })
}

/** Ersetzt die Notiz mit Versionspruefung (F-CON-02, F-ABS-05). */
export function useSetNote(options: MutationHookOptions = {}) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (vars: SetNoteVars) => {
      const body: NoteReplaceRequest = { text: vars.text, version: vars.version }
      return apiFetch<TransactionDetail>(`/api/transactions/${vars.id}/note`, { method: 'PUT', body })
    },
    onSuccess: (detail) => writeDetail(client, detail),
    onError: (error) => applyConflict(client, error, options.onConflict),
  })
}

/** Haengt einen Text atomar an die Notiz an (F-CON-01, F-ABS-05). */
export function useAppendNote(options: MutationHookOptions = {}) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (vars: AppendNoteVars) => {
      const body: NoteAppendRequest = { text: vars.text }
      return apiFetch<TransactionDetail>(`/api/transactions/${vars.id}/note/append`, { method: 'POST', body })
    },
    onSuccess: (detail) => writeDetail(client, detail),
    onError: (error) => applyConflict(client, error, options.onConflict),
  })
}

/** Setzt die externe Referenz mit Versionspruefung (F-ABS-05, F-CON-02). */
export function useSetExternalRef(options: MutationHookOptions = {}) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (vars: SetExternalRefVars) => {
      const body: ExternalRefRequest = { value: vars.value, version: vars.version }
      return apiFetch<TransactionDetail>(`/api/transactions/${vars.id}/external-ref`, { method: 'PUT', body })
    },
    onSuccess: (detail) => writeDetail(client, detail),
    onError: (error) => applyConflict(client, error, options.onConflict),
  })
}
