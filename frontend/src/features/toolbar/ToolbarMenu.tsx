/**
 * "..."-Menue der Listen-Toolbar (T-147, F-EXP-01, F-IMP-01).
 *
 * Das Menue erhaelt seine Eintragsliste als Prop (Dateischnitt des M6-Plans);
 * die Eintraege steckt die Registry `menuEntries.ts` zusammen, die T-151/T-152/
 * T-155 je um eine Zeile erweitern. Auf dem Desktop erscheint ein
 * Radix-Dropdown, im Touch-Modus (`pointer: coarse`) ein Bottom-Sheet
 * (F-MOB-06); der Ausloeser ist immer sichtbar (F-MOB-09). Solange die Registry
 * leer ist, bleibt der Ausloeser deaktiviert - so gibt es keine tote
 * Schaltflaeche, ohne Export/Import vorwegzunehmen.
 */

import { MoreHorizontal } from 'lucide-react'
import { useNavigate } from 'react-router'

import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { IconButton } from '../../components/ui/IconButton'
import type { ToolbarMenuEntry } from './menuEntries'

export interface ToolbarMenuProps {
  /** Eintraege des Menues (Registry, siehe `menuEntries.ts`). */
  entries: ToolbarMenuEntry[]
}

export function ToolbarMenu({ entries }: ToolbarMenuProps) {
  const navigate = useNavigate()
  const items = entries.map((entry) => ({
    label: entry.label,
    icon: entry.icon === undefined ? undefined : <entry.icon aria-hidden="true" className="size-4" />,
    onSelect: () => {
      if (entry.to !== undefined) {
        navigate(entry.to)
      }
      entry.onSelect?.()
    },
  }))

  return (
    <AdaptiveMenu
      label="Weitere Aktionen"
      sheetTitle="Weitere Aktionen"
      trigger={
        <IconButton label="Weitere Aktionen" data-testid="toolbar-menu" disabled={entries.length === 0}>
          <MoreHorizontal aria-hidden="true" className="size-5" />
        </IconButton>
      }
      items={items}
    />
  )
}
