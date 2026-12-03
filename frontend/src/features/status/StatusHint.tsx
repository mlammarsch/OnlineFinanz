/**
 * Hinweis in der Kopfzeile der Shell bei offenen Fehlern (F-UI-08, T-177).
 *
 * Einschubdatei fuer den Kopfzeilen-Slot: rendert bis zur Umsetzung `null`;
 * solange keine unquittierten Fehler vorliegen, bleibt der Slot leer. Der
 * Hinweis und die Verbindung zur Statusseite folgen mit T-177 (verschwindet nach
 * Quittierung in allen Sitzungen ueber `status.changed`).
 */
export function StatusHint() {
  return null
}
