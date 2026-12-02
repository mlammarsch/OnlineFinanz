/**
 * Registry der Eintraege im "..."-Menue der Listen-Toolbar (T-147).
 *
 * Die Toolbar zeigt ihr Menue-Symbol "..." als `ToolbarMenu`, das die
 * Eintragsliste als Prop erhaelt. Welche Eintraege es gibt, steckt diese
 * Registry zusammen: die Toolbar selbst traegt hier keine Fachzeile, sondern nur
 * die Naht. Die Export- und Import-Eintraege liefern T-152/T-155 in eigenen
 * Dateien und ergaenzen hier je eine Zeile (Dateischnitt des M6-Plans); T-151
 * (Sync) kommt ebenso hinzu.
 *
 * Der Hook `useToolbarMenuEntries` ist der bewusste Erweiterungspunkt: spaetere
 * Tasks koennen in seinem Rumpf Eintraege mit Navigation (`to`) oder eigener
 * Aktion (`onSelect`) liefern und dabei selbst Hooks (z. B. `useNavigate`)
 * verwenden, ohne dass die Toolbar angefasst werden muss.
 */

import { Download, RefreshCw, Upload, type LucideIcon } from 'lucide-react'
import { useLocation, useParams } from 'react-router'

import { openExportDialog } from '../export/ExportDialog'
import { openImportWizard } from '../import/ImportWizard'
import { useStartAccountSync } from '../sync/useSyncJobs'
import { useViewParams } from '../view/useViewParams'

/** Ein Eintrag des "..."-Menues (Dateischnitt des M6-Plans). */
export interface ToolbarMenuEntry {
  /** Stabiler Schluessel (React-Key). */
  id: string
  /** Sichtbare deutsche Beschriftung. */
  label: string
  /** Optionales Lucide-Symbol (F-DES-07). */
  icon?: LucideIcon
  /** Zielroute; ein Klick navigiert dorthin. */
  to?: string
  /** Eigene Aktion (z. B. Dialog oeffnen); laeuft nach der Navigation. */
  onSelect?: () => void
}

/** Liest eine positive ganzzahlige Routen-ID; sonst `null`. */
function routeId(raw: string | undefined): number | null {
  if (raw === undefined) {
    return null
  }
  const value = Number(raw)
  return Number.isInteger(value) && value >= 1 ? value : null
}

/**
 * Liefert die Eintraege des "..."-Menues.
 *
 * T-151 ergaenzt den Einzel-Sync des geoeffneten Kontos (F-SYN-02): auf einer
 * Kontoroute erscheint "Jetzt synchronisieren". T-152 ergaenzt "Exportieren"
 * (F-EXP-01) in jeder Ansicht; der Dialog liest Umfang, Zeitraum und Filter aus
 * der aktuellen Ansicht. Import (T-155) kommt als weitere Zeile hinzu.
 */
export function useToolbarMenuEntries(): ToolbarMenuEntry[] {
  const { accountId, groupId } = useParams()
  const location = useLocation()
  const { state } = useViewParams()
  const startSync = useStartAccountSync()

  const accountNumber = routeId(accountId)
  const groupNumber = routeId(groupId)

  const entries: ToolbarMenuEntry[] = []
  if (accountNumber !== null) {
    entries.push({
      id: 'sync-account',
      label: 'Jetzt synchronisieren',
      icon: RefreshCw,
      onSelect: () => {
        void startSync(accountNumber)
      },
    })
    // Datei-Import nur in der Kontoansicht (F-IMP-01, Dateischnitt T-155).
    entries.push({
      id: 'import',
      label: 'Datei importieren',
      icon: Upload,
      onSelect: () => openImportWizard({ accountId: accountNumber }),
    })
  }

  const searchView =
    location.pathname === '/suche' ||
    (accountNumber === null &&
      groupNumber === null &&
      (state.q.trim() !== '' || state.sort !== 'date' || state.direction !== 'desc'))
  entries.push({
    id: 'export',
    label: 'Exportieren',
    icon: Download,
    onSelect: () =>
      openExportDialog({
        view: state,
        route: { accountId: accountNumber, groupId: groupNumber, searchView },
      }),
  })

  return entries
}
