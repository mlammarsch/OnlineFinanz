/**
 * Leere Einschubkomponente des Auftrags-Details (F-AUF-02, T-135).
 *
 * Der Bereich "Termin- und Dauerauftraege" mit Vorschau und Detail (F-AUF-01..03,
 * F-AUF-05) folgt mit T-135. Bis dahin rendert die Komponente bewusst nichts:
 * der Route-Zustand fuer Auftraege existiert noch nicht und in M5 wird nichts
 * aus T-135 vorweggenommen.
 */
export default function OrderDetail() {
  return null
}
