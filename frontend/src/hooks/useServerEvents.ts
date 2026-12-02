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
 * Grenzen (bewusst, siehe Improve-Queue):
 *
 * - Nur die in {@link SSE_EVENT_TYPES} gefuehrten **benannten** Ereignisse
 *   werden abonniert. Ein spaeter vom Server neu eingefuehrter benannter
 *   Ereignistyp erreicht den Hook nicht (EventSource kennt keinen Platzhalter);
 *   Rahmen ohne `event`-Feld kommen dagegen als `message` an und werden ueber
 *   die Nutzlast zugeordnet.
 * - Bei einem **HTTP-Fehlerstatus** (z. B. 401) schliesst der Browser die
 *   `EventSource` endgueltig und verbindet **nicht** von selbst neu (anders als
 *   beim reinen Netzabbruch). Fuer diesen Fall traegt die Rueckfall-Regel
 *   (Tab-Rueckkehr, `online`) die Aktualisierung.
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

/** Minimale Sicht auf eine `EventSource` (fuer Tests injizierbar). */
export interface EventSourceLike {
  addEventListener(type: string, listener: (event: Event) => void): void
  close(): void
}

/** Minimales Ziel fuer `addEventListener`/`removeEventListener` (fuer Tests). */
export interface EventTargetLike {
  addEventListener(type: string, listener: () => void): void
  removeEventListener(type: string, listener: () => void): void
}

/** Sichtbarkeitsziel mit `visibilityState` (`document`, fuer Tests injizierbar). */
export interface VisibilityTargetLike extends EventTargetLike {
  visibilityState: DocumentVisibilityState
}

/** Abhaengigkeiten der Ereignisverbindung; alle bis auf `client` optional. */
export interface ServerEventsOptions {
  client: QueryClient
  /** Adresse des Stroms; Standard {@link EVENTS_URL}. */
  url?: string
  /** Erzeugt die Quelle; Standard `new EventSource(url)`. */
  createSource?: (url: string) => EventSourceLike
  /** Ziel fuer `visibilitychange`; Standard `document`. */
  visibilityTarget?: VisibilityTargetLike | null
  /** Ziel fuer `online`; Standard `window`. */
  onlineTarget?: EventTargetLike | null
  /**
   * Zusaetzlicher Empfaenger jedes entpackten Ereignisses (T-153).
   *
   * Wird **nach** der Invalidierung aufgerufen und aendert die Invalidierung
   * nicht. Der TAN-Dialog nutzt ihn, um `sync.tan_required`/`sync.tan_answered`
   * in **derselben** einen Ereignisverbindung zu empfangen (F-SYN-04, F-UI-07:
   * keine zweite `EventSource`). Fehlt der Empfaenger, bleibt das Verhalten
   * unveraendert.
   */
  onEvent?: (event: SseEvent) => void
}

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
 * Oeffnet den Ereignisstrom und verdrahtet Invalidierung und Rueckfall
 * (F-UI-07, F-CON-04).
 *
 * Die Quelle, das Sichtbarkeitsziel und das Online-Ziel sind injizierbar, damit
 * die Verdrahtung ohne Browser (Vitest, `node`) geprueft werden kann.
 *
 * @returns Eine Abmeldefunktion, die die Quelle schliesst und die Zuhoerer
 *   entfernt (fuer den Aufraeumschritt des Effekts).
 */
export function connectServerEvents(options: ServerEventsOptions): () => void {
  const { client } = options
  const url = options.url ?? EVENTS_URL
  const createSource = options.createSource ?? ((target: string) => new EventSource(target))
  const visibility =
    options.visibilityTarget ?? (typeof document === 'undefined' ? null : document)
  const online = options.onlineTarget ?? (typeof window === 'undefined' ? null : window)

  const source = createSource(url)
  const handleEvent = (event: Event): void => {
    const message = event as MessageEvent<string>
    const parsed = parseSseEvent(event.type, message.data, message.lastEventId)
    if (parsed === null) {
      return
    }
    invalidateForEvent(client, parsed.type, parsed.payload)
    // Zusaetzlicher Empfaenger (T-153): derselbe Rahmen, dieselbe Verbindung.
    options.onEvent?.(parsed)
  }
  // Jeder Ereignistyp wird als benannter Rahmen zugestellt; ein Rahmen ohne
  // `event`-Feld kommt als `message` und traegt den Typ in der Nutzlast.
  for (const type of SSE_EVENT_TYPES) {
    source.addEventListener(type, handleEvent)
  }
  source.addEventListener('message', handleEvent)

  const reload = (): void => {
    void client.invalidateQueries()
  }
  const onVisibility = (): void => {
    if (visibility !== null && visibility.visibilityState === 'visible') {
      reload()
    }
  }
  visibility?.addEventListener('visibilitychange', onVisibility)
  online?.addEventListener('online', reload)

  return () => {
    source.close()
    visibility?.removeEventListener('visibilitychange', onVisibility)
    online?.removeEventListener('online', reload)
  }
}

/**
 * Verbindet die Oberflaeche mit dem Ereignisstrom (F-UI-07, F-CON-04).
 *
 * Muss innerhalb des `QueryClientProvider` verwendet werden. Ohne
 * `EventSource` (unbekannte Umgebung) ist der Hook ein No-op.
 *
 * @param url Adresse des Ereignisstroms; Standard {@link EVENTS_URL}.
 * @param onEvent Optionaler Zusatzempfaenger je Ereignis (T-153); wird nach der
 *   Invalidierung aufgerufen. Muss stabil sein (z. B. `useCallback`), sonst
 *   baut der Effekt die Verbindung neu auf.
 */
export function useServerEvents(
  url: string = EVENTS_URL,
  onEvent?: (event: SseEvent) => void,
): void {
  const client = useQueryClient()

  useEffect(() => {
    if (typeof EventSource === 'undefined') {
      return
    }
    return connectServerEvents({ client, url, onEvent })
  }, [client, url, onEvent])
}
