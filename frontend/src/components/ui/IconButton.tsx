import type { ButtonHTMLAttributes } from 'react'
import { cn, focusRing, touchHitArea } from './focusRing'

/**
 * Symbolschaltflaeche (nur Lucide-Symbole, F-DES-07). `label` ist Pflicht und
 * landet als `aria-label` auf dem Element (barrierefreier Name). Das sichtbare
 * Element bleibt 40 px; im Touch-Modus wird die Trefferflaeche unsichtbar auf
 * mindestens 48 x 48 px erweitert (F-MOB-02).
 */
export interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  label: string
}

export function IconButton({ label, className, children, type = 'button', ...props }: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      className={cn(
        'inline-flex size-10 items-center justify-center rounded-control text-text-secondary transition-colors',
        'hover:bg-surface-2 hover:text-text-primary disabled:cursor-not-allowed disabled:opacity-50',
        focusRing,
        touchHitArea,
        className,
      )}
      {...props}
    >
      {children}
    </button>
  )
}
