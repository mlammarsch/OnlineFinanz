import { describe, expect, it } from 'vitest'

import { DEFAULT_VIEW_STATE, type ViewState } from '../view/useViewParams'
import { buildExportRequest, exportScopeFor, type ExportRouteContext } from './exportRequest'

// Reine Funktionen des Export-Anfragekoerpers (F-EXP-01/02). Der Umfang folgt
// der aktuellen Ansicht (Konto, Gruppe, Suchtreffer, Auswahl, alle Konten);
// Zeitraum und Filter stammen aus dem Ansichtszustand (F-EXP-02).

function view(patch: Partial<ViewState> = {}): ViewState {
  return { ...DEFAULT_VIEW_STATE, ...patch }
}

const NO_ROUTE: ExportRouteContext = { accountId: null, groupId: null, searchView: false }

describe('exportScopeFor (F-EXP-01)', () => {
  it('Konto, Gruppe, Suchtreffer und alle Konten aus der Route', () => {
    expect(exportScopeFor({ accountId: 3, groupId: null, searchView: false })).toBe('account')
    expect(exportScopeFor({ accountId: null, groupId: 7, searchView: false })).toBe('group')
    expect(exportScopeFor({ accountId: null, groupId: null, searchView: true })).toBe('search')
    expect(exportScopeFor(NO_ROUTE)).toBe('all')
  })

  it('ein erzwungener Umfang hat Vorrang (Auswahl, T-154)', () => {
    expect(exportScopeFor({ accountId: 3, groupId: null, searchView: false }, 'selection')).toBe('selection')
    expect(exportScopeFor(NO_ROUTE, 'search')).toBe('search')
  })
})

describe('buildExportRequest (F-EXP-02)', () => {
  it('setzt Konto-ID und Zeitraum/Filter der Ansicht', () => {
    const request = buildExportRequest({
      view: view({ period: '90', checked: true, reconciled: false, with_note: true, from: '2026-01-01' }),
      route: { accountId: 5, groupId: null, searchView: false },
      format: 'csv',
    })
    expect(request).toMatchObject({
      format: 'csv',
      scope: 'account',
      account_id: 5,
      period: '90',
      checked: true,
      reconciled: false,
      with_note: true,
      from: '2026-01-01',
    })
    expect(request.group_id).toBeUndefined()
    expect(request.transaction_ids).toBeUndefined()
  })

  it('setzt die Gruppen-ID bei Umfang Gruppe', () => {
    const request = buildExportRequest({
      view: view(),
      route: { accountId: null, groupId: 9, searchView: false },
      format: 'json',
    })
    expect(request.scope).toBe('group')
    expect(request.group_id).toBe(9)
    expect(request.account_id).toBeUndefined()
  })

  it('uebernimmt den Suchtext nur nicht-leer und getrimmt', () => {
    const withQuery = buildExportRequest({
      view: view({ q: '  Miete  ', sort: 'amount', direction: 'asc' }),
      route: { accountId: null, groupId: null, searchView: true },
      format: 'json',
    })
    expect(withQuery.scope).toBe('search')
    expect(withQuery.q).toBe('Miete')
    expect(withQuery.sort).toBe('amount')
    expect(withQuery.direction).toBe('asc')

    const emptyQuery = buildExportRequest({
      view: view({ q: '   ' }),
      route: NO_ROUTE,
      format: 'json',
    })
    expect(emptyQuery.q).toBeUndefined()
  })

  it('baut die Auswahl mit transaction_ids (T-154)', () => {
    const request = buildExportRequest({
      view: view({ q: 'Treffer', period: 'all' }),
      route: { accountId: 3, groupId: null, searchView: false },
      format: 'md',
      scope: 'selection',
      transactionIds: [11, 12, 13],
    })
    expect(request.scope).toBe('selection')
    expect(request.transaction_ids).toEqual([11, 12, 13])
    expect(request.account_id).toBeUndefined()
    expect(request.period).toBe('all')
  })

  it('haengt Profil und CSV-Optionen an', () => {
    const request = buildExportRequest({
      view: view(),
      route: NO_ROUTE,
      format: 'csv',
      profileId: 2,
      csv: { delimiter: ',', decimal_separator: 'point', columns: ['booking_date', 'amount'] },
    })
    expect(request.profile_id).toBe(2)
    expect(request.csv).toEqual({ delimiter: ',', decimal_separator: 'point', columns: ['booking_date', 'amount'] })
  })
})
