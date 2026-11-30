/**
 * Schritt "Vorschau" des Import-Assistenten (T-155 Einschub, F-IMP-06/07).
 *
 * Platzhalter: Die Vorschau je Zeile (neu / vorhanden / Verdachtsdublette) samt
 * Import und Protokoll folgt mit T-158 (F-IMP-06/07). Der Schritt erscheint
 * auch beim eigenen JSON-Format (F-IMP-04), dann ohne vorherige Zuordnung.
 */

export function StepPreview() {
  return (
    <p data-testid="import-step-preview" className="text-body text-text-secondary">
      Die Vorschau je Zeile und der Import folgen mit einem spaeteren Schritt (T-158).
    </p>
  )
}

export default StepPreview
