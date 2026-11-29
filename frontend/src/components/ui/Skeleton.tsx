import type { HTMLAttributes } from 'react'
import { cn } from './focusRing'

/**
 * Platzhalter in Form des spaeteren Inhalts statt eines Drehsymbols
 * (F-DES-08). Die Pulse-Animation laeuft nur ohne "Bewegung reduzieren"
 * (`motion-safe:`), sonst steht der Platzhalter still (F-DES-08, tokens.css
 * unterdrueckt Animationen zusaetzlich global).
 *
 * Ohne `className` ist der Platzhalter ein Textblock (`h-4 w-full`); eine
 * Groesse ueber `className` ersetzt diesen Vorgabewert vollstaendig.
 */
export interface SkeletonProps extends HTMLAttributes<HTMLDivElement> {
  circle?: boolean
}

export function Skeleton({ circle = false, className, ...props }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        'bg-surface-3 motion-safe:animate-pulse',
        circle ? 'rounded-pill' : 'rounded-control',
        className ?? 'h-4 w-full',
      )}
      {...props}
    />
  )
}
