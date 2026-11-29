/**
 * Fokus- und Trefferflaechen-Hilfen der Basiskomponenten (F-DES-06, F-MOB-02).
 *
 * Nur Design-Tokens aus `frontend/src/styles/tokens.css` (F-DES-09): Der
 * Fokusring nutzt `--color-accent`, die Trefferflaeche das 4-px-Abstandsraster
 * (`size-12` = 3rem = 48 px, F-MOB-02). Keine Literalfarben oder -masse.
 */

/** Sichtbarer Fokusrahmen fuer Tastaturbedienung (F-DES-06). */
export const focusRing =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-background'

/**
 * Erweitert im Touch-Modus (F-MOB-01) die Trefferflaeche unsichtbar auf
 * 48 x 48 px (F-MOB-02), ohne das sichtbare Element zu vergroessern. Das
 * Element muss positioniert werden koennen; ein `overflow-hidden` am Vorfahren
 * wuerde die Erweiterung abschneiden.
 */
export const touchHitArea =
  "touch:relative touch:after:absolute touch:after:left-1/2 touch:after:top-1/2 touch:after:size-12 touch:after:-translate-x-1/2 touch:after:-translate-y-1/2 touch:after:content-['']"

/** Verbindet nicht-leere Klassennamen zu einer Zeichenkette. */
export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(' ')
}
