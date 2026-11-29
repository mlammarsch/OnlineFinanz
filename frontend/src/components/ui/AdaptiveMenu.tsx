import * as DropdownMenu from '@radix-ui/react-dropdown-menu'
import type { ReactNode } from 'react'
import { useState } from 'react'

import { BottomSheet } from './BottomSheet'
import { cn } from './focusRing'
import { useIsTouch } from './hooks/useIsTouch'

/**
 * Adaptives Menue (F-MOB-06, F-MOB-09).
 *
 * Auf dem Desktop ein Radix-Dropdown, im Touch-Modus (`pointer: coarse`) ein
 * Bottom-Sheet mit denselben Eintraegen. Der Ausloeser ist in beiden Faellen
 * immer sichtbar - keine Funktion nur per Mouseover (F-MOB-09). Eintraege sind
 * grosse Schaltflaechen; Tastaturbedienung liefert Radix (Pfeiltasten beim
 * Dropdown, Fokusfang und Escape im Sheet). Nur Tokens (F-DES-09).
 */

export interface AdaptiveMenuItem {
  /** Sichtbare Beschriftung; dient zugleich als Schluessel. */
  label: string
  onSelect: () => void
  icon?: ReactNode
  disabled?: boolean
  /** Warnende Einfaerbung, z. B. fuer "Loeschen" (F-DES-05). */
  tone?: 'default' | 'danger'
}

export interface AdaptiveMenuProps {
  /** Barrierefreier Name des Ausloesers (F-MOB-09). */
  label: string
  /** Immer sichtbarer Ausloeser; die Komponente haengt das Radix-Trigger-Verhalten an. */
  trigger: ReactNode
  items: AdaptiveMenuItem[]
  /** Titel des Bottom-Sheets; ohne Angabe `label`. */
  sheetTitle?: string
  className?: string
}

/** Kleines Dropdown fuer Maus und Tastatur (Desktop). */
function DesktopMenu({ label, trigger, items, className }: AdaptiveMenuProps) {
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>{trigger}</DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content
          align="end"
          sideOffset={4}
          aria-label={label}
          className={cn(
            'z-50 min-w-44 rounded-card border border-line bg-surface-1 p-1 shadow-card',
            className,
          )}
        >
          {items.map((item) => (
            <DropdownMenu.Item
              key={item.label}
              disabled={item.disabled}
              onSelect={item.onSelect}
              className={cn(
                'flex min-h-10 cursor-pointer select-none items-center gap-3 rounded-control px-3 text-body outline-none',
                'data-[highlighted]:bg-surface-2 touch:min-h-12',
                'data-[disabled]:cursor-not-allowed data-[disabled]:opacity-50',
                item.tone === 'danger' ? 'text-error' : 'text-text-primary',
              )}
            >
              {item.icon === undefined ? null : (
                <span aria-hidden="true" className="shrink-0">
                  {item.icon}
                </span>
              )}
              <span className="min-w-0 flex-1 truncate">{item.label}</span>
            </DropdownMenu.Item>
          ))}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  )
}

/** Bottom-Sheet mit denselben Eintraegen (Touch). */
function TouchMenu({ label, trigger, items, sheetTitle, className }: AdaptiveMenuProps) {
  const [open, setOpen] = useState(false)
  return (
    <BottomSheet
      trigger={trigger}
      title={sheetTitle ?? label}
      open={open}
      onOpenChange={setOpen}
      className={className}
    >
      <ul className="flex flex-col py-1">
        {items.map((item) => (
          <li key={item.label}>
            <button
              type="button"
              disabled={item.disabled}
              onClick={() => {
                setOpen(false)
                item.onSelect()
              }}
              className={cn(
                'flex min-h-12 w-full items-center gap-3 rounded-control px-3 text-left text-body transition-colors touch:min-h-14',
                'hover:bg-surface-2 disabled:cursor-not-allowed disabled:opacity-50',
                item.tone === 'danger' ? 'text-error' : 'text-text-primary',
                'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface-1',
              )}
            >
              {item.icon === undefined ? null : (
                <span aria-hidden="true" className="shrink-0">
                  {item.icon}
                </span>
              )}
              <span className="min-w-0 flex-1 truncate">{item.label}</span>
            </button>
          </li>
        ))}
      </ul>
    </BottomSheet>
  )
}

/** Menue, das je Eingabegeraet Dropdown oder Bottom-Sheet zeigt (F-MOB-06). */
export function AdaptiveMenu(props: AdaptiveMenuProps) {
  const isTouch = useIsTouch()
  return isTouch ? <TouchMenu {...props} /> : <DesktopMenu {...props} />
}
