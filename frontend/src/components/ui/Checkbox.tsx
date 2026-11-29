import type { InputHTMLAttributes, ReactNode } from 'react'
import { Check } from 'lucide-react'
import { cn, touchHitArea } from './focusRing'

/**
 * Kontrollkaestchen (F-BUC-04): sichtbares Kaestchen klein, Radius eines
 * Eingabefelds (F-DES-03). Im Touch-Modus wird die Trefferflaeche unsichtbar
 * auf mindestens 48 x 48 px erweitert (F-MOB-02). Fokusrahmen ueber Tokens
 * (F-DES-06). `label` ist der barrierefreie Name, `children` die sichtbare
 * Beschriftung.
 */
export interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: string
  children?: ReactNode
}

export function Checkbox({ label, children, className, ...props }: CheckboxProps) {
  return (
    <label className={cn('inline-flex items-center gap-2 text-text-primary', touchHitArea, className)}>
      <input type="checkbox" aria-label={label} className="peer sr-only" {...props} />
      <span
        aria-hidden="true"
        className={cn(
          'flex size-5 items-center justify-center rounded-control border border-line bg-surface-1 text-on-accent',
          'peer-checked:border-accent peer-checked:bg-accent',
          '[&>svg]:opacity-0 peer-checked:[&>svg]:opacity-100',
          'peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-background',
        )}
      >
        <Check className="size-3.5" strokeWidth={3} />
      </span>
      {children === undefined ? null : <span className="text-body">{children}</span>}
    </label>
  )
}
