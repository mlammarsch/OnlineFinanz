/**
 * Fokussierter Hook-Test der Ereignisverbindung (T-126, F-UI-07, F-CON-04).
 *
 * Geprueft wird die Verdrahtung von {@link connectServerEvents} ohne DOM: die
 * `EventSource` und die Ziele fuer `visibilitychange`/`online` werden injiziert.
 * Damit sind die benannten Ereignisse, die Rueckfall-Regel (Tab-Rueckkehr,
 * `online`) und das Abmelden ohne Browser pruefbar. Der echte `EventSource` und
 * die Verdrahtung im App-Baum werden im Browser-E2E-Test
 * (`tests/e2e/test_sse_ui.py`) geprueft.
 */

import { QueryClient } from '@tanstack/react-query'
import { describe, expect, it, vi } from 'vitest'

import { SSE_EVENT_TYPES } from '../api/events'
import { queryKeys } from '../api/keys'
import type { EventSourceLike, EventTargetLike, VisibilityTargetLike } from './useServerEvents'
import { connectServerEvents } from './useServerEvents'

/** Ereignisattrappe fuer die Zuhoerer (kein DOM/MessageEvent noetig). */
function frameEvent(name: string, data: string, lastEventId = ''): Event {
  return { type: name, data, lastEventId } as unknown as Event
}

class FakeSource implements EventSourceLike {
  closed = false
  readonly listeners = new Map<string, Array<(event: Event) => void>>()

  addEventListener(type: string, listener: (event: Event) => void): void {
    const list = this.listeners.get(type) ?? []
    list.push(listener)
    this.listeners.set(type, list)
  }

  close(): void {
    this.closed = true
  }

  emit(type: string, event: Event): void {
    for (const listener of this.listeners.get(type) ?? []) {
      listener(event)
    }
  }
}

class FakeTarget implements EventTargetLike {
  readonly listeners = new Map<string, Array<() => void>>()

  addEventListener(type: string, listener: () => void): void {
    const list = this.listeners.get(type) ?? []
    list.push(listener)
    this.listeners.set(type, list)
  }

  removeEventListener(type: string, listener: () => void): void {
    const list = this.listeners.get(type) ?? []
    this.listeners.set(
      type,
      list.filter((current) => current !== listener),
    )
  }

  emit(type: string): void {
    for (const listener of [...(this.listeners.get(type) ?? [])]) {
      listener()
    }
  }
}

class FakeVisibilityTarget extends FakeTarget implements VisibilityTargetLike {
  visibilityState: DocumentVisibilityState = 'visible'
}

interface Setup {
  client: QueryClient
  spy: ReturnType<typeof vi.spyOn>
  source: FakeSource
  visibility: FakeVisibilityTarget
  online: FakeTarget
  disconnect: () => void
}

function setup(): Setup {
  const client = new QueryClient()
  const spy = vi.spyOn(client, 'invalidateQueries')
  const source = new FakeSource()
  const visibility = new FakeVisibilityTarget()
  const online = new FakeTarget()
  const disconnect = connectServerEvents({
    client,
    createSource: () => source,
    visibilityTarget: visibility,
    onlineTarget: online,
  })
  return { client, spy, source, visibility, online, disconnect }
}

describe('connectServerEvents verdrahtet die Ereignisse (F-UI-07)', () => {
  it('abonniert jeden bekannten Ereignistyp und den message-Rueckfall', () => {
    const { source, disconnect } = setup()
    expect([...source.listeners.keys()].sort()).toEqual([...SSE_EVENT_TYPES, 'message'].sort())
    // Unbekannte benannte Ereignisse werden nicht abonniert (EventSource kennt
    // keinen Platzhalter); der Serververtrag ist SSE_EVENT_TYPES.
    expect(source.listeners.has('etwas.neues')).toBe(false)
    disconnect()
  })

  it('invalidiert bei einem benannten Ereignis die betroffenen Abfragen', () => {
    const { spy, source } = setup()
    source.emit(
      'transaction.changed',
      frameEvent('transaction.changed', '{"type":"transaction.changed","ids":{"transaction":7}}'),
    )
    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.transactions.root })
    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.accounts.root })
    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.groups.root })
  })

  it('laedt bei resync alles neu', () => {
    const { spy, source } = setup()
    source.emit('resync', frameEvent('resync', '{"type":"resync"}'))
    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy).toHaveBeenCalledWith()
  })

  it('laedt bei einem message-Rahmen mit unbekanntem Typ fail-safe alles neu', () => {
    const { spy, source } = setup()
    source.emit('message', frameEvent('message', '{"type":"etwas.neues"}'))
    expect(spy).toHaveBeenCalledWith()
  })

  it('ignoriert einen unbrauchbaren Rahmen ohne Invalidierung', () => {
    const { spy, source } = setup()
    source.emit('message', frameEvent('message', 'kein json'))
    expect(spy).not.toHaveBeenCalled()
  })
})

describe('connectServerEvents Rueckfall ohne Verbindung (F-CON-04)', () => {
  it('laedt beim Zurueckkehren in den sichtbaren Tab neu', () => {
    const { spy, visibility } = setup()
    visibility.visibilityState = 'hidden'
    visibility.emit('visibilitychange')
    expect(spy).not.toHaveBeenCalled()
    visibility.visibilityState = 'visible'
    visibility.emit('visibilitychange')
    expect(spy).toHaveBeenCalledWith()
  })

  it('laedt beim Wiederkehren des Netzes neu', () => {
    const { spy, online } = setup()
    online.emit('online')
    expect(spy).toHaveBeenCalledWith()
  })
})

describe('connectServerEvents Aufraeumen', () => {
  it('schliesst die Quelle und entfernt die Zuhoerer', () => {
    const { source, visibility, online, disconnect } = setup()
    disconnect()
    expect(source.closed).toBe(true)
    expect(visibility.listeners.get('visibilitychange') ?? []).toHaveLength(0)
    expect(online.listeners.get('online') ?? []).toHaveLength(0)
  })
})
