/**
 * Einschub fuer den Leerzustand "Konto/Gruppe ohne Buchungen" (F-UI-06, T-136).
 *
 * In T-129 bewusst leer: die Liste bindet die Komponente bei 0 Buchungen ein,
 * ohne den spaeteren Leerzustand (Text, Schaltflaechen) vorwegzunehmen. T-136
 * fuellt diese Komponente.
 */
export function EmptyTransactions(): null {
  return null
}
