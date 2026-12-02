/**
 * Vitest der Abstimmungsabfrage (T-149, F-ABS-03, F-KTO-02, F-UI-07).
 *
 * Die reinen Helfer bilden den Bereich auf den API-Pfad und den zentralen
 * Query-Key aus `api/keys.ts` ab. Der Key beginnt mit der Wurzel
 * `queryKeys.reconciliation.root`, damit die SSE-Anbindung (T-126) dieselbe
 * Ressource invalidiert - der Kopf aktualisiert sich dann ohne Neuladen.
 * Zusaetzlich geprueft: die deutsche Benennung der nicht abgestimmten Buchungen
 * und das getrennte Ausweisen der Fremdwaehrungen einer Gruppe (nicht in die
 * Buchwaehrung addiert).
 */

import { describe, expect, it } from 'vitest'

import { queryKeys } from '../../api/keys'
import type { AccountReconciliation, GroupReconciliation } from '../../api/types'
import {
  foreignTotals,
  reconciliationPath,
  reconciliationQueryKey,
  unreconciledLabel,
} from './useReconciliation'

describe('reconciliationPath (F-ABS-03)', () => {
  it('bildet ein Konto auf seine Abstimmungsroute ab', () => {
    expect(reconciliationPath({ kind: 'account', id: 7 })).toBe('/api/accounts/7/reconciliation')
  })

  it('bildet eine Gruppe auf ihre Abstimmungsroute ab', () => {
    expect(reconciliationPath({ kind: 'group', id: 3 })).toBe('/api/groups/3/reconciliation')
  })
})

describe('reconciliationQueryKey (F-UI-07)', () => {
  it('nutzt den Konto-Schluessel aus T-145', () => {
    expect(reconciliationQueryKey({ kind: 'account', id: 7 })).toEqual(
      queryKeys.reconciliation.account(7),
    )
  })

  it('nutzt den Gruppen-Schluessel aus T-145', () => {
    expect(reconciliationQueryKey({ kind: 'group', id: 3 })).toEqual(
      queryKeys.reconciliation.group(3),
    )
  })

  it('beginnt mit der Ressourcenwurzel, damit SSE invalidieren kann', () => {
    expect(reconciliationQueryKey({ kind: 'account', id: 7 })[0]).toBe('reconciliation')
    expect(reconciliationQueryKey({ kind: 'group', id: 3 })[0]).toBe('reconciliation')
  })
})

const ACCOUNT: AccountReconciliation = {
  account_id: 1,
  opening_balance_derived: true,
  currency: 'EUR',
  opening_balance_cents: 0,
  reconciled_balance_cents: 0,
  unreconciled_count: 0,
  unreconciled_sum_cents: 0,
  balance_cents: null,
  difference_cents: null,
}

const GROUP: GroupReconciliation = {
  ...ACCOUNT,
  group_id: 5,
  member_count: 2,
  foreign: [
    {
      currency: 'USD',
      opening_balance_cents: 0,
      reconciled_balance_cents: 123_456,
      unreconciled_count: 1,
      unreconciled_sum_cents: 12_345,
      balance_cents: null,
      difference_cents: null,
    },
  ],
}

describe('unreconciledLabel (F-ABS-03)', () => {
  it('benennt eine einzelne Buchung im Singular', () => {
    expect(unreconciledLabel(1)).toBe('1 Buchung')
  })

  it('benennt mehrere Buchungen im Plural', () => {
    expect(unreconciledLabel(0)).toBe('0 Buchungen')
    expect(unreconciledLabel(12)).toBe('12 Buchungen')
  })
})

describe('foreignTotals (F-ABS-03, F-KTO-02)', () => {
  it('liefert bei einer Gruppe die getrennten Fremdwaehrungen', () => {
    expect(foreignTotals(GROUP)).toEqual(GROUP.foreign)
  })

  it('liefert bei einem Konto keine Fremdwaehrung', () => {
    expect(foreignTotals(ACCOUNT)).toEqual([])
  })
})
