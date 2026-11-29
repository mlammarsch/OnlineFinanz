/**
 * Beispielhafte reine TS-Funktion fuer den Vitest-Grundtest (T-116).
 *
 * Vitest prueft in diesem Projekt reine Funktionen (z. B. Formatierung,
 * Zuordnung von Ereignissen) ohne DOM-Umgebung.
 */
export function add(left: number, right: number): number {
  return left + right
}
