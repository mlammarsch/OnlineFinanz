/**
 * Abfrage der flachen Suchtrefferliste (F-SUC-01..07, F-UI-04).
 *
 * Die Suche nimmt denselben Ansichtszustand wie die Buchungsliste aus der URL
 * (`features/view/useViewParams.ts`, T-145): `q` (F-SUC-01/02), `period`/`from`/
 * `to` (F-SUC-04), `checked`/`reconciled`/`with_note` (F-SUC-07, F-ABS-04),
 * `sort`/`direction` (F-SUC-05) und `scope` (F-SUC-03). Geladen wird per
 * Keyset-Cursor seitenweise (`useInfiniteQuery`, `next_cursor`); das virtuelle
 * Scrollen liegt in `SearchResults.tsx`, der Schlüssel je Zeile ist die
 * Buchungs-ID.
 *
 * Der Bereich (`scope`) braucht die ID der Route: `account`/`group` ohne
 * zugehoerige ID fallen auf `all` zurueck (etwa auf `/suche`, F-SUC-03). Die
 * Auswertung liegt in `services/search.py`; dieser Hook uebersetzt nur Zustand
 * und Bereich in Anfrageparameter.
 */

import { useInfiniteQuery } from '@tanstack/react-query'
import { useMemo } from 'react'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { SearchParams, SearchResponse, SearchScope } from '../../api/types'
import type { ViewState } from '../view/useViewParams'

/** Bereichsbezug der Suche aus der Route (F-SUC-03). */
export interface SearchScopeIds {
  /** ID des aktuellen Kontos aus der Route; `null` ohne Kontobezug. */
  accountId: number | null
  /** ID der aktuellen Gruppe aus der Route; `null` ohne Gruppenbezug. */
  groupId: number | null
}

/**
 * Loest den gewuenschten Bereich gegen die Route auf (reine Funktion).
 *
 * `account`/`group` brauchen die ID der Route; fehlt sie, faellt der Bereich auf
 * `all` zurueck (etwa auf `/suche`). Gleiche Eingabe -> gleiche Ausgabe.
 */
export function effectiveScope(state: ViewState, ids: SearchScopeIds): SearchScope {
  if (state.scope === 'account' && ids.accountId !== null) {
    return 'account'
  }
  if (state.scope === 'group' && ids.groupId !== null) {
    return 'group'
  }
  return 'all'
}

/**
 * Uebersetzt Ansichtszustand und Bereich in die Parameter von `GET /api/search`
 * (reine Funktion; F-SUC-01..05/07, F-ABS-04).
 *
 * Weitergegeben werden immer `scope`, `period`, `sort` und `direction`; leere
 * Filter entfallen, damit die Anfrage kurz bleibt. Bei `scope=account`/`group`
 * kommt die jeweilige ID hinzu, bei `scope=all` keine. `sort`/`direction` sind
 * der Server-Sortierung der flachen Trefferliste vorbehalten (F-SUC-05).
 */
export function searchParamsFromView(state: ViewState, ids: SearchScopeIds): SearchParams {
  const scope = effectiveScope(state, ids)
  const params: SearchParams = {
    scope,
    period: state.period,
    sort: state.sort,
    direction: state.direction,
  }
  if (scope === 'account' && ids.accountId !== null) {
    params.account_id = ids.accountId
  }
  if (scope === 'group' && ids.groupId !== null) {
    params.group_id = ids.groupId
  }
  if (state.q !== '') {
    params.q = state.q
  }
  if (state.from !== null) {
    params.from = state.from
  }
  if (state.to !== null) {
    params.to = state.to
  }
  if (state.checked !== null) {
    params.checked = state.checked
  }
  if (state.reconciled !== null) {
    params.reconciled = state.reconciled
  }
  if (state.with_note) {
    params.with_note = true
  }
  return params
}

/**
 * Laedt die Suchtreffer seitenweise (F-SUC-01..07).
 *
 * Die erste Seite traegt die Treffer und die Trefferzahl/Treffersumme der
 * gesamten gefilterten Menge (F-SUC-06); jede Folgeseite kommt ueber
 * `next_cursor` (Keyset) nach. `getNextPageParam` liefert `null` am Ende und
 * beendet so das Nachladen. Der Query-Key haengt am zentralen
 * `queryKeys.search.list`, damit SSE-Ereignisse (F-UI-07) die Suche
 * invalidieren koennen.
 */
export function useSearch(state: ViewState, ids: SearchScopeIds) {
  const params = useMemo(() => searchParamsFromView(state, ids), [state, ids])

  return useInfiniteQuery({
    queryKey: queryKeys.search.list(params),
    initialPageParam: null as string | null,
    queryFn: ({ pageParam }): Promise<SearchResponse> =>
      apiGet<SearchResponse>('/api/search', { query: { ...params, cursor: pageParam } }),
    getNextPageParam: (lastPage) => lastPage.next_cursor,
  })
}
