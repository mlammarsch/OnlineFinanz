/**
 * Vitest fuer die Zuordnung der SSE-Ereignisse (T-126, F-UI-07, F-CON-04).
 *
 * Geprueft wird jede Ereignisart des Servers: die reine Funktion
 * {@link eventToQueryKeys} bildet jeden Typ auf die betroffenen Query-Schluessel
 * ab, `resync` und unbekannte Typen laden alles neu. Zusaetzlich werden die
 * reinen Helfer des Hooks (Rahmen lesen, Invalidierung ausloesen) ohne Browser
 * geprueft; der Netzwerkwaechter der E2E-Tests deckt die Verdrahtung im echten
 * Browser ab.
 */

import { QueryClient } from '@tanstack/react-query'
import { describe, expect, it, vi } from 'vitest'

import { RELOAD_ALL, SSE_EVENT_TYPES, eventToQueryKeys } from './events'
import { queryKeys } from './keys'
import { invalidateForEvent, parseSseEvent } from '../hooks/useServerEvents'

describe('eventToQueryKeys je Ereignisart (F-UI-07, F-CON-04)', () => {
  it('transaction.changed invalidiert Buchungen, Konten, Gruppen, Abstimmung und Details', () => {
    expect(eventToQueryKeys('transaction.changed', { transaction: 7, account: 3 })).toEqual([
      queryKeys.transactions.root,
      queryKeys.accounts.root,
      queryKeys.groups.root,
      queryKeys.reconciliation.root,
      queryKeys.transactions.detail(7),
      queryKeys.accounts.detail(3),
    ])
  })

  it('transaction.changed ohne IDs liefert nur die Ressourcenwurzeln', () => {
    expect(eventToQueryKeys('transaction.changed')).toEqual([
      queryKeys.transactions.root,
      queryKeys.accounts.root,
      queryKeys.groups.root,
      queryKeys.reconciliation.root,
    ])
  })

  it('account.changed invalidiert Konten, Gruppen, Auftraege, App-Info, Abstimmung und Detail', () => {
    expect(eventToQueryKeys('account.changed', { account: 5 })).toEqual([
      queryKeys.accounts.root,
      queryKeys.groups.root,
      queryKeys.standingOrders.root,
      queryKeys.appInfo(),
      queryKeys.reconciliation.root,
      queryKeys.accounts.detail(5),
    ])
  })

  it('group.changed invalidiert Gruppen, Konten, App-Info, Abstimmung und Detail', () => {
    expect(eventToQueryKeys('group.changed', { group: 2 })).toEqual([
      queryKeys.groups.root,
      queryKeys.accounts.root,
      queryKeys.appInfo(),
      queryKeys.reconciliation.root,
      queryKeys.groups.detail(2),
    ])
  })

  it('account.deleted invalidiert alle kontobezogenen Bereiche', () => {
    expect(eventToQueryKeys('account.deleted', { account: 1 })).toEqual([
      queryKeys.accounts.root,
      queryKeys.groups.root,
      queryKeys.transactions.root,
      queryKeys.standingOrders.root,
      queryKeys.appInfo(),
      queryKeys.reconciliation.root,
    ])
  })

  it('duplicate.changed invalidiert Buchungen, Konten, Gruppen und Abstimmung', () => {
    expect(eventToQueryKeys('duplicate.changed', { decision: 4 })).toEqual([
      queryKeys.transactions.root,
      queryKeys.accounts.root,
      queryKeys.groups.root,
      queryKeys.reconciliation.root,
    ])
  })

  it('import.finished invalidiert Buchungen, Konten, Gruppen, Auftraege und Abstimmung', () => {
    expect(eventToQueryKeys('import.finished', { run: 9 })).toEqual([
      queryKeys.transactions.root,
      queryKeys.accounts.root,
      queryKeys.groups.root,
      queryKeys.standingOrders.root,
      queryKeys.reconciliation.root,
    ])
  })

  it('bank_error.changed invalidiert die Bankfehler-Liste und die Detailabfrage (F-SYN-09)', () => {
    expect(eventToQueryKeys('bank_error.changed', { bank_error: 6 })).toEqual([
      queryKeys.bankErrors.root,
      queryKeys.bankErrors.detail(6),
    ])
  })

  it('bank_error.changed ohne ID liefert nur die Ressourcenwurzel', () => {
    expect(eventToQueryKeys('bank_error.changed')).toEqual([queryKeys.bankErrors.root])
  })

  it('status.changed invalidiert die Statusabfrage fuer den Kopfzeilenhinweis (F-UI-08)', () => {
    expect(eventToQueryKeys('status.changed', {})).toEqual([queryKeys.status.root])
  })

  it('transaction.changed aktualisiert das Badge ungepruefter Buchungen (F-KTO-09)', () => {
    // Das Kennzeichen "geprueft" aendert `unchecked_count` je Konto und Gruppe;
    // die Konten- und Gruppenlisten muessen daher nachladen (F-KTO-09).
    const result = eventToQueryKeys('transaction.changed', { account: 3 })
    expect(result).toContainEqual(queryKeys.accounts.root)
    expect(result).toContainEqual(queryKeys.groups.root)
  })

  it.each(['sync.status', 'sync.tan_required', 'sync.tan_answered'] as const)(
    '%s invalidiert nur (TAN-Dialog folgt M6)',
    (type) => {
      expect(eventToQueryKeys(type, { job: 11 })).toEqual([
        queryKeys.accounts.root,
        queryKeys.transactions.root,
        queryKeys.standingOrders.root,
        queryKeys.reconciliation.root,
      ])
    },
  )

  it('resync laedt alles neu (F-CON-04)', () => {
    expect(eventToQueryKeys('resync', {})).toBe(RELOAD_ALL)
  })

  it('unbekannte Ereignisse laden fail-safe alles neu', () => {
    expect(eventToQueryKeys('etwas.neues', {})).toBe(RELOAD_ALL)
  })

  it('deckt jede Ereignisart ab und liefert nie eine leere Zuordnung', () => {
    for (const type of SSE_EVENT_TYPES) {
      const result = eventToQueryKeys(type)
      if (type === 'resync') {
        expect(result).toBe(RELOAD_ALL)
      } else {
        expect(Array.isArray(result)).toBe(true)
        expect((result as readonly unknown[]).length).toBeGreaterThan(0)
      }
    }
  })
})

describe('parseSseEvent liest Rahmen ohne DOM (F-CON-04)', () => {
  it('liest Typ und IDs aus der Nutzlast', () => {
    const event = parseSseEvent(
      'transaction.changed',
      '{"type":"transaction.changed","ids":{"transaction":42,"account":1}}',
      '17',
    )
    expect(event).toEqual({
      id: '17',
      type: 'transaction.changed',
      payload: { transaction: 42, account: 1 },
    })
  })

  it('faellt auf den Ereignisnamen zurueck, wenn die Nutzlast keinen Typ traegt', () => {
    const event = parseSseEvent('account.changed', '{"ids":{"account":3}}')
    expect(event?.type).toBe('account.changed')
    expect(event?.payload).toEqual({ account: 3 })
  })

  it('liefert null fuer unbrauchbare Rahmen', () => {
    expect(parseSseEvent('message', 'kein json')).toBeNull()
    expect(parseSseEvent('message', '[1,2,3]')).toBeNull()
    expect(parseSseEvent('message', '{"ids":{}}')).toBeNull()
  })
})

describe('invalidateForEvent loest die Invalidierung aus (F-UI-07)', () => {
  it('invalidiert jede betroffene Wurzel', () => {
    const client = new QueryClient()
    const spy = vi.spyOn(client, 'invalidateQueries')

    invalidateForEvent(client, 'transaction.changed', { transaction: 7 })

    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.transactions.root })
    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.accounts.root })
    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.groups.root })
    expect(spy).toHaveBeenCalledWith({ queryKey: queryKeys.transactions.detail(7) })
  })

  it('laedt bei resync alles neu (ohne Filter)', () => {
    const client = new QueryClient()
    const spy = vi.spyOn(client, 'invalidateQueries')

    invalidateForEvent(client, 'resync', {})

    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy).toHaveBeenCalledWith()
  })
})
