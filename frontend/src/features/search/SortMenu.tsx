/**
 * Sortierung der flachen Suchtrefferliste (F-SUC-05).
 *
 * Sechs Kombinationen aus Feld (Datum/Betrag/Gegenpartei) und Richtung
 * (ab-/aufsteigend); auf dem Desktop ein Dropdown, im Touch-Modus ein
 * Bottom-Sheet (F-MOB-06, ueber {@link AdaptiveMenu}). Der Ausloeser ist immer
 * sichtbar und nennt die aktuelle Sortierung (F-MOB-09).
 *
 * Feld und Richtung werden **in einem Schritt** in die URL geschrieben: die
 * reinen Funktionen `parseViewState`/`serializeViewState` aus T-145 bauen den
 * naechsten Zustand, `setSearchParams` legt ihn als neuen Verlaufseintrag ab.
 * So wechseln Feld und Richtung gemeinsam, ohne dass zwei getrennte Schreibungen
 * einander ueberschreiben.
 */

import { ArrowUpDown } from 'lucide-react'
import { useCallback } from 'react'
import { useSearchParams } from 'react-router'

import type { SearchSort, SortDirection } from '../../api/types'
import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { cn } from '../../components/ui/focusRing'
import { parseViewState, serializeViewState } from '../view/useViewParams'

interface SortOption {
  label: string
  sort: SearchSort
  direction: SortDirection
}

/** Feste Reihenfolge der Sortieroptionen (F-SUC-05). */
const SORT_OPTIONS: readonly SortOption[] = [
  { label: 'Datum (neueste zuerst)', sort: 'date', direction: 'desc' },
  { label: 'Datum (aelteste zuerst)', sort: 'date', direction: 'asc' },
  { label: 'Betrag (groesster zuerst)', sort: 'amount', direction: 'desc' },
  { label: 'Betrag (kleinster zuerst)', sort: 'amount', direction: 'asc' },
  { label: 'Gegenpartei (A-Z)', sort: 'counterparty', direction: 'asc' },
  { label: 'Gegenpartei (Z-A)', sort: 'counterparty', direction: 'desc' },
]

/**
 * Beschriftung einer Sortierung (reine Funktion, F-SUC-05).
 *
 * Unbekannte Kombinationen fallen auf den Standard "Datum (neueste zuerst)"
 * zurueck; gleiche Eingabe -> gleiche Ausgabe.
 */
function sortLabel(sort: SearchSort, direction: SortDirection): string {
  const match = SORT_OPTIONS.find((option) => option.sort === sort && option.direction === direction)
  return match?.label ?? SORT_OPTIONS[0].label
}

export interface SortMenuProps {
  /** Aktuelles Sortierfeld (F-SUC-05). */
  sort: SearchSort
  /** Aktuelle Sortierrichtung (F-SUC-05). */
  direction: SortDirection
}

export function SortMenu({ sort, direction }: SortMenuProps) {
  const [searchParams, setSearchParams] = useSearchParams()

  const applySort = useCallback(
    (nextSort: SearchSort, nextDirection: SortDirection) => {
      const next = { ...parseViewState(searchParams), sort: nextSort, direction: nextDirection }
      setSearchParams(new URLSearchParams(serializeViewState(next)), { replace: false })
    },
    [searchParams, setSearchParams],
  )

  return (
    <AdaptiveMenu
      label="Sortierung"
      sheetTitle="Sortierung"
      trigger={
        <button
          type="button"
          data-testid="sort-menu"
          aria-label="Sortierung"
          className={cn(
            'inline-flex min-h-10 max-w-full items-center gap-2 rounded-control border border-line bg-surface-2 px-3 text-small text-text-primary',
            'transition-colors hover:bg-surface-3 touch:min-h-12',
            'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-background',
          )}
        >
          <ArrowUpDown aria-hidden="true" className="size-4 shrink-0" />
          <span data-testid="sort-menu-label" className="truncate">
            {sortLabel(sort, direction)}
          </span>
        </button>
      }
      items={SORT_OPTIONS.map((option) => ({
        label: option.label,
        onSelect: () => applySort(option.sort, option.direction),
      }))}
    />
  )
}
