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

  /** Fehler-Mapping "Einstellungen -> Bankfehler" (F-SYN-09, T-176). */
  bankErrors: {
    /** Wurzel fuer die Invalidierung aller Bankfehler-Abfragen (F-SYN-09). */
    root: ['bank-errors'] as const,
    list: (params?: PageParams) => ['bank-errors', 'list', params ?? {}] as const,
    detail: (bankErrorId: number) => ['bank-errors', 'detail', bankErrorId] as const,
  },

  /** Statusseite: letzte Laeufe, offene Fehler, Sitzungen (F-UI-08, T-177). */
  status: {
    /** Wurzel fuer die Invalidierung der Statusabfrage (F-UI-08). */
    root: ['status'] as const,
    current: () => ['status', 'current'] as const,
  },

  /** Aktive Sitzungen in den Einstellungen (F-CON-06, T-177). */
  sessions: {
    /** Wurzel fuer die Invalidierung der Sitzungsliste (F-CON-06). */
    root: ['sessions'] as const,
    list: () => ['sessions', 'list'] as const,
  },

  /** Bank-Stammdaten "Einstellungen -> Banken" (F-KTO-08, T-175). */
  banks: {
    /** Wurzel fuer die Invalidierung aller Bank-Abfragen (F-KTO-08). */
    root: ['banks'] as const,
    list: (params?: PageParams) => ['banks', 'list', params ?? {}] as const,
    detail: (bankId: number) => ['banks', 'detail', bankId] as const,
  },

  /** Verdachtsdubletten eines Kontos (F-DUP-03, T-180). */
  duplicates: {
    /** Wurzel fuer die Invalidierung aller Dublettenabfragen (F-DUP-03). */
    root: ['duplicates'] as const,
    account: (accountId: number) => ['duplicates', 'account', accountId] as const,
  },

  /** Kontouebergreifende Auftrags-Uebersicht (F-AUF-06, T-179). */
  ordersOverview: {
    /** Wurzel fuer die Invalidierung der Auftrags-Uebersicht (F-AUF-06). */
    root: ['orders-overview'] as const,
    list: (months?: number) => ['orders-overview', 'list', months ?? 12] as const,
  },

  /** Archivierte Konten "Archiv" (F-KTO-06/07, T-171). */
  archivedAccounts: {
    /** Wurzel fuer die Invalidierung der Archivansicht (F-KTO-07). */
    root: ['archived-accounts'] as const,
    list: (params?: PageParams) => ['archived-accounts', 'list', params ?? {}] as const,
  },
} as const
