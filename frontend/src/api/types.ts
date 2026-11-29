/**
 * Handgeschriebene API-Typen fuer die in M5 genutzten Routen (F-UI-04).
 *
 * Bewusst nur die Routen, die das Grundlayout liest - app-info, Konten,
 * Gruppen, Buchungsliste (Konto und Gruppe), Einzelbuchung samt Kennzeichen/
 * Notiz, Auftraege mit Vorschau (F-AUF-01) und die SSE-Ereignisse (F-UI-07).
 * Es gibt keinen Generator und keine Vollstaendigkeit ueber alle Routen: die
 * API waechst in M6/M7 weiter, die Typen wachsen mit.
 *
 * Konventionen: Geldbetraege sind ganzzahlige Cent (`*_cents`), Datumsangaben
 * sind ISO-Zeichenketten (`YYYY-MM-DD`), Zeitstempel sind ISO-8601 in UTC;
 * die Anzeige formatiert `frontend/src/lib/format.ts` (Europe/Berlin).
 */

// ------------------------------------------------------------------ app-info

/** Antwort von `GET /api/app-info`, ohne Geheimnisse (F-UI-05). */
export interface AppInfo {
  version: string
  dev_mode: boolean
  has_accounts: boolean
}

// --------------------------------------------------------------------- Seiten

/** Gemeinsame Seitenparameter der Listenrouten (SPEC F-MCP-11). */
export interface PageParams {
  limit?: number
  cursor?: string | null
}

/** Umschlag jeder Listenantwort (SPEC F-MCP-11). */
export interface Page<T> {
  items: T[]
  next_cursor: string | null
}

// -------------------------------------------------------------------- Konten

/** Summe einer Nicht-Buchwaehrung, getrennt ausgewiesen (F-KTO-02). */
export interface ForeignTotal {
  currency: string
  amount_cents: number
  account_ids: number[]
}

/** Ein Konto in der Zusammensetzung des Gesamtsaldos (F-KTO-02). */
export interface TotalEntry {
  id: number
  name: string
  currency: string
  amount_cents: number | null
}

/** Gesamtsaldo samt Zusammensetzung (F-KTO-02). */
export interface AccountTotal {
  currency: string
  amount_cents: number
  included: TotalEntry[]
  excluded: TotalEntry[]
  foreign: ForeignTotal[]
}

/** Eintrag der Kontenliste (F-KTO-01). `iban` ist voll, ohne Leerzeichen. */
export interface AccountSummary {
  id: number
  name: string
  account_type: string | null
  iban: string | null
  iban_masked: string | null
  currency: string
  balance_cents: number | null
  balance_at: string | null
  last_sync_at: string | null
  source: string
  group_id: number | null
  include_in_total: boolean
  has_icon: boolean
  icon_url: string | null
  version: number
}

/** Antwort von `GET /api/accounts` (F-KTO-01/02, F-MCP-11). */
export interface AccountListResponse {
  items: AccountSummary[]
  total: AccountTotal
  next_cursor: string | null
}

/** Parameter der Kontenliste; `archived` trennt Archiv und Bestand (F-KTO-06). */
export interface AccountListParams extends PageParams {
  archived?: boolean
}

// ------------------------------------------------------------------- Gruppen

/** Mitglied einer Gruppe mit Icon-Verweis (F-KTO-03). */
export interface GroupMember {
  id: number
  has_icon: boolean
  icon_url: string | null
}

/** Gruppe mit Mitgliedern, Kontenzahl und Summe (F-KTO-03). */
export interface GroupView {
  id: number
  name: string
  sort_order: number
  version: number
  member_ids: number[]
  account_count: number
  currency: string
  amount_cents: number
  foreign: ForeignTotal[]
  members: GroupMember[]
}

/** Antwort von `GET /api/groups` (F-KTO-03, F-MCP-11). */
export interface GroupListResponse {
  items: GroupView[]
  next_cursor: string | null
}

// ------------------------------------------------------- Buchungsliste (F-BUC)

/** Eine Zeile der Buchungsliste (F-BUC-04). */
export interface TransactionRow {
  id: number
  account_id: number
  account_name: string
  status: string
  origin: string
  counterparty: string | null
  purpose: string | null
  amount_cents: number
  currency: string
  has_note: boolean
  checked: boolean
  reconciled: boolean
  version: number
}

/** Tagesgruppe mit Kopf und Zeilen (F-BUC-03). */
export interface TransactionDay {
  day: string
  sum_cents: number
  balance_end_cents: number
  transactions: TransactionRow[]
}

/** Bereich "Vorgemerkte Buchungen" (F-BUC-02). */
export interface PendingSection {
  items: TransactionRow[]
  sum_cents: number
  total_count: number
  balance_with_pending_cents: number
}

/** Kopf der Buchungsliste: Name, Icon-Verweis und Saldo (F-BUC-01). */
export interface TransactionListHead {
  scope: string
  id: number
  name: string
  currency: string
  balance_cents: number
  icon_url: string | null
  account_count: number
}

/** Antwort der Buchungsliste mit Keyset-Cursor (F-BUC-06, F-MCP-11). */
export interface TransactionListResponse {
  head: TransactionListHead
  pending: PendingSection | null
  days: TransactionDay[]
  next_cursor: string | null
}

/** Zeitraum der Buchungsliste (F-SUC-04); in M5 nur `365` voreingestellt. */
export type TransactionPeriod =
  | '30'
  | '90'
  | '365'
  | 'current_year'
  | 'previous_year'
  | 'all'
  | 'custom'

/** Parameter der Buchungsliste eines Kontos oder einer Gruppe (F-BUC-06). */
export interface TransactionListParams extends PageParams {
  q?: string
  period?: TransactionPeriod
  from?: string
  to?: string
  checked?: boolean
  reconciled?: boolean
  with_note?: boolean
}

// ------------------------------------------------------------ Einzelbuchung

/** Verweis auf den Import-Lauf einer Buchung (F-DET-01). */
export interface ImportRunRef {
  id: number
  kind: string
  status: string
  started_at: string
  finished_at: string | null
}

/** Alle Felder einer Einzelbuchung (F-DET-01). */
export interface TransactionDetail {
  id: number
  account_id: number
  account_name: string
  status: string
  origin: string
  counterparty: string | null
  counterparty_iban: string | null
  purpose: string | null
  amount_cents: number
  currency: string
  booking_date: string
  value_date: string | null
  note: string | null
  checked: boolean
  checked_at: string | null
  checked_origin: string | null
  reconciled: boolean
  reconciled_at: string | null
  reconciled_origin: string | null
  external_ref: string | null
  merged: boolean
  version: number
  import_run: ImportRunRef | null
}

/** Koerper zum Setzen eines Kennzeichens (F-CON-01/02). */
export interface FlagRequest {
  value: boolean
  version?: number
}

/** Koerper zum Ersetzen der Notiz; `version` ist Pflicht (F-CON-02). */
export interface NoteReplaceRequest {
  text: string | null
  version: number
}

/** Koerper zum Anhaengen an die Notiz ohne Version (F-CON-01). */
export interface NoteAppendRequest {
  text: string
}

// --------------------------------------------------------- Auftraege (F-AUF)

/** Vorschau der Ausfuehrungen im Zeitraum (F-AUF-01). */
export interface StandingOrderProjection {
  horizon_days: number
  sum_cents: number
  count: number
  expected_balance_cents: number
}

/** Ein Termin- oder Dauerauftrag als Anzeige (F-AUF-02). */
export interface StandingOrder {
  id: number
  kind: string
  counterparty: string | null
  counterparty_iban: string | null
  purpose: string | null
  amount_cents: number | null
  currency: string | null
  interval: string | null
  next_execution: string | null
  first_execution: string | null
  last_execution: string | null
  last_seen_at: string
}

/** Auftragsbereich eines Kontos (F-AUF-04/05); `projection` nur bei `available`. */
export interface AccountStandingOrders {
  account_id: number
  status: string
  fetched_at: string | null
  message: string | null
  orders: StandingOrder[]
  projection?: StandingOrderProjection | null
}

/** Antwort von `GET /api/standing-orders` (F-AUF-04, F-MCP-11). */
export interface StandingOrdersListResponse {
  items: AccountStandingOrders[]
  next_cursor: string | null
}

/** Vorschau-Zeitraum der Auftraege (F-AUF-01), reine Anzeige-Einstellung. */
export type StandingOrderHorizon = 30 | 60 | 90

// ------------------------------------------------------ SSE-Ereignisse (F-UI-07)

/** Ereignistypen von `GET /api/events` (Nutzlast nur Typ und IDs, F-CON-04). */
export type SseEventType =
  | 'transaction.changed'
  | 'account.changed'
  | 'group.changed'
  | 'account.deleted'
  | 'duplicate.changed'
  | 'import.finished'
  | 'sync.status'
  | 'sync.tan_required'
  | 'sync.tan_answered'
  | 'resync'

/** ID-Felder der Ereignisnutzlast; Werte sind IDs oder Status-Kennungen. */
export interface SseEventPayload {
  account?: number
  transaction?: number
  group?: number
  bank?: number
  bank_access?: number
  run?: number
  job?: number
  decision?: number
  keep?: number
  other?: number
  status?: string
  [key: string]: number | string | null | undefined
}

/** Ein entpacktes SSE-Ereignis samt fortlaufender ID (Last-Event-ID). */
export interface SseEvent {
  id: string
  type: SseEventType
  payload: SseEventPayload
}
