import SetupPlaceholder from '../../routes/SetupPlaceholder'

/**
 * FinTS-Anlage-Assistent unter `/einrichten/fints` (F-KTO-05a, T-174).
 *
 * Einschubdatei: zeigt bis zur Umsetzung den Platzhalter der Einrichtungsrouten
 * (kein toter Schalter der Startseiten-Aktion F-UI-05). Die Schritte fuer Bank,
 * Zugangsdaten, TAN-Verfahren und Kontenauswahl folgen mit T-174.
 */
export function FintsWizard() {
  return <SetupPlaceholder title="Bankkonto per FinTS verbinden" />
}
