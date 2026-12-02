/**
 * Filter- und Ansichtszustand der Buchungsansicht in der URL (F-SUC-01/04/07,
 * F-ABS-04, F-EXP-02).
 *
 * Der Zustand liegt bewusst in der URL (Query-Parameter) statt in einem lokalen
 * Speicher: so bleiben Ansicht und Filter beim Neuladen, in einem Lesezeichen,
 * beim Teilen eines Links und im Verlauf erhalten. Der Export der aktuellen
 * Ansicht (F-EXP-02) liest dieselben Felder.
 *
 * Erfasste Felder: `q` (Suchtext), `period`/`from`/`to` (Zeitraum), `checked`,
 * `reconciled`, `with_note` (Zusatzfilter), `sort`/`direction` (Sortierung der
 * flachen Trefferliste) und `scope` (Bereich alle/Konto/Gruppe). Standardwerte
 * sind `period=365` und `sort=date`/`direction=desc` (F-SUC-04/05).
 *
 * Schreibverhalten: Das Tippen im Suchfeld schreibt mit `replace` (kein neuer
 * Verlaufseintrag je Tastendruck), ein Filterwechsel dagegen als neuer Eintrag,
 * damit der Browser-Zurueck den vorigen Filter wiederherstellt (F-MOB-05).
 *
 * `parseViewState`/`serializeViewState` sind reine Funktionen (gleiche Eingabe
 * -> gleiche Ausgabe) und in `useViewParams.test.ts` geprueft; die Werte werden
 * gegen die erlaubten Mengen geprueft, unbekannte Werte fallen auf den Standard
 * zurueck (kein Fehlerbild durch eine manipulierte URL).
 */

import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router'

import type { SearchScope, SearchSort, SortDirection, TransactionPeriod } from '../../api/types'

/** Filter- und Ansichtszustand der Buchungsansicht (F-EXP-02). */
export interface ViewState {
  /** Suchtext; leer bedeutet "keine Suche". */
  q: string
  /** Zeitraum (F-SUC-04); Standard `365`. */
  period: TransactionPeriod
  /** Von-Datum (`JJJJ-MM-TT`) bei `period=custom`. */
  from: string | null
  /** Bis-Datum (`JJJJ-MM-TT`) bei `period=custom`. */
  to: string | null
  /** Abstimmungsfilter (F-ABS-04): `true`/`false`/`null` (alle). */
  checked: boolean | null
  /** Kennzeichenfilter (F-ABS-04): `true`/`false`/`null` (alle). */
  reconciled: boolean | null
  /** Nur Buchungen mit Notiz (F-SUC-07). */
  with_note: boolean
  /** Sortierfeld der flachen Trefferliste (F-SUC-05); Standard `date`. */
  sort: SearchSort
  /** Sortierrichtung (F-SUC-05); Standard `desc`. */
  direction: SortDirection
  /** Bereich der Suche (F-SUC-03): `all`, `account` oder `group`. */
  scope: SearchScope
}

/** Standardwerte des Ansichtszustands (F-SUC-04/05). */
export const DEFAULT_VIEW_STATE: ViewState = {
  q: '',
  period: '365',
  from: null,
  to: null,
  checked: null,
  reconciled: null,
  with_note: false,
  sort: 'date',
  direction: 'desc',
  scope: 'all',
}

/** Erlaubte Zeitraeume in fester Reihenfolge (F-SUC-04). */
const PERIODS: readonly TransactionPeriod[] = [
  '30',
  '90',
  '365',
  'current_year',
  'previous_year',
  'all',
  'custom',
]

/** Erlaubte Sortierfelder (F-SUC-05). */
const SORTS: readonly SearchSort[] = ['date', 'amount', 'counterparty']

/** Erlaubte Sortierrichtungen (F-SUC-05). */
const DIRECTIONS: readonly SortDirection[] = ['asc', 'desc']

/** Erlaubte Suchbereiche (F-SUC-03). */
const SCOPES: readonly SearchScope[] = ['all', 'account', 'group']

/** Liefert `raw`, wenn es in `allowed` enthalten ist, sonst `fallback`. */
function pickOption<T extends string>(allowed: readonly T[], raw: string | null, fallback: T): T {
  return raw !== null && (allowed as readonly string[]).includes(raw) ? (raw as T) : fallback
}

/** Liest einen Wahrheitswert: nur `true`/`false` sind erlaubt, sonst `null`. */
function parseBoolean(raw: string | null): boolean | null {
  if (raw === 'true') {
    return true
  }
  if (raw === 'false') {
    return false
  }
  return null
}

/** Liest ein ISO-Datum (`JJJJ-MM-TT`); alles andere wird zu `null`. */
function parseDate(raw: string | null): string | null {
  if (raw === null || raw === '') {
    return null
  }
  return /^\d{4}-\d{2}-\d{2}$/.test(raw) ? raw : null
}

/**
 * Zerlegt die URL-Query in den Ansichtszustand (reine Funktion).
 *
 * Unbekannte Werte (fremde Zeitraeume, Bereiche, Sortierfelder) fallen auf den
 * jeweiligen Standard zurueck; ein ungueltiges Datum wird zu `null`.
 */
export function parseViewState(search: URLSearchParams): ViewState {
  return {
    q: search.get('q') ?? '',
    period: pickOption(PERIODS, search.get('period'), DEFAULT_VIEW_STATE.period),
    from: parseDate(search.get('from')),
    to: parseDate(search.get('to')),
    checked: parseBoolean(search.get('checked')),
    reconciled: parseBoolean(search.get('reconciled')),
    with_note: search.get('with_note') === 'true',
    sort: pickOption(SORTS, search.get('sort'), DEFAULT_VIEW_STATE.sort),
    direction: pickOption(DIRECTIONS, search.get('direction'), DEFAULT_VIEW_STATE.direction),
    scope: pickOption(SCOPES, search.get('scope'), DEFAULT_VIEW_STATE.scope),
  }
}

/**
 * Serialisiert den Ansichtszustand zur URL-Query (reine Funktion).
 *
 * Standardwerte werden weggelassen, damit die URL kurz bleibt und ein
 * Standardzustand ohne Parameter auskommt. Die Reihenfolge der Parameter ist
 * fest, die Ausgabe damit stabil.
 */
export function serializeViewState(state: ViewState): string {
  const params = new URLSearchParams()
  if (state.q !== '') {
    params.set('q', state.q)
  }
  if (state.period !== DEFAULT_VIEW_STATE.period) {
    params.set('period', state.period)
  }
  if (state.from !== null) {
    params.set('from', state.from)
  }
  if (state.to !== null) {
    params.set('to', state.to)
  }
  if (state.checked !== null) {
    params.set('checked', String(state.checked))
  }
  if (state.reconciled !== null) {
    params.set('reconciled', String(state.reconciled))
  }
  if (state.with_note) {
    params.set('with_note', 'true')
  }
  if (state.sort !== DEFAULT_VIEW_STATE.sort) {
    params.set('sort', state.sort)
  }
  if (state.direction !== DEFAULT_VIEW_STATE.direction) {
    params.set('direction', state.direction)
  }
  if (state.scope !== DEFAULT_VIEW_STATE.scope) {
    params.set('scope', state.scope)
  }
  return params.toString()
}

/** Ansichtszustand samt Schreibfunktionen (F-SUC-01/04/07, F-ABS-04). */
export interface ViewParams {
  /** Aktueller Zustand aus der URL. */
  state: ViewState
  /** Suchtext schreiben; nutzt `replace` (kein Verlaufseintrag je Tastendruck). */
  setQuery: (q: string) => void
  /** Zeitraum setzen (neuer Verlaufseintrag). */
  setPeriod: (period: TransactionPeriod) => void
  /** Von-Datum setzen (neuer Verlaufseintrag). */
  setFrom: (from: string | null) => void
  /** Bis-Datum setzen (neuer Verlaufseintrag). */
  setTo: (to: string | null) => void
  /** Abstimmungsfilter setzen (neuer Verlaufseintrag). */
  setChecked: (value: boolean | null) => void
  /** Kennzeichenfilter setzen (neuer Verlaufseintrag). */
  setReconciled: (value: boolean | null) => void
  /** "Nur mit Notiz" setzen (neuer Verlaufseintrag). */
  setWithNote: (value: boolean) => void
  /** Sortierfeld setzen (neuer Verlaufseintrag). */
  setSort: (sort: SearchSort) => void
  /** Sortierrichtung setzen (neuer Verlaufseintrag). */
  setDirection: (direction: SortDirection) => void
  /** Suchbereich setzen (neuer Verlaufseintrag). */
  setScope: (scope: SearchScope) => void
  /** Alle Filter auf den Standard zuruecksetzen; der Suchtext bleibt erhalten. */
  resetFilters: () => void
}

/**
 * Bindet den Ansichtszustand an die URL (F-SUC-01..07, F-ABS-04, F-EXP-02).
 *
 * Liest die Parameter ueber `useSearchParams`; `setQuery` schreibt mit
 * `replace`, alle Filterwechsel als neuer Verlaufseintrag (F-MOB-05).
 */
export function useViewParams(): ViewParams {
  const [searchParams, setSearchParams] = useSearchParams()
  const state = useMemo(() => parseViewState(searchParams), [searchParams])

  const write = useCallback(
    (next: ViewState, replace: boolean) => {
      setSearchParams(new URLSearchParams(serializeViewState(next)), { replace })
    },
    [setSearchParams],
  )

  const update = useCallback(
    (patch: Partial<ViewState>, replace: boolean) => {
      write({ ...state, ...patch }, replace)
    },
    [state, write],
  )

  const setQuery = useCallback((q: string) => update({ q }, true), [update])
  const setPeriod = useCallback((period: TransactionPeriod) => update({ period }, false), [update])
  const setFrom = useCallback((from: string | null) => update({ from }, false), [update])
  const setTo = useCallback((to: string | null) => update({ to }, false), [update])
  const setChecked = useCallback((checked: boolean | null) => update({ checked }, false), [update])
  const setReconciled = useCallback(
    (reconciled: boolean | null) => update({ reconciled }, false),
    [update],
  )
  const setWithNote = useCallback((with_note: boolean) => update({ with_note }, false), [update])
  const setSort = useCallback((sort: SearchSort) => update({ sort }, false), [update])
  const setDirection = useCallback(
    (direction: SortDirection) => update({ direction }, false),
    [update],
  )
  const setScope = useCallback((scope: SearchScope) => update({ scope }, false), [update])
  const resetFilters = useCallback(() => {
    update(
      {
        period: DEFAULT_VIEW_STATE.period,
        from: null,
        to: null,
        checked: null,
        reconciled: null,
        with_note: false,
        sort: DEFAULT_VIEW_STATE.sort,
        direction: DEFAULT_VIEW_STATE.direction,
        scope: DEFAULT_VIEW_STATE.scope,
      },
      false,
    )
  }, [update])

  return {
    state,
    setQuery,
    setPeriod,
    setFrom,
    setTo,
    setChecked,
    setReconciled,
    setWithNote,
    setSort,
    setDirection,
    setScope,
    resetFilters,
  }
}
