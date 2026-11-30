/**
 * Schritt "Zuordnung" des Import-Assistenten (T-155 Einschub, F-IMP-03).
 *
 * Platzhalter: Die Zuordnung Quellfeld -> Buchungsfeld samt Vorlagen folgt mit
 * T-156 (F-IMP-03/05). Der Schritt erscheint nur bei CSV und fremdem JSON; das
 * eigene JSON-Format ueberspringt ihn (F-IMP-04, siehe
 * {@link ./wizardModel.ts}).
 */

export function StepMapping() {
  return (
    <p data-testid="import-step-mapping" className="text-body text-text-secondary">
      Die Zuordnung der Spalten zu den Buchungsfeldern folgt mit einem spaeteren Schritt (T-156).
    </p>
  )
}

export default StepMapping
