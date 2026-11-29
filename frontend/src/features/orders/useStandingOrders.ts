/**
 * Abfrage des Auftragsbestands eines Kontos (F-AUF-01, F-AUF-04).
 *
 * Kapselt `GET /api/accounts/{id}/standing-orders` mit dem gewaehlten
 * Vorschauzeitraum. Der Zeitraum steckt im Query-Key (`queryKeys.standingOrders`),
 * daher laedt ein Wechsel 30/60/90 neu (F-AUF-01); SSE-Ereignisse (F-UI-07)
 * invalidieren dieselbe Wurzel und aktualisieren den Bereich nach einem Sync
 * (F-AUF-04).
 *
 * Es gibt nur Lesen: Auftraege werden in der Oberflaeche nie geaendert oder
 * geloescht (F-AUF-03), deshalb kennt dieses Modul keine Mutation.
 */

import { useQuery } from '@tanstack/react-query'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { AccountStandingOrders, StandingOrder, StandingOrderHorizon } from '../../api/types'

/** Abfrage des Auftragsbereichs eines Kontos (F-AUF-01). */
export function useStandingOrders(accountId: number, horizon: StandingOrderHorizon) {
  return useQuery({
    queryKey: queryKeys.standingOrders.account(accountId, horizon),
    queryFn: ({ signal }) =>
      apiGet<AccountStandingOrders>(`/api/accounts/${accountId}/standing-orders`, {
        query: { horizon_days: horizon },
        signal,
      }),
    enabled: Number.isInteger(accountId) && accountId >= 1,
  })
}

/** Sucht einen Auftrag in einem geladenen Bereich (F-AUF-03). */
export function findOrder(
  state: AccountStandingOrders | undefined,
  orderId: number,
): StandingOrder | undefined {
  return state?.orders.find((order) => order.id === orderId)
}
