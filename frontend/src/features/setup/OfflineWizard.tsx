import SetupPlaceholder from '../../routes/SetupPlaceholder'

/**
 * Offline-Konto-Assistent unter `/einrichten/offline` (F-KTO-05b, T-172).
 *
 * Einschubdatei: zeigt bis zur Umsetzung den Platzhalter der Einrichtungsrouten
 * (kein toter Schalter der Startseiten-Aktion F-UI-05). Die Anlage des Kontos
 * und der Uebergang in den Import folgen mit T-172.
 */
export function OfflineWizard() {
  return <SetupPlaceholder title="Offline-Konto anlegen und Datei importieren" />
}
