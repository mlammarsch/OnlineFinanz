/**
 * Provider der gemeinsamen Buchungsauswahl (F-SEL-01/02, F-CON-02, F-DET-02).
 *
 * Montiert in `app/router.tsx` (Shell) ueber alle drei Bereiche, damit auch der
 * Detailbereich (`routes/DetailPane.tsx`, F-DET-02) die Auswahl liest. Der
 * Provider leitet Bereich (`scope`) und die Betriebsart (Tagesliste oder flache
 * Trefferliste) selbst aus Route und Ansichtszustand ab. Er haelt die Auswahl
 * (`features/selection/selectionModel.ts`) und
 * loest "Alle" ueber `GET /api/search/selection` mit exakt denselben Filtern wie
 * die aktuelle Liste auf (F-SEL-01). Er leert die Auswahl, sobald Konto, Gruppe
 * oder ein Filter wechselt - eine Auswahl gilt nie ueber eine andere Liste
 * hinweg (eine Buchung der vorigen Liste koennte sonst unbemerkt mitwirken).
 *
 * Der Server begrenzt die Aufloesung auf `api_max_batch_size`; meldet er
 * `truncated`, zeigt die Leiste den Hinweis "Auswahl auf n Buchungen begrenzt"
 * (F-SEL-01). Die Auswahl traegt je Eintrag die Version fuer die spaeteren
 * Batch-Aktionen mit Versionspruefung (F-CON-02).
 */

import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { useLocation, useParams } from 'react-router'

import { apiGet, ApiError } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { SelectionResponse } from '../../api/types'
import { useViewParams } from '../view/useViewParams'
import type { TransactionScope } from '../transactions/useTransactionList'
import {
  EMPTY_SELECTION,
  entriesFromItems,
  selectionParamsFromView,
  summarizeSelection,
  toggleEntry,
  type SelectionEntries,
  type SelectableRow,
} from './selectionModel'
import { SelectionContext, type SelectionValue } from './useSelection'

/** Wandelt einen Routenparameter in eine positive Konto-/Gruppen-ID (oder `null`). */
function toPositiveId(raw: string | undefined): number | null {
  if (raw === undefined) {
    return null
  }
  const value = Number(raw)
  return Number.isInteger(value) && value >= 1 ? value : null
}

/** Auswahl samt dem Filterstand, zu dem sie gehoert (F-SEL-01). */
interface SelectionState {
  /** Der Filterstand (`JSON.stringify` der Auswahl-Parameter). */
  key: string
  entries: SelectionEntries
  truncated: boolean
  error: string | null
}

export interface SelectionProviderProps {
  children: ReactNode
}

export function SelectionProvider({ children }: SelectionProviderProps) {
  const queryClient = useQueryClient()
  const { state } = useViewParams()
  const { accountId, groupId } = useParams()
  const location = useLocation()

  const ids = useMemo(
    () => ({ accountId: toPositiveId(accountId), groupId: toPositiveId(groupId) }),
    [accountId, groupId],
  )

  // Bereich der Tagesliste aus der Route (Konten und Gruppen teilen sich die
  // Liste, F-BUC-05); `null` ohne Routen-ID (etwa auf der Suchroute).
  const scope = useMemo<TransactionScope | null>(() => {
    const rawId = accountId ?? groupId
    if (rawId === undefined) {
      return null
    }
    const id = Number(rawId)
    if (!Number.isInteger(id) || id < 1) {
      return null
    }
    return { kind: accountId !== undefined ? 'account' : 'group', id }
  }, [accountId, groupId])

  // Die flache Trefferliste ist sichtbar auf der Suchroute sowie bei gesetztem
  // Suchbegriff oder abweichender Sortierung (Entscheidung in `TransactionsPane`,
  // F-SUC-01/03/05).
  const flatList =
    location.pathname === '/suche' ||
    state.q.trim() !== '' ||
    state.sort !== 'date' ||
    state.direction !== 'desc'

  const params = useMemo(
    () => selectionParamsFromView(state, ids, flatList ? 'flat' : 'list', scope),
    [state, ids, flatList, scope],
  )

  // Der Filterstand schluesselt die Auswahl: wechselt er, faellt die Auswahl
  // auf leer zurueck (F-SEL-01). Die Ableitung passiert beim Rendern, damit kein
  // setState im Effect noetig ist (React-Empfehlung "State anpassen bei Prop-Wechsel").
  const selectionKey = JSON.stringify(params)
  const [stored, setStored] = useState<SelectionState>(() => ({
    key: selectionKey,
    entries: EMPTY_SELECTION,
    truncated: false,
    error: null,
  }))
  const [isSelectingAll, setIsSelectingAll] = useState(false)

  const active = useMemo<SelectionState>(
    () =>
      stored.key === selectionKey
        ? stored
        : { key: selectionKey, entries: EMPTY_SELECTION, truncated: false, error: null },
    [stored, selectionKey],
  )

  const toggle = useCallback(
    (row: SelectableRow, selected: boolean) => {
      setStored((previous) => {
        const base =
          previous.key === selectionKey
            ? previous
            : { key: selectionKey, entries: EMPTY_SELECTION, truncated: false, error: null }
        return { ...base, entries: toggleEntry(base.entries, row, selected) }
      })
    },
    [selectionKey],
  )

  const clear = useCallback(() => {
    setStored({ key: selectionKey, entries: EMPTY_SELECTION, truncated: false, error: null })
  }, [selectionKey])

  const selectAll = useCallback(() => {
    const key = selectionKey
    setIsSelectingAll(true)
    setStored((previous) => ({
      key,
      entries: previous.key === key ? previous.entries : EMPTY_SELECTION,
      truncated: previous.key === key ? previous.truncated : false,
      error: null,
    }))
    queryClient
      .fetchQuery({
        queryKey: queryKeys.search.selection(params),
        queryFn: ({ signal }) =>
          apiGet<SelectionResponse>('/api/search/selection', { query: { ...params }, signal }),
      })
      .then((result) => {
        // Ein verspaetetes Ergebnis einer alten Liste darf die neue nicht fuellen.
        setStored((previous) =>
          previous.key === key
            ? { ...previous, entries: entriesFromItems(result.items), truncated: result.truncated }
            : previous,
        )
      })
      .catch((cause: unknown) => {
        setStored((previous) =>
          previous.key === key
            ? {
                ...previous,
                error:
                  cause instanceof ApiError
                    ? cause.message
                    : 'Die Auswahl konnte nicht geladen werden.',
              }
            : previous,
        )
      })
      .finally(() => setIsSelectingAll(false))
  }, [queryClient, params, selectionKey])

  const isSelected = useCallback((id: number) => active.entries.has(id), [active.entries])
  const summary = useMemo(() => summarizeSelection(active.entries), [active.entries])

  const value = useMemo<SelectionValue>(
    () => ({
      entries: active.entries,
      count: active.entries.size,
      summary,
      isSelected,
      toggle,
      selectAll,
      clear,
      isSelectingAll,
      truncated: active.truncated,
      error: active.error,
    }),
    [active, summary, isSelected, toggle, selectAll, clear, isSelectingAll],
  )

  return <SelectionContext.Provider value={value}>{children}</SelectionContext.Provider>
}
