/* eslint-disable react-refresh/only-export-components --
 * Bewusst unterdrueckt: Diese Datei traegt neben der Bottom-Sheet-Komponente
 * die reine Wisch-Schwellenlogik (F-MOB-06), damit Vitest sie ohne DOM pruefen
 * kann - dasselbe Muster wie app/providers.tsx (T-124). */
import * as Dialog from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { PointerEvent as ReactPointerEvent, ReactNode } from 'react'
import { useRef, useState } from 'react'

import { cn } from './focusRing'
import { IconButton } from './IconButton'

/**
 * Bottom-Sheet (F-MOB-06): von unten einfahrendes Panel mit Radius oben 24 px
 * (F-DES-03) und grossen Eintraegen. Es schliesst per Wischen nach unten
 * (Pointer-Events mit Schwelle), per Escape und ueber die sichtbare
 * Schliessen-Schaltflaeche; im Touch-Modus beruecksichtigt der untere Rand die
 * sicheren Bereiche des Geraets (F-MOB-12). Der Einfahr-Uebergang dauert
 * 150-250 ms und entfaellt bei "Bewegung reduzieren" (F-DES-08). Nur Tokens
 * (F-DES-09); Radix Dialog liefert Fokusfang und Zurueckgabe des Fokus
 * (Tastaturbedienung).
 */

/** Versatz in Pixeln, ab dem ein Wischen nach unten das Sheet schliesst (F-MOB-06). */
export const SHEET_DISMISS_THRESHOLD_PX = 96

/** Reine Funktion: Versatz nach unten waehrend des Wischens (nach oben 0). */
export function clampSheetOffset(startY: number, currentY: number): number {
  return Math.max(0, currentY - startY)
}

/** Reine Funktion: schliesst ein Wischen nach unten ab der Schwelle (F-MOB-06). */
export function shouldDismissSheet(
  startY: number,
  currentY: number,
  threshold: number = SHEET_DISMISS_THRESHOLD_PX,
): boolean {
  return currentY - startY >= threshold
}

export interface BottomSheetProps {
  /** Ausloeser; immer sichtbar (F-MOB-09). Ohne ihn wird das Sheet gesteuert geoeffnet. */
  trigger?: ReactNode
  /** Titel des Sheets; sichtbar in der Kopfzeile und fuer die Vorlesehilfe. */
  title: string
  /** Steuerung von aussen; ohne Angabe verwaltet das Sheet den Zustand selbst. */
  open?: boolean
  onOpenChange?: (open: boolean) => void
  children?: ReactNode
  className?: string
}

export function BottomSheet({
  trigger,
  title,
  open,
  onOpenChange,
  children,
  className,
}: BottomSheetProps) {
  const [uncontrolledOpen, setUncontrolledOpen] = useState(false)
  const [dragOffset, setDragOffset] = useState(0)
  const [dragging, setDragging] = useState(false)
  const dragStartY = useRef<number | null>(null)

  const isControlled = open !== undefined
  const actualOpen = isControlled ? open : uncontrolledOpen

  const setOpen = (next: boolean): void => {
    if (!isControlled) {
      setUncontrolledOpen(next)
    }
    onOpenChange?.(next)
  }

  const handlePointerDown = (event: ReactPointerEvent<HTMLDivElement>): void => {
    dragStartY.current = event.clientY
    setDragging(true)
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  const handlePointerMove = (event: ReactPointerEvent<HTMLDivElement>): void => {
    if (dragStartY.current === null) {
      return
    }
    setDragOffset(clampSheetOffset(dragStartY.current, event.clientY))
  }

  const handlePointerEnd = (event: ReactPointerEvent<HTMLDivElement>): void => {
    if (dragStartY.current === null) {
      return
    }
    const startY = dragStartY.current
    dragStartY.current = null
    setDragging(false)
    setDragOffset(0)
    if (shouldDismissSheet(startY, event.clientY)) {
      setOpen(false)
    }
  }

  return (
    <Dialog.Root open={actualOpen} onOpenChange={setOpen}>
      {trigger === undefined ? null : <Dialog.Trigger asChild>{trigger}</Dialog.Trigger>}
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-text-primary/40 transition-opacity duration-[var(--duration-slow)] ease-[var(--ease-standard)] starting:opacity-0 dark:bg-background/80" />
        <Dialog.Content
          aria-describedby={undefined}
          className={cn(
            'fixed inset-x-0 bottom-0 z-50 flex max-h-[85dvh] flex-col rounded-t-[var(--radius-sheet)] border-t border-line bg-surface-1',
            'pb-[env(safe-area-inset-bottom)] text-text-primary shadow-card',
            dragging
              ? 'transition-none'
              : 'transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] starting:translate-y-full',
            className,
          )}
          style={dragOffset > 0 ? { transform: `translateY(${dragOffset}px)` } : undefined}
        >
          <div
            aria-hidden="true"
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerEnd}
            onPointerCancel={handlePointerEnd}
            className="flex shrink-0 cursor-grab justify-center pt-2 touch:min-h-12 touch:items-center touch:pt-0"
          >
            <span className="h-1 w-10 rounded-pill bg-line" />
          </div>
          <div className="flex shrink-0 items-center justify-between gap-2 px-4 pb-2">
            <Dialog.Title className="min-w-0 flex-1 truncate text-body font-semibold">{title}</Dialog.Title>
            <Dialog.Close asChild>
              <IconButton label="Schliessen">
                <X aria-hidden="true" className="size-5" />
              </IconButton>
            </Dialog.Close>
          </div>
          <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-2 pb-2">{children}</div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
