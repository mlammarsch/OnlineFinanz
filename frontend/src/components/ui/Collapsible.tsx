import * as CollapsiblePrimitive from '@radix-ui/react-collapsible'
import type { ReactNode } from 'react'

import { cn } from './focusRing'

/**
 * Aufklappbarer Bereich (Radix Collapsible).
 *
 * Der Uebergang beim Aufklappen dauert 150-250 ms ueber die Bewegungstokens und
 * entfaellt bei "Bewegung reduzieren" (F-DES-08). Der Inhalt wird ueber die
 * Radix-Zustaende gemountet/entfernt; die Hoehe waechst ueber das animierbare
 * `grid-template-rows` von `0fr` auf `1fr`, ohne feste Hoehenangabe. Nur Tokens
 * (F-DES-09). Den Ausloeser liefert der Aufrufer (z. B. `Button`), dieser traegt
 * den Fokusrahmen (F-DES-06).
 */

export interface CollapsibleProps {
  /** Ausloeser; wird als `Collapsible.Trigger` eingebunden. */
  trigger: ReactNode
  children?: ReactNode
  open?: boolean
  defaultOpen?: boolean
  onOpenChange?: (open: boolean) => void
  className?: string
  contentClassName?: string
}

export function Collapsible({
  trigger,
  children,
  open,
  defaultOpen,
  onOpenChange,
  className,
  contentClassName,
}: CollapsibleProps) {
  return (
    <CollapsiblePrimitive.Root
      open={open}
      defaultOpen={defaultOpen}
      onOpenChange={onOpenChange}
      className={className}
    >
      <CollapsiblePrimitive.Trigger asChild>{trigger}</CollapsiblePrimitive.Trigger>
      <CollapsiblePrimitive.Content
        className={cn(
          'grid grid-rows-[1fr] transition-[grid-template-rows] duration-[var(--duration-slow)] ease-[var(--ease-standard)]',
          'starting:grid-rows-[0fr] motion-reduce:transition-none',
          contentClassName,
        )}
      >
        <div className="overflow-hidden">{children}</div>
      </CollapsiblePrimitive.Content>
    </CollapsiblePrimitive.Root>
  )
}
