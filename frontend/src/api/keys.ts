/**
 * Zentrale Query-Keys je Ressource (F-UI-04).
 *
 * Jede Ressource hat einen Wurzel-Schluessel (`root`); Detail- und Listenkeys
 * beginnen damit. Damit kann die SSE-Anbindung (F-UI-07, T-126) mit
 * `queryClient.invalidateQueries({ queryKey: queryKeys.accounts.root })` alle
 * Abfragen einer Ressource auf einmal neu laden. Die Keys sind bewusst
 * zusammengesetzte, serialisierbare Arrays (TanStack-Query-Konvention).
 */

import type {
  AccountListParams,
  PageParams,
  StandingOrderHorizon,
  TransactionListParams,
} from './types'

export const queryKeys = {
  /** App-Info (Version, Entwicklungsmodus, Kontenvorhandensein, F-UI-05). */
  appInfo: () => ['app-info'] as const,

  accounts: {
    /** Wurzel fuer die Invalidierung aller Kontoabfragen. */
    root: ['accounts'] as const,
    list: (params?: AccountListParams) => ['accounts', 'list', params ?? {}] as const,
    detail: (accountId: number) => ['accounts', 'detail', accountId] as const,
  },

  groups: {
    /** Wurzel fuer die Invalidierung aller Gruppenabfragen. */
    root: ['groups'] as const,
    list: (params?: PageParams) => ['groups', 'list', params ?? {}] as const,
    detail: (groupId: number) => ['groups', 'detail', groupId] as const,
  },

  transactions: {
    /** Wurzel fuer die Invalidierung aller Buchungsabfragen. */
    root: ['transactions'] as const,
    account: (accountId: number, params?: TransactionListParams) =>
      ['transactions', 'account', accountId, params ?? {}] as const,
    group: (groupId: number, params?: TransactionListParams) =>
      ['transactions', 'group', groupId, params ?? {}] as const,
    detail: (transactionId: number) => ['transactions', 'detail', transactionId] as const,
  },

  standingOrders: {
    /** Wurzel fuer die Invalidierung aller Auftragsabfragen. */
    root: ['standing-orders'] as const,
    account: (accountId: number, horizon: StandingOrderHorizon) =>
      ['standing-orders', 'account', accountId, horizon] as const,
    list: (params?: PageParams) => ['standing-orders', 'list', params ?? {}] as const,
  },
} as const
