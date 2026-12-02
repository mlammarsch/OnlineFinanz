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
  ImportRunListParams,
  ImportTemplateListParams,
  PageParams,
  SearchParams,
  SelectionParams,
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
    /** Marker der Batch-Aktion; eine echte Aenderung invalidiert `transactions.root` (F-CON-03). */
    batch: ['transactions', 'batch'] as const,
  },

  standingOrders: {
    /** Wurzel fuer die Invalidierung aller Auftragsabfragen. */
    root: ['standing-orders'] as const,
    account: (accountId: number, horizon: StandingOrderHorizon) =>
      ['standing-orders', 'account', accountId, horizon] as const,
    list: (params?: PageParams) => ['standing-orders', 'list', params ?? {}] as const,
  },

  search: {
    /** Wurzel fuer die Invalidierung aller Suchabfragen (F-SUC-01..07). */
    root: ['search'] as const,
    list: (params?: SearchParams) => ['search', 'list', params ?? {}] as const,
    /** Auswahl-Aufloesung der gesamten gefilterten Liste (F-SEL-01). */
    selection: (params?: SelectionParams) => ['search', 'selection', params ?? {}] as const,
  },

  reconciliation: {
    /** Wurzel fuer die Invalidierung aller Abstimmungsuebersichten (F-ABS-03). */
    root: ['reconciliation'] as const,
    account: (accountId: number) => ['reconciliation', 'account', accountId] as const,
    group: (groupId: number) => ['reconciliation', 'group', groupId] as const,
  },

  exportProfiles: {
    /** Wurzel fuer die Invalidierung alter Exportprofil-Abfragen (F-EXP-03). */
    root: ['export-profiles'] as const,
    list: (params?: PageParams) => ['export-profiles', 'list', params ?? {}] as const,
    detail: (profileId: number) => ['export-profiles', 'detail', profileId] as const,
  },

  imports: {
    /** Wurzel fuer die Invalidierung aller Import-Abfragen (F-IMP, F-SYN-07). */
    root: ['imports'] as const,
    runs: (params?: ImportRunListParams) => ['imports', 'runs', params ?? {}] as const,
    templates: (params?: ImportTemplateListParams) => ['imports', 'templates', params ?? {}] as const,
    template: (templateId: number) => ['imports', 'template', templateId] as const,
  },

  sync: {
    /** Wurzel fuer die Invalidierung aller Sync-Abfragen (F-SYN-01..11). */
    root: ['sync'] as const,
    job: (jobId: string) => ['sync', 'job', jobId] as const,
    runs: (params?: ImportRunListParams) => ['sync', 'runs', params ?? {}] as const,
  },

  bankAccesses: {
    /** Wurzel fuer die Invalidierung aller Bankzugangs-Abfragen (F-SYN-01/08). */
    root: ['bank-accesses'] as const,
    list: (params?: PageParams) => ['bank-accesses', 'list', params ?? {}] as const,
  },
} as const
