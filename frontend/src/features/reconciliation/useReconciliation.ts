/**
 * Abfrage der Abstimmungsuebersicht eines Kontos oder einer Gruppe (F-ABS-03).
 *
 * Kapselt `GET /api/accounts/{id}/reconciliation` bzw.
 * `GET /api/groups/{id}/reconciliation`. Die Abfrage haengt am zentralen
 * Query-Key aus `api/keys.ts` (`queryKeys.reconciliation`, T-145), damit die
 * SSE-Anbindung (F-UI-07, T-126) dieselbe Ressource invalidiert: sobald eine
 * Buchung abgestimmt wird, ein Konto seinen Saldo aendert oder ein Sync/Import
 * neue Buchungen bringt, laedt der Kopf ohne Neuladen neu.
 *
 * Es gibt nur Lesen: die Abstimmung selbst setzt der Nutzer je Buchung
 * (F-ABS-02); dieser Baustein zeigt nur die Kennzahlen.
 */

import { useQuery } from '@tanstack/react-query'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { AccountReconciliation, GroupReconciliation, ReconciliationTotals } from '../../api/types'
import type { TransactionScope } from '../transactions/useTransactionList'

/** Abstimmungsuebersicht einer Waehrung (Konto oder Gruppe, F-ABS-03). */
export type ReconciliationData = AccountReconciliation | GroupReconciliation

/** Deutsche Benennung der nicht abgestimmten Buchungen (F-ABS-03). */
export function unreconciledLabel(count: number): string {
  return count === 1 ? '1 Buchung' : `${count} Buchungen`
}

/** Die getrennt ausgewiesenen Fremdwaehrungen einer Gruppe (F-ABS-03, F-KTO-02). */
export function foreignTotals(data: ReconciliationData): ReconciliationTotals[] {
  return 'foreign' in data ? data.foreign : []
}

/** Baut den API-Pfad der Abstimmungsuebersicht fuer den Bereich (F-ABS-03). */
export function reconciliationPath(scope: TransactionScope): string {
  return scope.kind === 'account'
    ? `/api/accounts/${scope.id}/reconciliation`
    : `/api/groups/${scope.id}/reconciliation`
}

/** Query-Key der Abstimmungsuebersicht je Bereich (F-ABS-03, F-UI-07). */
export function reconciliationQueryKey(scope: TransactionScope) {
  return scope.kind === 'account'
    ? queryKeys.reconciliation.account(scope.id)
    : queryKeys.reconciliation.group(scope.id)
}

/**
 * Laedt die Abstimmungsuebersicht des Bereichs (F-ABS-03).
 *
 * Ein ungueltiger Bereich (keine positive ganzzahlige ID) deaktiviert die
 * Abfrage, damit kein sinnloser Aufruf entsteht.
 */
export function useReconciliation(scope: TransactionScope) {
  return useQuery({
    queryKey: reconciliationQueryKey(scope),
    queryFn: ({ signal }) => apiGet<ReconciliationData>(reconciliationPath(scope), { signal }),
    enabled: Number.isInteger(scope.id) && scope.id >= 1,
  })
}
