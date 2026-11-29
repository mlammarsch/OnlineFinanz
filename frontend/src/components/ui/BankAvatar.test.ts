import { describe, expect, it } from 'vitest'
import { AVATAR_TONES, avatarInitials, avatarTone } from './BankAvatar'

// Reine Funktionen des Initialen-Avatars (T-123). Requirement F-KTO-08 Stufe 3:
// Initialen aus dem Banknamen und eine daraus deterministisch abgeleitete Farbe.
describe('BankAvatar Helfer (F-KTO-08 Stufe 3)', () => {
  it('leitet Initialen aus ein- und mehrteiligen Banknamen ab', () => {
    expect(avatarInitials('Deutsche Bank')).toBe('DB')
    expect(avatarInitials('Commerzbank')).toBe('CO')
    expect(avatarInitials('ING')).toBe('IN')
    expect(avatarInitials('  Sparda   West  ')).toBe('SW')
    expect(avatarInitials('Sparkasse KoelnBonn')).toBe('SK')
  })

  it('liefert fuer einen leeren Namen ein Ersatzkennzeichen', () => {
    expect(avatarInitials('')).toBe('?')
    expect(avatarInitials('   ')).toBe('?')
  })

  it('leitet die Farbe stabil aus dem Banknamen ab (gleicher Name, gleicher Ton)', () => {
    const first = avatarTone('Commerzbank')
    expect(avatarTone('Commerzbank')).toBe(first)
    expect(avatarTone('Commerzbank')).toBe(avatarTone('Commerzbank'))
    expect(AVATAR_TONES).toContain(first)
  })

  it('verteilt verschiedene Banknamen auf mehrere Farbtoene', () => {
    const names = ['N26', 'DKB', 'ING', 'Commerzbank', 'Sparkasse', 'Postbank', 'Volksbank']
    const tones = new Set(names.map(avatarTone))
    expect(tones.size).toBeGreaterThan(1)
  })
})
