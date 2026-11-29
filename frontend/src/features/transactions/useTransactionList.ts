/**
 * Abfrage der Buchungsliste eines Kontos oder einer Gruppe (F-BUC-01..03, F-UI-04).
 *
 * Die Liste nimmt einen Bereich `{kind: "account" | "group", id}` (F-BUC-05:
 * dieselbe Liste fuer Konten und Gruppen). Geladen wird nur die **erste Seite**
 * (F-MCP-11, Keyset-Cursor); Nachladen und virtuelles Scrollen folgen mit T-131.
 *
 * In M5 gibt es noch keinen Zeitraum-Filter (M6); die Liste zeigt deshalb den
 * gesamten Bestand (`period=all`). Der Standardzeitraum der Suche waere 365 Tage
 * und wuerde aeltere Buchungen ausblenden, bevor der Nutzer den Filter bedienen
 * kann.
 *
 * Die Abfrage haengt am zentralen Query-Key (`api/keys.ts`), damit SSE-Ereignisse
 * (F-UI-07, T-126) dieselbe Ressource invalidieren koennen.
 */

import { useQuery } from '@tanstack/react-query'

import { apiGet } from '../../api/client'
import { queryKeys } from '../../api/keys'
import type { TransactionListParams, TransactionListResponse } from '../../api/types'

/** Bereich der Buchungsliste: ein Konto oder eine Gruppe (F-BUC-05). */
export interface TransactionScope {
  kind: 'account' | 'group'
  id: number
}

/** Anzeige-Parameter der Liste in M5 (kein Filter, gesamter Bestand). */
const M5_LIST_PARAMS: TransactionListParams = { period: 'all' }

/** Baut den API-Pfad der Buchungsliste fuer den Bereich (F-BUC-01/05). */
function transactionListPath(scope: TransactionScope): string {
  return scope.kind === 'account'
    ? `/api/accounts/${scope.id}/transactions`
    : `/api/groups/${scope.id}/transactions`
}

/**
 * Laedt die erste Seite der Buchungsliste (F-BUC-01..06).
 *
 * `scope === null` deaktiviert die Abfrage (z. B. auf der Startseite ohne
 * gewaehltes Konto) - der Aufruf bleibt ueber alle Renderdurchlaeufe derselbe.
 */
export function useTransactionList(scope: TransactionScope | null) {
  const queryKey =
    scope === null
      ? queryKeys.transactions.root
      : scope.kind === 'account'
        ? queryKeys.transactions.account(scope.id, M5_LIST_PARAMS)
        : queryKeys.transactions.group(scope.id, M5_LIST_PARAMS)

  return useQuery({
    queryKey,
    queryFn: (): Promise<TransactionListResponse> => {
      if (scope === null) {
        throw new Error('Kein Bereich fuer die Buchungsliste gewaehlt.')
      }
      return apiGet<TransactionListResponse>(transactionListPath(scope), { query: { ...M5_LIST_PARAMS } })
    },
    enabled: scope !== null,
  })
}
