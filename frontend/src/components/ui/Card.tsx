import type { HTMLAttributes } from 'react'
import { cn } from './focusRing'

/**
 * Karte (F-DES-03: Radius 16 px; F-DES-04: Innenabstand mindestens 16 px,
 * Light mit flachem Schatten, Dark hebt ueber hellere Flaechenstufen ab - der
 * Schatten faellt dort per Token auf `none`). Der aktive Zustand kennzeichnet
 * die ausgewaehlte Karte mit einem Akzentrand (F-DES-05). Nur Tokens.
 */
export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  active?: boolean
}

export function Card({ active = false, className, children, ...props }: CardProps) {
  return (
    <div
      data-active={active ? 'true' : undefined}
      className={cn(
        'rounded-card border bg-surface-1 p-4 shadow-card',
        active ? 'border-accent' : 'border-line',
        className,
      )}
      {...props}
    >
      {children}
    </div>
  )
}
