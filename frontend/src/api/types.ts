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

// ------------------------------------------------------------- Suche (F-SUC)

/** Bereich der Suche (F-SUC-03): alle Konten, ein Konto oder eine Gruppe. */
export type SearchScope = 'all' | 'account' | 'group'

/** Sortierfeld der Suche (F-SUC-05). */
export type SearchSort = 'date' | 'amount' | 'counterparty'

/** Sortierrichtung der Suche (F-SUC-05). */
export type SortDirection = 'asc' | 'desc'

/** Parameter von `GET /api/search` (F-SUC-01..07); Filter wie die Buchungsliste. */
export interface SearchParams extends PageParams {
  q?: string
  scope?: SearchScope
  account_id?: number
  group_id?: number
  period?: TransactionPeriod
  from?: string
  to?: string
  checked?: boolean
  reconciled?: boolean
  with_note?: boolean
  status?: string
  sort?: SearchSort
  direction?: SortDirection
}

/** Ein Suchtreffer mit den wesentlichen Buchungsfeldern (F-SUC-01, F-DET-01). */
export interface SearchItem {
  id: number
  account_id: number
  status: string
  booking_date: string
  value_date: string | null
  amount_cents: number
  currency: string
  counterparty: string | null
  counterparty_iban: string | null
  purpose: string | null
  note: string | null
  checked: boolean
  reconciled: boolean
  external_ref: string | null
  origin: string
  version: number
}

/** Antwort von `GET /api/search` mit Trefferzahl und Treffersumme (F-SUC-06). */
export interface SearchResponse {
  items: SearchItem[]
  next_cursor: string | null
  total_count: number
  total_cents: number
}

/**
 * Parameter von `GET /api/search/selection` (F-SEL-01): dieselben Filter wie die
 * Suche, aber ohne `sort`/`direction`/`cursor`, mit optionaler Obergrenze.
 */
export interface SelectionParams {
  q?: string
  scope?: SearchScope
  account_id?: number
  group_id?: number
  period?: TransactionPeriod
  from?: string
  to?: string
  checked?: boolean
  reconciled?: boolean
  with_note?: boolean
  status?: string
  limit?: number
}

/** Ein schlanker Auswahl-Eintrag: ID, Version, Betrag, Waehrung, Status (F-SEL-01). */
export interface SelectionItem {
  id: number
  version: number
  amount_cents: number
  currency: string
  status: string
}

/** Antwort von `GET /api/search/selection` (F-SEL-01, F-CON-02). */
export interface SelectionResponse {
  items: SelectionItem[]
  total_count: number
  total_cents: number
  truncated: boolean
}

// ------------------------------------------------------ Abstimmung (F-ABS-03)

/** Abstimmungsaggregat einer Waehrung (F-ABS-03). */
export interface ReconciliationTotals {
  currency: string
  opening_balance_cents: number
  reconciled_balance_cents: number
  unreconciled_count: number
  unreconciled_sum_cents: number
  balance_cents: number | null
  difference_cents: number | null
}

/** Abstimmungsuebersicht eines Kontos (F-ABS-03). */
export interface AccountReconciliation extends ReconciliationTotals {
  account_id: number
  opening_balance_derived: boolean
}

/** Abstimmungsuebersicht einer Gruppe mit getrennten Fremdwaehrungen (F-ABS-03). */
export interface GroupReconciliation extends ReconciliationTotals {
  group_id: number
  member_count: number
  foreign: ReconciliationTotals[]
}

// --------------------------------------------------- Batch-Aktionen (F-CON-03)

/** Ergebnis eines Batch-Eintrags (F-CON-03). */
export type BatchOutcome = 'geaendert' | 'unveraendert' | 'konflikt' | 'fehler'

/** Erlaubte Batch-Aktion auf eine Buchungsauswahl (F-ABS-02, F-SEL-03). */
export type BatchAction = 'checked' | 'reconciled' | 'note_set' | 'note_append'

/** Anfrage von `POST /api/transactions/batch` (F-CON-03, F-ABS-02). */
export interface TransactionBatchRequest {
  ids: number[]
  action: BatchAction
  value: boolean | string | null
  versions?: Record<number, number> | null
}

/** Ergebnis einer einzelnen Batch-Aktion (F-CON-03). */
export interface BatchItemResult {
  id: number
  outcome: BatchOutcome
  current: Record<string, unknown> | null
  message: string | null
}

/** Antwort von `POST /api/transactions/batch` (F-CON-03). */
export interface BatchResponse {
  results: BatchItemResult[]
}

// -------------------------------------------------------------- Export (F-EXP)

/** Ausgabeformat des Exports (F-EXP-01). */
export type ExportFormat = 'json' | 'md' | 'csv'

/** Bereich des Exports (F-EXP-02); `selection` ist eine explizite ID-Liste. */
export type ExportScope = 'all' | 'account' | 'group' | 'search' | 'selection'

/** Trennzeichen der CSV-Ausgabe (F-EXP-03). */
export type CsvDelimiter = ';' | ',' | '\t'

/** Dezimalformat der CSV-Ausgabe (F-EXP-03). */
export type CsvDecimalSeparator = 'comma' | 'point'

/** Datumsformat der CSV-Ausgabe (F-EXP-03). */
export type CsvDateFormat = 'TT.MM.JJJJ' | 'JJJJ-MM-TT'

/** Kodierung der CSV-Ausgabe (F-EXP-03). */
export type CsvEncoding = 'utf-8' | 'utf-8-sig' | 'cp1252'

/** CSV-Optionen eines Exports bzw. Profils (F-EXP-03). */
export interface CsvOptions {
  delimiter?: CsvDelimiter
  decimal_separator?: CsvDecimalSeparator
  date_format?: CsvDateFormat
  encoding?: CsvEncoding
  columns?: string[]
  guard_formulas?: boolean
}

/** Anfragekoerper von `POST /api/export` (F-EXP-01..03, F-EXP-02). */
export interface ExportRequest {
  format?: ExportFormat
  scope?: ExportScope
  account_id?: number
  group_id?: number
  q?: string
  period?: TransactionPeriod
  from?: string
  to?: string
  checked?: boolean | null
  reconciled?: boolean | null
  with_note?: boolean
  status?: string
  sort?: SearchSort
  direction?: SortDirection
  transaction_ids?: number[]
  profile_id?: number
  csv?: CsvOptions | null
}

/** Gespeichertes CSV-Exportprofil (F-EXP-03). */
export interface ExportProfile {
  id: number
  name: string
  is_default: boolean
  options: Record<string, unknown>
  columns: string[]
  version: number
}

/** Antwort von `GET /api/export-profiles` (F-EXP-03). */
export interface ExportProfileListResponse {
  items: ExportProfile[]
  next_cursor: string | null
}

/** Anlage eines Exportprofils (F-EXP-03). */
export interface ExportProfileCreateRequest {
  name: string
  options?: Record<string, unknown> | null
  columns?: string[] | null
  is_default?: boolean
}

/** Aenderung eines Exportprofils mit Versionspruefung (F-EXP-03, F-CON-02). */
export interface ExportProfileUpdateRequest {
  version: number
  name?: string
  options?: Record<string, unknown> | null
  columns?: string[] | null
  is_default?: boolean
}

// -------------------------------------------------------------- Import (F-IMP)

/** Manuelle Korrekturwerte der CSV-Erkennung (F-IMP-02). */
export interface ImportFormatOptions {
  encoding?: string
  delimiter?: string
  decimal_separator?: string
  date_format?: string
  has_header?: boolean
  skip_rows?: number
}

/** Erkannter bzw. korrigierter CSV-Formatvorschlag (F-IMP-02). */
export interface CsvSuggestion {
  encoding: string
  delimiter: string
  decimal_separator: string
  date_format: string | null
  has_header: boolean
  skip_rows: number
}

/** Antwort von `POST /api/import/detect` samt Upload-Token (F-IMP-01/02/04). */
export interface ImportDetection {
  kind: string
  token: string
  csv: CsvSuggestion | null
}

/** Gemeinsame Felder von Vorschau und Ausfuehrung eines Datei-Imports (F-IMP-03). */
export interface ImportSourceRequest {
  token: string
  account_id: number
  kind?: string | null
  mapping?: Record<string, unknown> | null
  template_id?: number
  format?: ImportFormatOptions | null
  status_field?: string
}

/** Anfrage von `POST /api/import/preview` (F-IMP-06). */
export type ImportPreviewRequest = ImportSourceRequest

/** Anfrage von `POST /api/import/execute` mit Wiederherstellung (F-IMP-07). */
export interface ImportExecuteRequest extends ImportSourceRequest {
  restore_flags_for_existing?: boolean
}

/** Eine klassifizierte Zeile der Import-Vorschau (F-IMP-06). */
export interface ImportPreviewRow {
  row_no: number
  status: string
  fingerprint: string
  booking_date: string
  value_date: string | null
  amount_cents: number
  currency: string
  counterparty: string | null
  counterparty_iban: string | null
  purpose: string | null
}

/** Anzahl je Vorschau-Status (F-IMP-06). */
export interface ImportPreviewSummary {
  neu: number
  vorhanden: number
  verdachtsdublette: number
}

/** Antwort von `POST /api/import/preview` (F-IMP-06). */
export interface ImportPreviewResponse {
  account_id: number
  kind: string
  summary: ImportPreviewSummary
  rows: ImportPreviewRow[]
}

/** Einzelner Fehler eines Import-Laufs (F-SYN-05, F-IMP-06). */
export interface ImportRunError {
  id: number
  row_no: number | null
  code: string
  message: string
}

/** Ein Sync- oder Datei-Lauf mit Zaehlern und Fehlerzeilen (F-SYN-07, F-IMP-06). */
export interface ImportRun {
  id: number
  account_id: number
  kind: string
  status: string
  started_at: string
  finished_at: string | null
  new_count: number
  skipped_count: number
  suspected_count: number
  failed_count: number
  message: string | null
  errors: ImportRunError[]
}

/** Antwort von `GET /api/import-runs` (F-SYN-07). */
export interface ImportRunListResponse {
  items: ImportRun[]
  next_cursor: string | null
}

/** Parameter der Lauf- und Sync-Protokolle (`?account_id=`, `?kind=`, F-SYN-07). */
export interface ImportRunListParams extends PageParams {
  account_id?: number
  kind?: string
}

/** Gespeicherte Import-Vorlage (F-IMP-05). */
export interface ImportTemplate {
  id: number
  name: string
  kind: string
  account_id: number | null
  mapping: Record<string, unknown>
  delimiter: string | null
  encoding: string | null
  date_format: string | null
  decimal_separator: string | null
  pre_filter: string | null
  version: number
}

/** Antwort von `GET /api/import-templates` (F-IMP-05). */
export interface ImportTemplateListResponse {
  items: ImportTemplate[]
  next_cursor: string | null
}

/** Parameter der Vorlagenliste (`?account_id=`, F-IMP-05). */
export interface ImportTemplateListParams extends PageParams {
  account_id?: number
}

/** Anlage einer Import-Vorlage (F-IMP-05). */
export interface ImportTemplateCreateRequest {
  name: string
  kind: string
  mapping: Record<string, unknown>
  account_id?: number | null
  delimiter?: string | null
  encoding?: string | null
  date_format?: string | null
  decimal_separator?: string | null
}

/** Aenderung einer Import-Vorlage mit Versionspruefung (F-IMP-05, F-CON-02). */
export interface ImportTemplateUpdateRequest {
  version: number
  name?: string
  kind?: string
  mapping?: Record<string, unknown>
  account_id?: number | null
  delimiter?: string | null
  encoding?: string | null
  date_format?: string | null
  decimal_separator?: string | null
}

// -------------------------------------------------------------- Sync (F-SYN)

/** Ein Konto des Zugangs im Anlage-Assistenten (F-KTO-05a). */
export interface DiscoveredAccount {
  iban: string | null
  bic: string | null
  account_number: string | null
  name: string | null
  account_type: string | null
  already_exists: boolean
}

/** Ein von der Bank angebotenes TAN-Verfahren (F-KTO-05a). */
export interface TanMethod {
  code: string
  name: string
}

/** Ergebnis des Kontenabrufs im Assistenten (F-KTO-05a). */
export interface Discovery {
  bank_name: string | null
  accounts: DiscoveredAccount[]
  tan_methods: TanMethod[]
}

/** Ergebnis eines Kontos innerhalb eines Sync-Laufs (F-SYN-07). */
export interface SyncAccountResult {
  account_id: number
  status: string
  import_run_id: number
  attempts: number
  message: string | null
}

/** Zustand eines Sync-Jobs samt offener TAN-Challenge (F-SYN-04/07). */
export interface SyncJob {
  job_id: string
  bank_access_id: number
  status: string
  account_ids: number[]
  account_results: SyncAccountResult[]
  challenge: string | null
  tan_kind: string | null
  approval_polls: number
  message: string | null
  started_at: string
  discovery: Discovery | null
}

/** Anfrage von `POST /api/sync` bzw. `POST /api/accounts/{id}/sync` (F-SYN-01/02). */
export interface SyncStartRequest {
  bank_access_id?: number
  account_ids?: number[] | null
  pin?: string
}

/** Antwort von `POST /api/sync` mit den gestarteten Jobs (F-SYN-11). */
export interface SyncStartResponse {
  jobs: SyncJob[]
}

// ------------------------------------------------------- Bankzugaenge (F-SYN)

/** Anlage eines Bankzugangs (F-KTO-05a). */
export interface BankAccessCreateRequest {
  blz: string
  login_name: string
  store_pin: boolean
  tan_method?: string | null
}

/** Wahl des TAN-Verfahrens mit Versionspruefung (F-KTO-05a, F-CON-02). */
export interface BankAccessUpdateRequest {
  version: number
  tan_method?: string | null
}

/** Eintrag der lesenden Bankzugangsliste ohne Geheimnisse (F-SYN-01/08). */
export interface BankAccess {
  id: number
  name: string
  bank_id: number
  bank_name: string
  blz: string
  store_pin: boolean
  has_stored_pin: boolean
  account_ids: number[]
  version: number
}

/** Antwort von `GET /api/bank-accesses` (F-SYN-01/08). */
export interface BankAccessListResponse {
  items: BankAccess[]
  next_cursor: string | null
}

/** Ein neu angelegtes FinTS-Konto mit voller und maskierter IBAN (F-KTO-01). */
export interface CreatedAccount {
  id: number
  name: string
  iban: string | null
  iban_masked: string | null
  currency: string
  account_type: string | null
  source: string
  version: number
}

/** Ergebnis der Konto-Anlage im Assistenten (F-KTO-05a). */
export interface AccountsCreateResponse {
  created: CreatedAccount[]
  skipped: string[]
}

// ------------------------------------------------------ SSE-Ereignisse (F-UI-07)

/** Ereignistypen von `GET /api/events` (Nutzlast nur Typ und IDs, F-CON-04). */
export type SseEventType =
  | 'transaction.changed'
  | 'account.changed'
  | 'group.changed'
  | 'account.deleted'
  | 'duplicate.changed'
  | 'import.finished'
  | 'bank_error.changed'
  | 'status.changed'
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
