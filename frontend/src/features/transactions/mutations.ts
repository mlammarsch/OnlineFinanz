/**
 * Schreibende Aenderungen an einer Buchung (F-ABS-01/02, F-CON-01/02, F-ABS-05).
 *
 * Die drei Haken buendeln die Kennzeichen- und Notiz-Routen der Einzelbuchung
 * (T-130) und werden von der Buchungsliste (T-132) mitgenutzt. Die Kennzeichen
 * folgen der **Setz-Semantik** (F-CON-01): die Oberflaeche sendet den Zielwert,
 * der Server schaltet nie um; ein bereits gesetzter Wert bleibt unveraendert.
 * Die Notiz wird **ersetzt** und traegt die bekannte Version mit (F-CON-02).
 *
 * Nach einem Erfolg schreibt der jeweilige Haken den zurueckgegebenen Stand in
 * den Detail-Cache und laedt die Buchungslisten neu (F-UI-07-faehig). Bei einem
 * Versionskonflikt (HTTP 409) legt er den **aktuellen** Stand aus der Antwort in
 * den Cache ("Datensatz neu laden", F-CON-02) und ruft optional `onConflict`
 * (z. B. fuer den Hinweis-Toast). Der Hinweis toastet nur; der volle
 * Konfliktdialog mit beiden Staenden folgt in M6 und ist hier bewusst nicht
 * vorweggenommen. Die Eingabe des Nutzers bleibt dabei in der Fachkomponente
 * erhalten (der Editor haelt sie in seinem eigenen Zustand).
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'

import { ConflictError, apiFetch } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { FlagRequest, NoteReplaceRequest, TransactionDetail } from '../../api/types'

/** Klartext des Hinweises bei einem Versionskonflikt (F-CON-02). */
export const CONFLICT_TOAST_TEXT = 'Wurde zwischenzeitlich auf einem anderen Geraet geaendert.'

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

/** Optionen der Haken; `onConflict` meldet einen 409 an die aufrufende Stelle. */
export interface MutationHookOptions {
  onConflict?: () => void
}

/** Prueft, ob ein unbekannter Wert ein Buchungsdetail ist (F-CON-02). */
function isDetail(value: unknown): value is TransactionDetail {
  return typeof value === 'object' && value !== null && 'id' in value && 'version' in value
}

/** Schreibt den neuen Stand in den Detail-Cache und laedt die Listen neu. */
function writeDetail(client: QueryClient, detail: TransactionDetail): void {
  client.setQueryData(queryKeys.transactions.detail(detail.id), detail)
  void client.invalidateQueries({ queryKey: queryKeys.transactions.root })
}

/** Reagiert auf einen 409: aktueller Stand in den Cache, Listen neu laden (F-CON-02). */
function applyConflict(client: QueryClient, error: unknown, onConflict?: () => void): void {
  if (!(error instanceof ConflictError)) {
    return
  }
  if (isDetail(error.current)) {
    client.setQueryData(queryKeys.transactions.detail(error.current.id), error.current)
  }
  void client.invalidateQueries({ queryKey: queryKeys.transactions.root })
  onConflict?.()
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
