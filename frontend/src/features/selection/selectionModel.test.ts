/**
 * Vitest der reinen Auswahl-Logik (T-150, F-SEL-01, F-CON-02).
 *
 * Belegt die Regeln ohne React: Setzen/Entfernen einer Buchung (Setz-Semantik),
 * die Uebernahme der von `GET /api/search/selection` gelieferten Eintraege
 * ("Alle"), die Summe mit getrennt ausgewiesener Fremdwaehrung und die
 * Uebersetzung des Ansichtszustands in die Auswahl-Parameter (gleiche Filter wie
 * die aktuelle Liste, F-SUC-03).
 */

import { describe, expect, it } from 'vitest'

import type { SelectionItem } from '../../api/types'
import { DEFAULT_VIEW_STATE } from '../view/useViewParams'
import {
  EMPTY_SELECTION,
  entriesFromItems,
  selectionParamsFromView,
  summarizeSelection,
  toggleEntry,
  type SelectableRow,
} from './selectionModel'

/** Minimale auswaehlbare Zeile (Buchungsliste oder Suchtreffer). */
function makeRow(id: number, overrides: Partial<SelectableRow> = {}): SelectableRow {
  return {
    id,
    version: 1,
    amount_cents: -4883,
    currency: 'EUR',
    status: 'gebucht',
    ...overrides,
  }
}

/** Auswahl-Eintrag der API-Antwort. */
function makeItem(id: number, overrides: Partial<SelectionItem> = {}): SelectionItem {
  return {
    id,
    version: 3,
    amount_cents: 1000,
    currency: 'EUR',
    status: 'gebucht',
    ...overrides,
  }
}

describe('toggleEntry (F-SEL-01, F-CON-01)', () => {
  it('fuegt eine Buchung hinzu und entfernt sie wieder', () => {
    const added = toggleEntry(EMPTY_SELECTION, makeRow(7), true)
    expect(added.size).toBe(1)
    expect(added.get(7)).toEqual({
      version: 1,
      amountCents: -4883,
      currency: 'EUR',
      status: 'gebucht',
    })

    const removed = toggleEntry(added, makeRow(7), false)
    expect(removed.size).toBe(0)
  })

  it('liefert bei unveraenderter Auswahl dieselbe Abbildung (Setz-Semantik)', () => {
    const empty = toggleEntry(EMPTY_SELECTION, makeRow(7), false)
    expect(empty).toBe(EMPTY_SELECTION)

    const added = toggleEntry(EMPTY_SELECTION, makeRow(7), true)
    expect(toggleEntry(added, makeRow(7), true)).toBe(added)
  })
})

describe('entriesFromItems ("Alle", F-SEL-01)', () => {
  it('uebernimmt ID, Version, Betrag, Waehrung und Status der API-Eintraege', () => {
    const entries = entriesFromItems([
      makeItem(1, { version: 2, amount_cents: -100, currency: 'EUR' }),
      makeItem(2, { version: 5, amount_cents: 250, currency: 'USD', status: 'vorgemerkt' }),
    ])
    expect(entries.size).toBe(2)
    expect(entries.get(1)).toEqual({
      version: 2,
      amountCents: -100,
      currency: 'EUR',
      status: 'gebucht',
    })
    expect(entries.get(2)?.version).toBe(5)
    expect(entries.get(2)?.status).toBe('vorgemerkt')
  })
})

describe('summarizeSelection (F-SEL-01)', () => {
  it('liefert ohne Auswahl keine Summe', () => {
    expect(summarizeSelection(EMPTY_SELECTION)).toEqual({ count: 0, total: null, foreign: [] })
  })

  it('summiert eine Waehrung und zaehlt die Buchungen', () => {
    let entries = EMPTY_SELECTION
    entries = toggleEntry(entries, makeRow(1, { amount_cents: -4883 }), true)
    entries = toggleEntry(entries, makeRow(2, { amount_cents: 1234 }), true)
    entries = toggleEntry(entries, makeRow(3, { amount_cents: -777 }), true)

    const summary = summarizeSelection(entries)
    expect(summary.count).toBe(3)
    expect(summary.total).toEqual({ currency: 'EUR', amountCents: -4426 })
    expect(summary.foreign).toEqual([])
  })

  it('weist Fremdwaehrung getrennt aus (haeufigste Waehrung ist die Hauptsumme)', () => {
    let entries = EMPTY_SELECTION
    entries = toggleEntry(entries, makeRow(1, { amount_cents: 1000 }), true)
    entries = toggleEntry(entries, makeRow(2, { amount_cents: 2000 }), true)
    entries = toggleEntry(
      entries,
      makeRow(3, { amount_cents: 500, currency: 'USD' }),
      true,
    )

    const summary = summarizeSelection(entries)
    expect(summary.count).toBe(3)
    expect(summary.total).toEqual({ currency: 'EUR', amountCents: 3000 })
    expect(summary.foreign).toEqual([{ currency: 'USD', amountCents: 500 }])
  })

  it('sortiert mehrere Fremdwaehrungen stabil nach Waehrungscode', () => {
    let entries = EMPTY_SELECTION
    entries = toggleEntry(entries, makeRow(1, { amount_cents: 100 }), true)
    entries = toggleEntry(entries, makeRow(2, { amount_cents: 10, currency: 'USD' }), true)
    entries = toggleEntry(entries, makeRow(3, { amount_cents: 20, currency: 'CHF' }), true)

    const summary = summarizeSelection(entries)
    expect(summary.total?.currency).toBe('EUR')
    expect(summary.foreign).toEqual([
      { currency: 'CHF', amountCents: 20 },
      { currency: 'USD', amountCents: 10 },
    ])
  })
})

describe('selectionParamsFromView (F-SEL-01, F-SUC-03)', () => {
  it('bindet die Tagesliste an ihr Konto und uebernimmt die Filter', () => {
    const params = selectionParamsFromView(
      {
        ...DEFAULT_VIEW_STATE,
        q: 'Miete',
        checked: false,
        reconciled: true,
        with_note: true,
        period: 'all',
      },
      { accountId: 42, groupId: null },
      'list',
      { kind: 'account', id: 42 },
    )
    expect(params).toEqual({
      scope: 'account',
      account_id: 42,
      period: 'all',
      q: 'Miete',
      checked: false,
      reconciled: true,
      with_note: true,
    })
  })

  it('bindet die Tagesliste an ihre Gruppe', () => {
    const params = selectionParamsFromView(
      DEFAULT_VIEW_STATE,
      { accountId: null, groupId: 9 },
      'list',
      { kind: 'group', id: 9 },
    )
    expect(params).toEqual({ scope: 'group', group_id: 9, period: '365' })
  })

  it('folgt in der flachen Liste dem Bereich aus der URL (F-SUC-03)', () => {
    const all = selectionParamsFromView(
      DEFAULT_VIEW_STATE,
      { accountId: 42, groupId: null },
      'flat',
      { kind: 'account', id: 42 },
    )
    expect(all).toEqual({ scope: 'all', period: '365' })

    const account = selectionParamsFromView(
      { ...DEFAULT_VIEW_STATE, scope: 'account' },
      { accountId: 42, groupId: null },
      'flat',
      { kind: 'account', id: 42 },
    )
    expect(account).toEqual({ scope: 'account', account_id: 42, period: '365' })
  })

  it('laesst einen Bereich ohne Routen-ID auf alle Konten zurueckfallen', () => {
    const params = selectionParamsFromView(
      { ...DEFAULT_VIEW_STATE, scope: 'group' },
      { accountId: null, groupId: null },
      'flat',
      null,
    )
    expect(params).toEqual({ scope: 'all', period: '365' })
  })
})
