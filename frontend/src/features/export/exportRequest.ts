/**
 * Anfragekoerper des Exports (F-EXP-01/02, F-CON-02).
 *
 * Reine Funktionen ohne DOM: Sie uebersetzen die aktuelle Ansicht
 * (`features/view/useViewParams.ts`, T-145) und den Routenbezug in den
 * Koerper von `POST /api/export`. Der Umfang (F-EXP-01) folgt der aktuell
 * sichtbaren Liste: ein Konto, eine Gruppe, die freien Suchtreffer oder - ohne
 * Bezug - alle Konten. Eine explizite Auswahl (T-154) erzwingt den Umfang
 * `selection` mit den uebergebenen `transaction_ids`.
 *
 * `buildExportRequest` wird von `useExport` (Dialog) und von T-154
 * (Auswahl-Export) genutzt; die reinen Funktionen sind in `exportRequest.test.ts`
 * geprueft. Es werden keine Farben, Radien oder Abstaende beruehrt (F-DES-09).
 */

import type { CsvOptions, ExportFormat, ExportRequest, ExportScope } from '../../api/types'
import type { ViewState } from '../view/useViewParams'

/** Routenbezug der aktuellen Ansicht fuer den Export (F-EXP-02). */
export interface ExportRouteContext {
  /** ID des aktuellen Kontos aus der Route; `null` ohne Kontobezug. */
  accountId: number | null
  /** ID der aktuellen Gruppe aus der Route; `null` ohne Gruppenbezug. */
  groupId: number | null
  /** True, wenn die flache Suchtrefferliste sichtbar ist (`/suche` oder Suche/Sortierung). */
  searchView: boolean
}

/**
 * Bestimmt den Export-Umfang aus dem Routenbezug (reine Funktion, F-EXP-01).
 *
 * Ein `forced`-Wert hat Vorrang (z. B. `selection` aus T-154). Sonst gilt:
 * Konto -> `account`, Gruppe -> `group`, sichtbare Suchtreffer -> `search`,
 * ohne Bezug -> `all`. Gleiche Eingabe -> gleiche Ausgabe.
 */
export function exportScopeFor(context: ExportRouteContext, forced?: ExportScope): ExportScope {
  if (forced !== undefined) {
    return forced
  }
  if (context.accountId !== null) {
    return 'account'
  }
  if (context.groupId !== null) {
    return 'group'
  }
  return context.searchView ? 'search' : 'all'
}

/** Eingaben zum Bau des Export-Anfragekoerpers (F-EXP-01/02). */
export interface ExportRequestInput {
  /** Ansichtszustand aus der URL (F-EXP-02). */
  view: ViewState
  /** Routenbezug der aktuellen Ansicht. */
  route: ExportRouteContext
  /** Ausgabeformat (F-EXP-01). */
  format: ExportFormat
  /** Erzwungener Umfang (z. B. `selection`); sonst aus der Route. */
  scope?: ExportScope
  /** Explizite Buchungs-IDs fuer `scope=selection` (T-154). */
  transactionIds?: number[]
  /** Gewaehltes CSV-Profil (F-EXP-03). */
  profileId?: number
  /** CSV-Optionen; beim Umfang CSV gesetzt. */
  csv?: CsvOptions | null
}

/**
 * Baut den Anfragekoerper von `POST /api/export` (reine Funktion).
 *
 * Zeitraum und Filter der Ansicht gelten immer (F-EXP-02); ein leerer Suchtext
 * entfaellt. Bei `account`/`group` kommt die jeweilige ID hinzu, bei
 * `selection` die ID-Liste. Das CSV-Profil und die CSV-Optionen werden nur
 * mitgegeben, wenn sie gesetzt sind.
 */
export function buildExportRequest(input: ExportRequestInput): ExportRequest {
  const scope = exportScopeFor(input.route, input.scope)
  const { view } = input
  const request: ExportRequest = {
    format: input.format,
    scope,
    period: view.period,
    sort: view.sort,
    direction: view.direction,
    checked: view.checked,
    reconciled: view.reconciled,
    with_note: view.with_note,
  }

  const query = view.q.trim()
  if (query !== '') {
    request.q = query
  }
  if (view.from !== null) {
    request.from = view.from
  }
  if (view.to !== null) {
    request.to = view.to
  }
  if (scope === 'account' && input.route.accountId !== null) {
    request.account_id = input.route.accountId
  }
  if (scope === 'group' && input.route.groupId !== null) {
    request.group_id = input.route.groupId
  }
  if (scope === 'selection') {
    request.transaction_ids = [...(input.transactionIds ?? [])]
  }
  if (input.profileId !== undefined) {
    request.profile_id = input.profileId
  }
  if (input.csv !== undefined && input.csv !== null) {
    request.csv = input.csv
  }
  return request
}
