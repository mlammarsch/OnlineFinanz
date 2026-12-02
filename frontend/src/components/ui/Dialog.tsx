import * as DialogPrimitive from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { ReactNode } from 'react'

import { cn } from './focusRing'
import { IconButton } from './IconButton'

/**
 * Dialog-Baustein (F-DES-03/08/09, F-MOB-02, F-MOB-12).
 *
 * Die Grundform fuer modale Dialoge (TAN-, Export-, Konfliktdialog). Am Desktop
 * erscheint ein zentriertes Panel mit Radius 16 px (`rounded-card`, F-DES-03); im
 * Touch-Modus (`pointer: coarse`) fuellt der Dialog den Bildschirm, der Inhalt
 * scrollt und die Aktionsleiste bleibt unten fest stehen (`h-dvh`, F-MOB-06). Der
 * untere Rand beruecksichtigt die sicheren Bereiche des Geraets
 * (`env(safe-area-inset-bottom)`, F-MOB-12). Titel und Schliessen-Schaltflaeche
 * sind immer vorhanden; Escape und der Schliessen-Knopf schliessen den Dialog,
 * Radix liefert Fokusfang und die Rueckgabe des Fokus (Tastaturbedienung). Der
 * Uebergang nutzt die Bewegungstokens und entfaellt bei "Bewegung reduzieren"
 * (F-DES-08). Nur Tokens (F-DES-09); Symbole nur Lucide (F-DES-07).
 *
 * Der Ausloeser ist optional: Ohne `trigger` wird der Dialog gesteuert ueber
 * `open`/`onOpenChange` geoeffnet (z. B. nach einem HTTP 409).
 */

export interface DialogProps {
  /** Ausloeser; wird als `Dialog.Trigger` eingebunden. Ohne ihn ist der Dialog gesteuert. */
  trigger?: ReactNode
  /** Sichtbarer Titel (zugleich Name fuer die Vorlesehilfe). */
  title: string
  /** Optionale Beschreibung; erscheint klein unter dem Titel. */
  description?: string
  /** Steuerung von aussen; ohne Angabe verwaltet der Dialog den Zustand selbst. */
  open?: boolean
  onOpenChange?: (open: boolean) => void
  children?: ReactNode
  /** Feste Aktionsleiste unten; im Touch-Modus volle Breite je Schaltflaeche. */
  footer?: ReactNode
  className?: string
}

export function Dialog({
  trigger,
  title,
  description,
  open,
  onOpenChange,
  children,
  footer,
  className,
}: DialogProps) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      {trigger === undefined ? null : <DialogPrimitive.Trigger asChild>{trigger}</DialogPrimitive.Trigger>}
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay
          className={cn(
            'fixed inset-0 z-40 bg-text-primary/40 transition-opacity duration-[var(--duration-slow)] ease-[var(--ease-standard)]',
            'starting:opacity-0 motion-reduce:transition-none dark:bg-background/80',
          )}
        />
        <DialogPrimitive.Content
          {...(description === undefined ? { 'aria-describedby': undefined } : {})}
          className={cn(
            // Desktop: zentriertes Panel mit Radius 16 (F-DES-03).
            'fixed left-1/2 top-1/2 z-50 flex max-h-[min(40rem,85dvh)] w-[min(32rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 flex-col',
            'rounded-card border border-line bg-surface-1 text-text-primary shadow-card',
            'transition-[opacity,transform] duration-[var(--duration-slow)] ease-[var(--ease-standard)]',
            'starting:scale-95 starting:opacity-0 motion-reduce:transition-none',
            // Touch: bildschirmfuellend, sichere Bereiche (F-MOB-06, F-MOB-12).
            'touch:inset-0 touch:h-dvh touch:w-full touch:max-h-none touch:translate-x-0 touch:translate-y-0',
            'touch:rounded-none touch:border-0',
            className,
          )}
        >
          <header className="flex shrink-0 items-start justify-between gap-2 border-b border-line px-4 py-3">
            <div className="flex min-w-0 flex-col gap-1">
              <DialogPrimitive.Title className="text-body font-semibold">{title}</DialogPrimitive.Title>
              {description === undefined ? null : (
                <DialogPrimitive.Description className="text-small text-text-secondary">
                  {description}
                </DialogPrimitive.Description>
              )}
            </div>
            <DialogPrimitive.Close asChild>
              <IconButton label="Schliessen">
                <X aria-hidden="true" className="size-5" />
              </IconButton>
            </DialogPrimitive.Close>
          </header>
          <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-4 py-3">{children}</div>
          {footer === undefined ? null : (
            <footer
              className={cn(
                'flex shrink-0 flex-row justify-end gap-2 border-t border-line px-4 py-3',
                'pb-[calc(env(safe-area-inset-bottom)+0.75rem)] touch:flex-col',
              )}
            >
              {footer}
            </footer>
          )}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  )
}

/**
 * Schliessende Schaltflaeche (Radix `Dialog.Close` als `asChild`).
 *
 * In der festen Aktionsleiste des {@link Dialog} verwendet, damit ein Klick den
 * Dialog auch ohne gesteuerte `open`-Prop schliesst (Radix meldet dem `Root`
 * `onOpenChange(false)`). Uebergebene `onClick`-Rueckrufe bleiben erhalten.
 */
export function DialogClose({ children }: { children: ReactNode }) {
  return <DialogPrimitive.Close asChild>{children}</DialogPrimitive.Close>
}

export default Dialog
