/**
 * Anbindung des Ereignisstroms an den Query-Client (F-UI-07, F-CON-04).
 *
 * Der Hook oeffnet genau eine `EventSource` auf `GET /api/events` (T-101) und
 * invalidiert fuer jedes eintreffende Ereignis die in
 * {@link eventToQueryKeys} bestimmten TanStack-Query-Abfragen. Damit erscheinen
 * Aenderungen aus anderen Sitzungen und von MCP ohne manuelles Neuladen
 * (F-UI-07).
 *
 * Wiederverbindung: Die Wiederverbindung uebernimmt der Browser-Standard der
 * `EventSource`. Der Browser sendet dabei automatisch den `Last-Event-ID`-Kopf
 * mit dem zuletzt empfangenen Rahmen und wiederholt den Aufbau nach einem
 * Verbindungsabbruch selbst. Der Hook schliesst die Quelle bei einem Fehler
 * deshalb **nicht** (sonst ginge der `Last-Event-ID`-Stand verloren) und
 * protokolliert nichts auf der Konsole. Reicht der nachlieferbare Stand nicht
 * mehr, schickt der Server ein `resync`; der Hook laedt dann alles neu.
 *
 * Rueckfall (F-CON-04 "Ohne Verbindung laedt die UI beim Zurueckkehren in den
 * Tab bzw. die App neu"): Beim Zurueckkehren in den Tab (`visibilitychange`,
 * sichtbar) und beim Wiederkehren des Netzes (`online`) werden alle Abfragen
 * invalidiert - die aktiven laden sofort neu.
 */

import { useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'

import { RELOAD_ALL, SSE_EVENT_TYPES, eventToQueryKeys } from '../api/events'
import type { SseEvent, SseEventPayload, SseEventType } from '../api/types'

/** Adresse des Ereignisstroms der eigenen API (F-UI-07). */
export const EVENTS_URL = '/api/events'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/**
 * Liest Typ und IDs aus einem SSE-Rahmen (F-CON-04).
 *
 * Der Rahmen traegt die Nutzlast `{"type": ..., "ids": {...}, "occurred_at":
 * ...}`; fehlt `type` in der Nutzlast, gilt der Ereignisname des Rahmens.
 * Fremdformate oder ein leerer Rahmen ergeben `null` (kein Fehler).
 *
 * @param name Ereignisname des Rahmens (`event:`-Feld, sonst `message`).
 * @param data Nutzlast als JSON-Text.
 * @param lastEventId Zuletzt gesehene Ereignis-ID (fuer die Diagnose).
 */
export function parseSseEvent(name: string, data: string, lastEventId = ''): SseEvent | null {
  let raw: unknown
  try {
    raw = JSON.parse(data)
  } catch {
    return null
  }
  if (!isRecord(raw)) {
    return null
  }
  const type = typeof raw.type === 'string' && raw.type !== '' ? raw.type : name
  if (type === '' || type === 'message') {
    return null
  }
  const payload = isRecord(raw.ids) ? (raw.ids as SseEventPayload) : {}
  return { id: lastEventId, type: type as SseEventType, payload }
}

/**
 * Invalidiert die zu einem Ereignis gehoerenden Abfragen (F-UI-07).
 *
 * `resync` und unbekannte Ereignisse laden alles neu
 * ({@link RELOAD_ALL}); sonst wird jede betroffene Wurzel invalidiert.
 */
export function invalidateForEvent(
  client: QueryClient,
  type: string,
  payload: SseEventPayload,
): void {
  const keys = eventToQueryKeys(type, payload)
  if (keys === RELOAD_ALL) {
    void client.invalidateQueries()
    return
  }
  for (const key of keys) {
    void client.invalidateQueries({ queryKey: key })
  }
}

/**
 * Verbindet die Oberflaeche mit dem Ereignisstrom (F-UI-07, F-CON-04).
 *
 * Muss innerhalb des `QueryClientProvider` verwendet werden. Ohne
 * `EventSource` (unbekannte Umgebung) ist der Hook ein No-op.
 *
 * @param url Adresse des Ereignisstroms; Standard {@link EVENTS_URL}.
 */
export function useServerEvents(url: string = EVENTS_URL): void {
  const client = useQueryClient()

  useEffect(() => {
    if (typeof EventSource === 'undefined') {
      return
    }
    const source = new EventSource(url)
    const onEvent = (event: Event): void => {
      const message = event as MessageEvent<string>
      const parsed = parseSseEvent(event.type, message.data, message.lastEventId)
      if (parsed === null) {
        return
      }
      invalidateForEvent(client, parsed.type, parsed.payload)
    }
    // Jeder Ereignistyp wird als benannter Rahmen zugestellt; ein Rahmen ohne
    // `event`-Feld kommt als `message` und traegt den Typ in der Nutzlast.
    for (const type of SSE_EVENT_TYPES) {
      source.addEventListener(type, onEvent)
    }
    source.addEventListener('message', onEvent)
    return () => source.close()
  }, [client, url])

  useEffect(() => {
    const reload = (): void => {
      void client.invalidateQueries()
    }
    const onVisibility = (): void => {
      if (document.visibilityState === 'visible') {
        reload()
      }
    }
    document.addEventListener('visibilitychange', onVisibility)
    window.addEventListener('online', reload)
    return () => {
      document.removeEventListener('visibilitychange', onVisibility)
      window.removeEventListener('online', reload)
    }
  }, [client])
}
