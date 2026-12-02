/**
 * Bereichsumschaltung der Suche (F-SUC-03).
 *
 * Drei Bereiche: "Alle Konten" (F-SUC-03, entspricht der Route `/suche`),
 * "Dieses Konto" und "Diese Gruppe". Die beiden letzteren erscheinen nur, wenn
 * die Route den jeweiligen Bezug traegt (Konto-/Gruppenroute); auf `/suche`
 * bleibt "Alle Konten". Der Ausloeser ist immer sichtbar und nennt den aktiven
 * Bereich (F-MOB-09); auf dem Desktop ein Dropdown, im Touch-Modus ein
 * Bottom-Sheet (F-MOB-06, ueber {@link AdaptiveMenu}).
 */

import { Layers } from 'lucide-react'

import type { SearchScope } from '../../api/types'
import { AdaptiveMenu } from '../../components/ui/AdaptiveMenu'
import { cn } from '../../components/ui/focusRing'
import type { SearchScopeIds } from './useSearch'

/** Beschriftung eines Bereichs (reine Funktion, F-SUC-03). */
function scopeLabel(scope: SearchScope): string {
  if (scope === 'account') {
    return 'Dieses Konto'
  }
  if (scope === 'group') {
    return 'Diese Gruppe'
  }
  return 'Alle Konten'
}

export interface ScopeSwitchProps {
  /** Aktiver Bereich (bereits gegen die Route aufgeloest, F-SUC-03). */
  active: SearchScope
  /** Bereichsbezug der Route (F-SUC-03). */
  ids: SearchScopeIds
  /** Setzt den gewaehlten Bereich (neuer Verlaufseintrag). */
  onSelect: (scope: SearchScope) => void
}

export function ScopeSwitch({ active, ids, onSelect }: ScopeSwitchProps) {
  const options: SearchScope[] = ['all']
  if (ids.accountId !== null) {
    options.push('account')
  }
  if (ids.groupId !== null) {
    options.push('group')
  }

  return (
    <AdaptiveMenu
      label="Bereich"
      sheetTitle="Suchbereich"
      trigger={
        <button
          type="button"
          data-testid="scope-switch"
          aria-label="Bereich"
          className={cn(
            'inline-flex min-h-10 max-w-full items-center gap-2 rounded-control border border-line bg-surface-2 px-3 text-small text-text-primary',
            'transition-colors hover:bg-surface-3 touch:min-h-12',
            'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-background',
          )}
        >
          <Layers aria-hidden="true" className="size-4 shrink-0" />
          <span data-testid="scope-switch-label" className="truncate">
            {scopeLabel(active)}
          </span>
        </button>
      }
      items={options.map((scope) => ({
        label: scopeLabel(scope),
        onSelect: () => onSelect(scope),
      }))}
    />
  )
}
