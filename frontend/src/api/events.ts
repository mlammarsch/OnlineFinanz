/**
 * Zuordnung von SSE-Ereignissen zu betroffenen TanStack-Query-Abfragen
 * (F-UI-07, F-CON-04).
 *
 * Der Server meldet Aenderungen aus allen Sitzungen per Server-Sent Events unter
 * `GET /api/events` (T-101). Jedes Ereignis traegt nur Typ und IDs (kein
 * Geheimnis, N-SEC-02). Diese Datei uebersetzt den Ereignistyp in die Abfragen,
 * die danach neu geladen werden muessen - als **reine Funktion** ohne DOM,
 * `EventSource` oder Query-Client, damit sie in Vitest ohne Browser geprueft
 * werden kann. Die Verdrahtung (EventSource, Invalidierung, Tab-Rueckkehr) liegt
 * in `frontend/src/hooks/useServerEvents.ts`.
 *
 * Die Zuordnung invalidiert bewusst ganze **Ressourcenwurzeln** (Konten, Gruppen,
 * Buchungen, Auftraege) statt einzelner ID-Schluessel: Listen, Summen und
 * Tagesverlaeufe aggregieren ueber Konten und Gruppen hinweg, deshalb ist eine
 * auf eine ID verengte Invalidierung nicht sicher vollstaendig. Die ID aus der
 * Nutzlast nimmt zusaetzlich die Detailabfrage der geaenderten Entitaet mit.
 */

import type { QueryKey } from '@tanstack/react-query'

import { queryKeys } from './keys'
import type { SseEventPayload, SseEventType } from './types'

/**
 * Kennzeichen "alles neu laden" fuer `resync` (F-CON-04): Die UI holt sich
 * dann alle Abfragen neu, weil der nachlieferbare Stand nicht mehr reicht.
 */
export const RELOAD_ALL = 'all' as const

/** Zu invalidierende Query-Schluessel oder "alles" (siehe {@link RELOAD_ALL}). */
export type EventQueryKeys = readonly QueryKey[] | typeof RELOAD_ALL

/**
 * Ereignistypen des Servers (`backend/finue/services/events.py`, T-101).
 *
 * Die Liste ist die einzige Stelle, an der die Namen gepflegt werden; Tests
 * pruefen, dass jeder Typ eine Zuordnung besitzt (F-UI-07).
 */
export const SSE_EVENT_TYPES: readonly SseEventType[] = [
  'transaction.changed',
  'account.changed',
  'group.changed',
  'account.deleted',
  'duplicate.changed',
  'import.finished',
  'bank_error.changed',
  'status.changed',
  'sync.status',
  'sync.tan_required',
  'sync.tan_answered',
  'resync',
]

/** Prueft, ob ein Wert eine nutzbare numerische ID ist. */
function isId(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

/**
 * Bildet ein Ereignis auf die neu zu ladenden Abfragen ab (F-UI-07, F-CON-04).
 *
 * @param type Ereignistyp aus dem SSE-Rahmen (`event:` bzw. Nutzlast `type`).
 * @param payload ID-Nutzlast des Ereignisses; die IDs grenzen die betroffene
 *   Detailabfrage ein. Ohne ID werden nur die Ressourcenwurzeln invalidiert.
 * @returns Die betroffenen Query-Schluessel oder {@link RELOAD_ALL} fuer
 *   `resync` bzw. unbekannte Ereignisse (fail-safe: lieber alles neu laden als
 *   eine Aenderung verpassen).
 */
export function eventToQueryKeys(
  type: SseEventType | string,
  payload: SseEventPayload = {},
): EventQueryKeys {
  switch (type) {
    case 'transaction.changed': {
      // Eine Buchung aendert Liste, Tagessummen, Kontosaldo, Gruppensummen und
      // die Abstimmungskennzahlen (F-ABS-03).
      const keys: QueryKey[] = [
        queryKeys.transactions.root,
        queryKeys.accounts.root,
        queryKeys.groups.root,
        queryKeys.reconciliation.root,
      ]
      if (isId(payload.transaction)) {
        keys.push(queryKeys.transactions.detail(payload.transaction))
      }
      if (isId(payload.account)) {
        keys.push(queryKeys.accounts.detail(payload.account))
      }
      return keys
    }

    case 'account.changed': {
      // Saldo/Kontoart aendern Liste, Gruppensummen und Auftraege; ein neues
      // Konto kippt ausserdem den Leerzustand (F-UI-05, `has_accounts`).
      const keys: QueryKey[] = [
        queryKeys.accounts.root,
        queryKeys.groups.root,
        queryKeys.standingOrders.root,
        queryKeys.appInfo(),
        queryKeys.reconciliation.root,
      ]
      if (isId(payload.account)) {
        keys.push(queryKeys.accounts.detail(payload.account))
      }
      return keys
    }

    case 'group.changed': {
      const keys: QueryKey[] = [
        queryKeys.groups.root,
        queryKeys.accounts.root,
        queryKeys.appInfo(),
        queryKeys.reconciliation.root,
      ]
      if (isId(payload.group)) {
        keys.push(queryKeys.groups.detail(payload.group))
      }
      return keys
    }

    case 'account.deleted':
      // Ein geloeschtes Konto verschwindet aus allen Bereichen; der
      // Leerzustand kann eintreten (F-UI-05).
      return [
        queryKeys.accounts.root,
        queryKeys.groups.root,
        queryKeys.transactions.root,
        queryKeys.standingOrders.root,
        queryKeys.appInfo(),
        queryKeys.reconciliation.root,
      ]

    case 'duplicate.changed':
      // Zusammenfuehren/Rueckgaengigmachen blendet Buchungen aus oder ein.
      return [
        queryKeys.transactions.root,
        queryKeys.accounts.root,
        queryKeys.groups.root,
        queryKeys.reconciliation.root,
      ]

    case 'import.finished':
      return [
        queryKeys.transactions.root,
        queryKeys.accounts.root,
        queryKeys.groups.root,
        queryKeys.standingOrders.root,
        queryKeys.reconciliation.root,
      ]

    case 'bank_error.changed': {
      // Das Fehler-Mapping (Einstellungen -> Bankfehler) hat sich geaendert
      // (F-SYN-09). Die Liste laedt neu; die ID nimmt die Detailabfrage mit.
      const keys: QueryKey[] = [queryKeys.bankErrors.root]
      if (isId(payload.bank_error)) {
        keys.push(queryKeys.bankErrors.detail(payload.bank_error))
      }
      return keys
    }

    case 'status.changed':
      // Ein quittierter oder neuer Sync-Fehler aendert Statusseite und
      // Kopfzeilenhinweis in allen Sitzungen (F-UI-08, F-CON-06).
      return [queryKeys.status.root]

    case 'sync.status':
    case 'sync.tan_required':
    case 'sync.tan_answered':
      // In M5 nur als Invalidierung: der TAN-Dialog folgt in M6. Der Sync
      // aktualisiert Salden, Buchungen und Auftraege (F-CON-05).
      return [
        queryKeys.accounts.root,
        queryKeys.transactions.root,
        queryKeys.standingOrders.root,
        queryKeys.reconciliation.root,
      ]

    case 'resync':
      // Der nachlieferbare Stand reicht nicht mehr: alles neu laden (F-CON-04).
      return RELOAD_ALL

    default:
      return RELOAD_ALL
  }
}
