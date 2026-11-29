import type { ButtonHTMLAttributes } from 'react'
import { cn, focusRing } from './focusRing'

/**
 * Schaltflaeche mit den drei Varianten primaer, sekundaer und geist
 * (F-DES-03: Radius Schaltflaeche 12 px). Im Touch-Modus mindestens 48 px
 * hoch (F-MOB-02). Nur Tokens (F-DES-09).
 */
export type ButtonVariant = 'primary' | 'secondary' | 'ghost'

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant
}

const variantClasses: Record<ButtonVariant, string> = {
  primary: 'bg-accent text-on-accent hover:opacity-90',
  secondary: 'border border-line bg-surface-2 text-text-primary hover:bg-surface-3',
  ghost: 'bg-transparent text-text-primary hover:bg-surface-2',
}

export function Button({ variant = 'primary', className, type = 'button', ...props }: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        'inline-flex min-h-10 items-center justify-center gap-2 rounded-control px-4 text-body font-semibold transition-colors touch:min-h-12',
        'disabled:cursor-not-allowed disabled:opacity-50',
        variantClasses[variant],
        focusRing,
        className,
      )}
      {...props}
    />
  )
}
