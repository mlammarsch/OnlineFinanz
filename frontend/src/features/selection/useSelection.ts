/**
 * Zugriff auf die gemeinsame Buchungsauswahl (F-SEL-01, F-DET-02).
 *
 * Die Auswahl liegt in einem React-Kontext, damit Kontrollkaestchen in der
 * Tagesliste (`TransactionRow`) und in der Trefferliste (`SearchRow`) sowie die
 * Auswahlleiste auf denselben Zustand zugreifen. Der Provider montiert
 * `routes/TransactionsPane.tsx`; ausserhalb wirft `useSelection`, damit ein
 * fehlender Provider nicht still zu einer wirkungslosen Checkbox fuehrt.
 */

import { createContext, useContext } from 'react'

import type { SelectionEntries, SelectionSummary, SelectableRow } from './selectionModel'

/** Wert des Auswahl-Kontexts (Zustand und Schreibfunktionen, F-SEL-01). */
export interface SelectionValue {
  /** Die Auswahl als Abbildung `id -> {version, amountCents, currency, status}`. */
  entries: SelectionEntries
  /** Zahl der ausgewaehlten Buchungen. */
  count: number
  /** Summe (Hauptwaehrung und getrennte Fremdwaehrungen). */
  summary: SelectionSummary
  /** Ob die Buchung mit dieser ID ausgewaehlt ist. */
  isSelected: (id: number) => boolean
  /** Setzt oder entfernt eine Buchung (Setz-Semantik, F-CON-01). */
  toggle: (row: SelectableRow, selected: boolean) => void
  /** "Alle": loest die aktuelle Liste bzw. die Suchtreffer ueber die API auf (F-SEL-01). */
  selectAll: () => void
  /** Leert die Auswahl (Schliessen-Symbol, F-SEL-01). */
  clear: () => void
  /** True, solange "Alle" laedt. */
  isSelectingAll: boolean
  /** True, wenn der Server mehr Treffer hat als geliefert (F-SEL-01: Hinweis). */
  truncated: boolean
  /** Fehlermeldung von "Alle", sonst `null`. */
  error: string | null
}

/** Kontext der Buchungsauswahl; `null` ausserhalb von `SelectionProvider`. */
export const SelectionContext = createContext<SelectionValue | null>(null)

/**
 * Liest die gemeinsame Auswahl (F-SEL-01).
 *
 * @throws Error, wenn kein `SelectionProvider` darueber liegt.
 */
export function useSelection(): SelectionValue {
  const value = useContext(SelectionContext)
  if (value === null) {
    throw new Error('useSelection muss innerhalb von SelectionProvider verwendet werden.')
  }
  return value
}
