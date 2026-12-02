/**
 * Buchungsbereich: loest den Routenparameter zu einem Bereich auf, bindet die
 * Listen-Toolbar ein und waehlt zwischen Tagesliste und flacher Trefferliste
 * (F-BUC-01..05, F-SUC-01..07, F-UI-01).
 *
 * Die Liste selbst liegt in `features/transactions/`; sie nimmt einen Bereich
 * `{kind, id}` (Konten und Gruppen teilen sich die Liste, F-BUC-05). Der
 * Ansichtszustand (Suchbegriff, Zeitraum, Filter, Sortierung) liegt in der URL
 * (`features/view/useViewParams.ts`, F-EXP-02).
 *
 * Entscheidung (siehe `decisions.md`): Ist ein Suchbegriff gesetzt oder weicht
 * die Sortierung vom Standard (`date desc`) ab, zeigt der Bereich die flache
 * Trefferliste (`features/search/SearchResults.tsx`, `GET /api/search`); die
 * Route `/suche` zeigt sie fuer alle Konten (F-SUC-03). Sonst bleibt die
 * Tagesliste mit Filtern stehen (die Listen-API kennt keine Sortierung).
 */

import { useMemo } from 'react'
import { useLocation, useParams } from 'react-router'

import { useIsTouch } from '../components/ui/hooks/useIsTouch'
import { SearchResults } from '../features/search/SearchResults'
import { SelectionBar } from '../features/selection/SelectionBar'
import { ListToolbar } from '../features/toolbar/ListToolbar'
import { TransactionList } from '../features/transactions/TransactionList'
import { type TransactionScope } from '../features/transactions/useTransactionList'
import { useViewParams } from '../features/view/useViewParams'

/** Route der konto- und gruppenuebergreifenden Suche (F-SUC-03). */
const SEARCH_ROUTE = '/suche'

export default function TransactionsPane() {
  const { accountId, groupId } = useParams()
  const location = useLocation()
  const { state } = useViewParams()
  const isTouch = useIsTouch()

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

  const onSearchRoute = location.pathname === SEARCH_ROUTE
  const flatList =
    onSearchRoute || state.q.trim() !== '' || state.sort !== 'date' || state.direction !== 'desc'

  return (
    <div data-testid="transactions-pane" className="flex h-full min-h-0 flex-col">
      <ListToolbar />
      {/* Desktop: Leiste dauerhaft ueber der Liste. Touch: unter der Liste am
          unteren Rand (F-SEL-02, F-MOB-12) - als eigenes Flex-Element verdeckt
          sie dort keinen Listeneintrag. */}
      {isTouch ? null : <SelectionBar />}
      <div className="flex min-h-0 flex-1 flex-col">
        {flatList ? (
          <SearchResults />
        ) : scope !== null ? (
          <TransactionList scope={scope} showAccountName={scope.kind === 'group'} />
        ) : null}
      </div>
      {isTouch ? <SelectionBar /> : null}
    </div>
  )
}
