/**
 * Reine Rechenregeln der Buchungsauswahl (F-SEL-01, F-CON-02).
 *
 * Die Auswahl wird als Abbildung `id -> {version, amountCents, currency, status}`
 * gefuehrt. Gespeichert wird je Buchung nur das, was die Auswahlleiste und die
 * spaeteren Batch-Aktionen (T-154, F-SEL-03) brauchen: die Version fuer die
 * Versionspruefung (F-CON-02), Betrag und Waehrung fuer die Summe (F-SEL-01) und
 * der Status fuer die Anzeige. Es gibt keinen zweiten Buchungsbestand im
 * Frontend - die Zeilen selbst liefern diese Felder.
 *
 * Alle Funktionen hier sind rein (gleiche Eingabe -> gleiche Ausgabe),
 * unabhaengig von React und in `selectionModel.test.ts` geprueft.
 */

import type { SearchScope, SelectionItem, SelectionParams } from '../../api/types'
import { effectiveScope, type SearchScopeIds } from '../search/useSearch'
import type { TransactionScope } from '../transactions/useTransactionList'
import type { ViewState } from '../view/useViewParams'

/** Die schlanken Felder einer auswaehlbaren Buchung (F-SEL-01). */
export interface SelectableRow {
  id: number
  version: number
  amount_cents: number
  currency: string
  status: string
}

/** Ein Auswahl-Eintrag ohne ID (der Schluessel der Abbildung ist die ID). */
export interface SelectedEntry {
  version: number
  /** Betrag in Cent (Vorzeichen wie die Buchung, F-DES-05). */
  amountCents: number
  currency: string
  status: string
}

/** Die Auswahl als unveraenderliche Abbildung `id -> Eintrag` (F-SEL-01). */
export type SelectionEntries = ReadonlyMap<number, SelectedEntry>

/** Summe einer Waehrung (F-SEL-01: Fremdwaehrung getrennt). */
export interface CurrencyTotal {
  currency: string
  amountCents: number
}

/** Zusammenfassung der Auswahl fuer die Leiste (F-SEL-01). */
export interface SelectionSummary {
  /** Zahl der ausgewaehlten Buchungen. */
  count: number
  /** Summe in der Hauptwaehrung (haeufigste Waehrung); `null` ohne Auswahl. */
  total: CurrencyTotal | null
  /** Weitere Waehrungen der Auswahl, aufsteigend nach Waehrungscode. */
  foreign: CurrencyTotal[]
}

/** Die leere Auswahl (Ausgangswert und Ergebnis des Leerens). */
export const EMPTY_SELECTION: SelectionEntries = new Map<number, SelectedEntry>()

/** Uebersetzt eine Zeile (Buchungsliste oder Suchtreffer) in einen Eintrag. */
export function entryFromRow(row: SelectableRow): SelectedEntry {
  return {
    version: row.version,
    amountCents: row.amount_cents,
    currency: row.currency,
    status: row.status,
  }
}

/** Uebersetzt einen Auswahl-Eintrag der API in einen Eintrag der Abbildung. */
export function entryFromItem(item: SelectionItem): SelectedEntry {
  return {
    version: item.version,
    amountCents: item.amount_cents,
    currency: item.currency,
    status: item.status,
  }
}

/**
 * Setzt oder entfernt eine Buchung (reine Funktion).
 *
 * Liefert immer eine **neue** Abbildung (unveraenderlicher Zustand, React-tauglich);
 * bei unveraenderter Auswahl gibt die Funktion die Eingabe unveraendert zurueck.
 */
export function toggleEntry(
  entries: SelectionEntries,
  row: SelectableRow,
  selected: boolean,
): SelectionEntries {
  const has = entries.has(row.id)
  if (selected === has) {
    return entries
  }
  const next = new Map(entries)
  if (selected) {
    next.set(row.id, entryFromRow(row))
  } else {
    next.delete(row.id)
  }
  return next
}

/** Baut die Auswahl vollstaendig aus den Eintraegen von `GET /api/search/selection`. */
export function entriesFromItems(items: readonly SelectionItem[]): SelectionEntries {
  const next = new Map<number, SelectedEntry>()
  for (const item of items) {
    next.set(item.id, entryFromItem(item))
  }
  return next
}

/** Die Groesse der Auswahl. */
export function selectionCount(entries: SelectionEntries): number {
  return entries.size
}

/**
 * Summiert die Auswahl, getrennt nach Waehrung (F-SEL-01).
 *
 * Hauptwaehrung ist die haeufigste Waehrung der Auswahl (bei Gleichstand die
 * zuerst hinzugefuegte); alle anderen Waehrungen stehen getrennt in `foreign`,
 * damit ein Konto mit Fremdwaehrung keine falsche Gesamtsumme erzeugt. Die
 * Reihenfolge von `foreign` ist stabil (nach Waehrungscode), damit Anzeige und
 * Tests deterministisch bleiben.
 */
export function summarizeSelection(entries: SelectionEntries): SelectionSummary {
  const perCurrency = new Map<string, { count: number; amountCents: number }>()
  for (const entry of entries.values()) {
    const current = perCurrency.get(entry.currency)
    if (current === undefined) {
      perCurrency.set(entry.currency, { count: 1, amountCents: entry.amountCents })
    } else {
      current.count += 1
      current.amountCents += entry.amountCents
    }
  }

  let baseCurrency: string | null = null
  let baseCount = -1
  for (const [currency, totals] of perCurrency) {
    if (totals.count > baseCount) {
      baseCurrency = currency
      baseCount = totals.count
    }
  }

  const foreign: CurrencyTotal[] = []
  for (const [currency, totals] of perCurrency) {
    if (currency !== baseCurrency) {
      foreign.push({ currency, amountCents: totals.amountCents })
    }
  }
  foreign.sort((left, right) => left.currency.localeCompare(right.currency))

  const total =
    baseCurrency === null
      ? null
      : { currency: baseCurrency, amountCents: perCurrency.get(baseCurrency)?.amountCents ?? 0 }

  return { count: entries.size, total, foreign }
}

/** Betriebsart der aktuell sichtbaren Liste (F-SEL-01 "aktuelle Liste bzw. Suchtreffer"). */
export type SelectionListMode = 'flat' | 'list'

/**
 * Uebersetzt den Ansichtszustand in die Parameter von `GET /api/search/selection`
 * (F-SEL-01, F-CON-02). Reine Funktion.
 *
 * "Alle" bezieht sich auf die aktuelle Liste: die flache Trefferliste folgt dem
 * gewaehlten Bereich (`scope` aus der URL, F-SUC-03), die Tagesliste ist immer
 * an ihre Route gebunden (`account`/`group`). Die uebrigen Filter (Zeitraum,
 * `q`, abgestimmt, geprueft, nur mit Notiz, F-SUC-01/04/07, F-ABS-04) werden
 * unveraendert uebernommen, damit die Aufloesung exakt dieselbe Menge trifft wie
 * die Liste (`limit` setzt der Server auf `api_max_batch_size`).
 */
export function selectionParamsFromView(
  state: ViewState,
  ids: SearchScopeIds,
  mode: SelectionListMode,
  listScope: TransactionScope | null,
): SelectionParams {
  let scope: SearchScope
  let accountId: number | null = null
  let groupId: number | null = null

  if (mode === 'list' && listScope !== null) {
    scope = listScope.kind
    if (listScope.kind === 'account') {
      accountId = listScope.id
    } else {
      groupId = listScope.id
    }
  } else {
    scope = effectiveScope(state, ids)
    if (scope === 'account') {
      accountId = ids.accountId
    }
    if (scope === 'group') {
      groupId = ids.groupId
    }
  }

  const params: SelectionParams = { scope, period: state.period }
  if (accountId !== null) {
    params.account_id = accountId
  }
  if (groupId !== null) {
    params.group_id = groupId
  }
  if (state.q !== '') {
    params.q = state.q
  }
  if (state.from !== null) {
    params.from = state.from
  }
  if (state.to !== null) {
    params.to = state.to
  }
  if (state.checked !== null) {
    params.checked = state.checked
  }
  if (state.reconciled !== null) {
    params.reconciled = state.reconciled
  }
  if (state.with_note) {
    params.with_note = true
  }
  return params
}
