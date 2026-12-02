/**
 * Reine Helfer des Sync-Anstosses (T-151; F-SYN-01/02/05/07/08/11).
 *
 * Die Funktionen dieses Moduls sind ohne React und ohne DOM testbar: Sie
 * entscheiden, ob ein Bankzugang eine PIN verlangt (F-SYN-08), welche deutsche
 * Beschriftung und welcher Hinweis-Ton zu einem Jobstatus gehoeren (F-SYN-07)
 * und wie der Klartext eines Laufs lautet (F-SYN-05). Der Klartext stammt aus
 * der Serverantwort (`account_results[].message` aus dem Fehler-Mapping); das
 * Frontend formuliert nur den Rahmen und traegt nie ein Geheimnis (N-SEC-02).
 *
 * Aktive Zustaende sind ``laeuft`` und ``wartet_auf_tan`` (F-SYN-04); eine
 * offene TAN-Abfrage wird erst mit dem TAN-Dialog (T-153) bedient, hier aber
 * schon als "laeuft" angezeigt.
 */

import type { BankAccess, SyncAccountResult, SyncJob } from '../../api/types'

/** Hinweis-Ton des Toasts (F-DES-08, `components/ui/Toast`). */
export type SyncTone = 'info' | 'success' | 'error'

/** Status eines laufenden Sync-Jobs (F-SYN-04/07). */
const ACTIVE_SYNC_STATUSES: ReadonlySet<string> = new Set(['laeuft', 'wartet_auf_tan'])

/** Deutsche Kurzbeschriftung eines Jobstatus (F-SYN-07). */
const SYNC_STATUS_LABELS: Readonly<Record<string, string>> = {
  laeuft: 'Synchronisierung laeuft',
  wartet_auf_tan: 'Wartet auf TAN',
  erfolgreich: 'Synchronisierung erfolgreich',
  teilweise: 'Synchronisierung teilweise erfolgreich',
  fehler: 'Synchronisierung fehlgeschlagen',
  abgebrochen: 'Synchronisierung abgebrochen',
  zeitueberschreitung: 'Zeitueberschreitung',
}

/** True, solange der Job laeuft oder auf eine TAN wartet (F-SYN-04/07). */
export function isSyncJobActive(status: string): boolean {
  return ACTIVE_SYNC_STATUSES.has(status)
}

/** Kurzbeschriftung eines Jobstatus; unbekannte Werte bleiben roh (F-SYN-07). */
export function syncStatusLabel(status: string): string {
  return SYNC_STATUS_LABELS[status] ?? status
}

/**
 * True, wenn fuer den Zugang vor dem Sync eine PIN abgefragt werden muss
 * (F-SYN-08).
 *
 * Das ist der Fall, wenn keine PIN gespeichert werden soll (`store_pin=false`)
 * oder ein Chiffretext fehlt (`has_stored_pin=false`). Der Wert selbst kommt nie
 * in die Oberflaeche; die PIN bleibt im Arbeitsspeicher (N-SEC-02).
 */
export function bankAccessNeedsPin(access: BankAccess): boolean {
  return !access.store_pin || !access.has_stored_pin
}

/** True, wenn der Zugang mindestens ein aktives FinTS-Konto hat (F-SYN-01). */
export function bankAccessHasActiveAccounts(access: BankAccess): boolean {
  return access.account_ids.length > 0
}

/** Liefert den Bankzugang, dem ein Konto zugeordnet ist (F-SYN-02). */
export function findBankAccessForAccount(
  accesses: readonly BankAccess[],
  accountId: number,
): BankAccess | null {
  return accesses.find((access) => access.account_ids.includes(accountId)) ?? null
}

/** Klartexte der Kontoergebnisse eines Laufs, ohne leere Eintraege (F-SYN-07). */
function resultMessages(results: readonly SyncAccountResult[]): string[] {
  return results
    .map((result) => (result.message ?? '').trim())
    .filter((message) => message !== '')
}

/**
 * Klartext eines Sync-Laufs (F-SYN-05/07).
 *
 * Bei Erfolg und Teilerfolg wird die Zaehlermeldung des Servers angehaengt
 * (neu/unveraendert/Verdacht). Bei einem Fehler gewinnt der Klartext aus dem
 * Fehler-Mapping (z. B. "Unbekannter Bankfehler (Code 9000).") vor einem festen
 * Ersatztext.
 */
export function syncJobText(job: SyncJob): string {
  const label = syncStatusLabel(job.status)
  const messages = resultMessages(job.account_results)
  switch (job.status) {
    case 'erfolgreich':
    case 'teilweise':
      return messages.length > 0 ? `${label}. ${messages.join(' ')}` : `${label}.`
    case 'fehler': {
      const detail = (job.message ?? messages[0] ?? '').trim()
      return detail === '' ? `${label}.` : `${label}: ${detail}`
    }
    case 'abgebrochen':
    case 'zeitueberschreitung':
      return `${label}.`
    default:
      return `${label}.`
  }
}

/** Hinweis-Ton zum Jobstatus (F-DES-08): Fehler und Abbruch warnen. */
export function syncJobTone(job: SyncJob): SyncTone {
  switch (job.status) {
    case 'erfolgreich':
      return 'success'
    case 'fehler':
    case 'teilweise':
    case 'zeitueberschreitung':
      return 'error'
    default:
      return 'info'
  }
}
