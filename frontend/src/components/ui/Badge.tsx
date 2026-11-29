import type { HTMLAttributes } from 'react'
import { cn } from './focusRing'

/**
 * Pille als Zaehler (`count`, z. B. Buchungszahl) oder Statusmarke (`status`,
 * z. B. Vorgemerkt/Quelle). Radius vollstaendig rund (F-DES-03). Die Toene
 * nutzen ausschliesslich Farbtokens (F-DES-09); Beschriftung auf dem Ton ist
 * `--color-on-accent`, das in Light und Dark auf allen Toenen AA erreicht
 * (F-DES-06).
 */
export type BadgeVariant = 'count' | 'status'
export type BadgeTone = 'neutral' | 'accent' | 'success' | 'error' | 'warning'

const toneClasses: Record<BadgeTone, string> = {
  neutral: 'bg-surface-3 text-text-secondary',
  accent: 'bg-accent text-on-accent',
  success: 'bg-success text-on-accent',
  error: 'bg-error text-on-accent',
  warning: 'bg-warning text-on-accent',
}

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant
  tone?: BadgeTone
}

export function Badge({ variant = 'count', tone = 'neutral', className, children, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center justify-center gap-1 rounded-pill text-small font-semibold',
        variant === 'count' ? 'h-5 min-w-5 px-2 amount-nums' : 'px-2 py-1',
        toneClasses[tone],
        className,
      )}
      {...props}
    >
      {children}
    </span>
  )
}
