/* eslint-disable react-refresh/only-export-components -- reine Helfer fuer Vitest (T-123 DoD) */
import { cn } from './focusRing'

/**
 * Bankkennzeichen: rund (F-DES-03). Bei vorhandenem `icon_url` das Bild, sonst
 * ein Initialen-Avatar mit einer aus dem Banknamen deterministisch abgeleiteten
 * Token-Farbe (F-KTO-08 Stufe 3). Nur Farbtokens, Light und Dark (F-DES-09).
 */
export type AvatarTone = 'accent' | 'success' | 'error' | 'warning'

/** Feste, token-basierte Farbtoene; Auswahl ueber `avatarTone`, damit stabil. */
export const AVATAR_TONES: readonly AvatarTone[] = ['accent', 'success', 'error', 'warning']

const toneClasses: Record<AvatarTone, string> = {
  accent: 'bg-accent text-on-accent',
  success: 'bg-success text-on-accent',
  error: 'bg-error text-on-accent',
  warning: 'bg-warning text-on-accent',
}

/**
 * Initialen aus dem Banknamen: erste Buchstaben der ersten beiden Woerter,
 * bei einem einzigen Wort dessen erste zwei Buchstaben (F-KTO-08 Stufe 3).
 */
export function avatarInitials(name: string): string {
  const words = name.trim().split(/\s+/).filter((word) => word.length > 0)
  if (words.length === 0) {
    return '?'
  }
  if (words.length === 1) {
    return [...words[0]].slice(0, 2).join('').toUpperCase()
  }
  return words
    .slice(0, 2)
    .map((word) => [...word][0] ?? '')
    .join('')
    .toUpperCase()
}

/**
 * Stabiler Farbton aus dem Banknamen (F-KTO-08 Stufe 3): gleicher Name liefert
 * immer denselben Ton. Einfacher 32-Bit-Hash ueber die Codepunkte.
 */
export function avatarTone(name: string): AvatarTone {
  let hash = 0
  for (const char of name) {
    hash = (hash * 31 + (char.codePointAt(0) ?? 0)) >>> 0
  }
  return AVATAR_TONES[hash % AVATAR_TONES.length]
}

export interface BankAvatarProps {
  name: string
  iconUrl?: string | null
  className?: string
}

export function BankAvatar({ name, iconUrl = null, className }: BankAvatarProps) {
  const shape = 'inline-flex size-10 shrink-0 items-center justify-center overflow-hidden rounded-pill'
  if (iconUrl !== null && iconUrl !== '') {
    return (
      <span className={cn(shape, 'bg-surface-2', className)}>
        <img src={iconUrl} alt={name} className="size-full object-contain" />
      </span>
    )
  }
  return (
    <span
      aria-hidden="true"
      className={cn(shape, 'text-body font-semibold', toneClasses[avatarTone(name)], className)}
    >
      {avatarInitials(name)}
    </span>
  )
}
