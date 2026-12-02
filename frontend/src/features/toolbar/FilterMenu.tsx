/**
 * Zusatzfilter-Menue der Listen-Toolbar (T-147, F-SUC-07, F-ABS-04).
 *
 * Filtert die Liste nach Abstimmung ("abgestimmt") und Kennzeichen ("geprueft")
 * mit je drei Zustaenden (alle / ja / nein) sowie nach "nur mit Notiz"
 * (F-SUC-07). Auf dem Desktop ein Radix-Dropdown, im Touch-Modus ein
 * Bottom-Sheet (F-MOB-06); der Ausloeser ist immer sichtbar (F-MOB-09). Aktive
 * Zustaende tragen ein Haken-Symbol, die Zahl aktiver Filter steht als Zaehler
 * am Symbol (sichtbare Kennzeichnung aktiver Filter).
 */

import { Check, SlidersHorizontal } from 'lucide-react'

import { AdaptiveMenu, type AdaptiveMenuItem } from '../../components/ui/AdaptiveMenu'
import { Badge } from '../../components/ui/Badge'
import { IconButton } from '../../components/ui/IconButton'

export interface FilterMenuProps {
  /** Abstimmungsfilter: `true`/`false`/`null` (alle) (F-ABS-04). */
  reconciled: boolean | null
  /** Kennzeichenfilter: `true`/`false`/`null` (alle) (F-ABS-04). */
  checked: boolean | null
  /** Nur Buchungen mit Notiz (F-SUC-07). */
  withNote: boolean
  /** Zahl der aktiven Zusatzfilter (fuer den Zaehler am Symbol). */
  activeCount: number
  onReconciled: (value: boolean | null) => void
  onChecked: (value: boolean | null) => void
  onWithNote: (value: boolean) => void
}

/** Haken fuer den aktiven Zustand, sonst nichts (sichtbare Kennzeichnung). */
function mark(active: boolean) {
  return active ? <Check aria-hidden="true" className="size-4" /> : undefined
}

export function FilterMenu({
  reconciled,
  checked,
  withNote,
  activeCount,
  onReconciled,
  onChecked,
  onWithNote,
}: FilterMenuProps) {
  const items: AdaptiveMenuItem[] = [
    { label: 'Abgestimmt: Alle', icon: mark(reconciled === null), onSelect: () => onReconciled(null) },
    { label: 'Abgestimmt: Ja', icon: mark(reconciled === true), onSelect: () => onReconciled(true) },
    { label: 'Abgestimmt: Nein', icon: mark(reconciled === false), onSelect: () => onReconciled(false) },
    { label: 'Geprueft: Alle', icon: mark(checked === null), onSelect: () => onChecked(null) },
    { label: 'Geprueft: Ja', icon: mark(checked === true), onSelect: () => onChecked(true) },
    { label: 'Geprueft: Nein', icon: mark(checked === false), onSelect: () => onChecked(false) },
    { label: 'Nur mit Notiz', icon: mark(withNote), onSelect: () => onWithNote(!withNote) },
  ]

  return (
    <AdaptiveMenu
      label="Filter"
      sheetTitle="Filter"
      trigger={
        <IconButton
          label={activeCount > 0 ? `Filter (${activeCount} aktiv)` : 'Filter'}
          data-testid="toolbar-filter"
          className="relative"
        >
          <SlidersHorizontal aria-hidden="true" className="size-5" />
          {activeCount > 0 ? (
            <Badge
              variant="count"
              tone="accent"
              aria-hidden="true"
              data-testid="toolbar-filter-badge"
              className="absolute -right-1 -top-1"
            >
              {activeCount}
            </Badge>
          ) : null}
        </IconButton>
      }
      items={items}
    />
  )
}
