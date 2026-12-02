/**
 * Vitest der reinen Zerlegung `flattenPages` (T-131, F-BUC-06).
 *
 * Belegt, dass ein Buchungstag ueber eine Seitengrenze zu genau **einem**
 * Tageskopf mit beiden Zeilengruppen zusammengefuehrt wird, dass der Tagessaldo
 * aus der ersten Seite des Tages stammt und dass die Tagessumme ueber beide
 * Seiten summiert wird. Ebenso: eine leere Seite traegt nichts bei.
 */

import { describe, expect, it } from 'vitest'

import type { TransactionDay, TransactionListResponse, TransactionRow } from '../../api/types'
import { DEFAULT_VIEW_STATE } from '../view/useViewParams'
import { flattenPages, listParamsFromView, type TransactionListItem } from './useTransactionList'

type DayItem = Extract<TransactionListItem, { type: 'day' }>
type RowItem = Extract<TransactionListItem, { type: 'row' }>

const isDay = (item: TransactionListItem): item is DayItem => item.type === 'day'
const isRowOfDay =
  (day: string) =>
  (item: TransactionListItem): item is RowItem =>
    item.type === 'row' && item.day === day

/** Minimalzeile der Buchungsliste; nur id und Betrag sind fuer die Zerlegung relevant. */
function makeRow(id: number, amountCents: number): TransactionRow {
  return {
    id,
    account_id: 1,
    account_name: 'Demo Konto',
    status: 'gebucht',
    origin: 'csv',
    counterparty: null,
    purpose: null,
    amount_cents: amountCents,
    currency: 'EUR',
    has_note: false,
    checked: false,
    reconciled: false,
    version: 1,
  }
}

/** Tagesgruppe mit aus den Zeilen berechneter Tagessumme. */
function makeDay(day: string, balanceEndCents: number, rows: TransactionRow[]): TransactionDay {
  return {
    day,
    sum_cents: rows.reduce((sum, row) => sum + row.amount_cents, 0),
    balance_end_cents: balanceEndCents,
    transactions: rows,
  }
}

/** Antwortseite mit minimalem Kopf (Zerlegung nutzt nur `days`). */
function makePage(days: TransactionDay[]): TransactionListResponse {
  return {
    head: {
      scope: 'account',
      id: 1,
      name: 'Demo Konto',
      currency: 'EUR',
      balance_cents: 0,
      icon_url: null,
      account_count: 1,
    },
    pending: null,
    days,
    next_cursor: null,
  }
}

describe('flattenPages (F-BUC-06)', () => {
  it('fuehrt einen Tag ueber die Seitengrenze zu genau einem Tageskopf zusammen', () => {
    const pageOne = makePage([
      makeDay('2026-01-12', 109500, [makeRow(1, 1000)]),
      makeDay('2026-01-11', 108500, [makeRow(2, -500)]),
    ])
    const pageTwo = makePage([
      makeDay('2026-01-11', 108500, [makeRow(3, -200)]),
      makeDay('2026-01-10', 109700, [makeRow(4, 3000)]),
    ])

    const items = flattenPages([pageOne, pageTwo])

    // Genau ein Kopf je Tag; keine Doppelung an der Seitengrenze.
    const headers = items.filter(isDay)
    expect(headers.map((header) => header.day)).toEqual(['2026-01-12', '2026-01-11', '2026-01-10'])

    // Der Tagessaldo kommt aus der ersten Seite des Tages (docs/api.md).
    const merged = headers.find((header) => header.day === '2026-01-11')
    expect(merged).toBeDefined()
    expect(merged?.balanceEndCents).toBe(108500)

    // Die Tagessumme summiert beide Seiten: -500 + -200 = -700.
    expect(merged?.sumCents).toBe(-700)

    // Die Zeilen des geteilten Tages stehen in Reihenfolge beider Seiten.
    expect(items.filter(isRowOfDay('2026-01-11')).map((item) => item.row.id)).toEqual([2, 3])

    // Kopf steht jeweils vor seinen Zeilen.
    expect(items.map((item) => item.type)).toEqual(['day', 'row', 'day', 'row', 'row', 'day', 'row'])
  })

  it('traegt aus einer leeren Seite nichts bei', () => {
    const items = flattenPages([makePage([]), makePage([makeDay('2026-01-12', 1000, [makeRow(1, 1000)])])])
    expect(items.map((item) => item.type)).toEqual(['day', 'row'])
  })

  it('liefert ohne Seiten eine leere Folge', () => {
    expect(flattenPages([])).toEqual([])
  })
})

describe('listParamsFromView (T-145, F-SUC-01/04/07, F-ABS-04)', () => {
  it('reicht den Standard-Zeitraum 365 durch und laesst leere Filter weg', () => {
    expect(listParamsFromView(DEFAULT_VIEW_STATE)).toEqual({ period: '365' })
  })

  it('reicht Zeitraum, Zeitraumgrenzen, Filter und Suchtext durch', () => {
    const params = listParamsFromView({
      ...DEFAULT_VIEW_STATE,
      q: 'Miete',
      period: 'custom',
      from: '2026-01-01',
      to: '2026-03-31',
      checked: true,
      reconciled: false,
      with_note: true,
    })
    expect(params).toEqual({
      period: 'custom',
      from: '2026-01-01',
      to: '2026-03-31',
      checked: true,
      reconciled: false,
      with_note: true,
      q: 'Miete',
    })
  })

  it('gibt Sortierung und Bereich der flachen Trefferliste nicht weiter (F-BUC-03)', () => {
    const params = listParamsFromView({
      ...DEFAULT_VIEW_STATE,
      sort: 'amount',
      direction: 'asc',
      scope: 'group',
    })
    expect(params).toEqual({ period: '365' })
  })
})
