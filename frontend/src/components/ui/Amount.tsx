import { formatAmount } from '../../lib/format'
import { cn } from './focusRing'

/**
 * Geldbetrag: gleich breite Ziffern (tabular-nums, F-DES-01), Vorzeichen immer
 * ueber `formatAmount` (F-DES-05), Farbe nach Vorzeichen (positiv Erfolg,
 * negativ Fehler), zusaetzlich am Vorzeichen erkennbar. Nie abgeschnitten
 * (`whitespace-nowrap`). Drei Groessenstufen nach F-DES-02.
 */
export type AmountSize = 'normal' | 'heading' | 'total'

const sizeClasses: Record<AmountSize, string> = {
  normal: 'text-body font-normal',
  heading: 'text-balance font-semibold',
  total: 'text-total font-bold',
}

export interface AmountProps {
  cents: number
  currency?: string
  size?: AmountSize
  /** Erzwingt neutrale Farbe (z. B. bei einem Nullbetrag). */
  neutral?: boolean
  className?: string
}

export function Amount({ cents, currency = 'EUR', size = 'normal', neutral = false, className }: AmountProps) {
  const tone = neutral || cents === 0 ? 'text-text-primary' : cents > 0 ? 'text-success' : 'text-error'
  return (
    <span className={cn('inline-block whitespace-nowrap amount-nums', sizeClasses[size], tone, className)}>
      {formatAmount(cents, currency)}
    </span>
  )
}
