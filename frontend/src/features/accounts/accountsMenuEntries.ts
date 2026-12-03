import { Settings } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { createElement } from 'react'

import type { AdaptiveMenuItem } from '../../components/ui/AdaptiveMenu'

/**
 * Registry der Kontenmenues (Muster `features/toolbar/menuEntries.ts`, T-167).
 *
 * Ein Eintrag traegt entweder ein Navigationsziel (`to`) oder eine Aktion
 * (`onSelect`). Die Menue-Komponenten der Karten und des Kontenkopfes lesen die
 * Eintraege aus den Registries und rendern nur dann einen Ausloeser, wenn die
 * Liste Eintraege hat - so entsteht keine tote Schaltflaeche. Neue fachliche
 * Eintraege kommen je Aufgabe in genau einer Zeile hinzu (T-168/T-171/T-172/
 * T-179/T-180).
 */
export interface MenuEntry {
  /** Stabiler Schluessel des Eintrags. */
  id: string
  /** Sichtbare Beschriftung. */
  label: string
  /** Symbol (Lucide, F-DES-07). */
  icon?: LucideIcon
  /** Navigationsziel; wird beim Auswaehlen ueber den Router geoeffnet. */
  to?: string
  /** Aktion ohne Navigation. */
  onSelect?: () => void
  /** Gesperrter Eintrag. */
  disabled?: boolean
  /** Warnende Einfaerbung, z. B. fuer "Loeschen" (F-DES-05). */
  tone?: 'default' | 'danger'
}

/**
 * Eintraege des Menues im Kontenkopf (F-UI-01, T-167).
 *
 * Erster Eintrag ist "Einstellungen" (T-167). Weitere Aufgaben ergaenzen hier
 * genau eine Zeile: "Konto anlegen" (T-172), "Auftraege" (T-179), "Archiv"
 * (T-171). Ein Trigger erscheint nur, wenn diese Liste Eintraege hat (keine
 * tote Schaltflaeche).
 */
export function useAccountsMenuEntries(): MenuEntry[] {
  return [{ id: 'settings', label: 'Einstellungen', icon: Settings, to: '/einstellungen' }]
}

/** Bildet Registry-Eintraege auf Eintraege des adaptiven Menues ab (F-MOB-06/09). */
export function toAdaptiveMenuItems(
  entries: MenuEntry[],
  navigate: (to: string) => void,
): AdaptiveMenuItem[] {
  return entries.map((entry) => ({
    label: entry.label,
    icon:
      entry.icon === undefined
        ? undefined
        : createElement(entry.icon, { 'aria-hidden': true, className: 'size-4' }),
    disabled: entry.disabled,
    tone: entry.tone,
    onSelect: () => {
      if (entry.to !== undefined) {
        navigate(entry.to)
      }
      entry.onSelect?.()
    },
  }))
}
