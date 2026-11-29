import { describe, expect, it } from 'vitest'

import { isThemePreference, resolveTheme } from './providers'

// Theme-Aufloesung der Oberflaeche (F-UI-02): Standard folgt dem System,
// eine manuelle Wahl erzwingt den Modus. Reine Funktionen, kein DOM.
describe('resolveTheme (F-UI-02)', () => {
  it('folgt dem System, solange "system" gewaehlt ist', () => {
    expect(resolveTheme('system', true)).toBe('dark')
    expect(resolveTheme('system', false)).toBe('light')
  })

  it('erzwingt eine manuelle Wahl unabhaengig von der Systemeinstellung', () => {
    expect(resolveTheme('light', true)).toBe('light')
    expect(resolveTheme('dark', false)).toBe('dark')
  })
})

describe('isThemePreference (F-UI-02)', () => {
  it('akzeptiert nur die drei erlaubten Werte', () => {
    expect(isThemePreference('light')).toBe(true)
    expect(isThemePreference('dark')).toBe(true)
    expect(isThemePreference('system')).toBe(true)
  })

  it('verwirft unbekannte oder fehlende Werte aus localStorage', () => {
    expect(isThemePreference('auto')).toBe(false)
    expect(isThemePreference('')).toBe(false)
    expect(isThemePreference(null)).toBe(false)
    expect(isThemePreference(undefined)).toBe(false)
    expect(isThemePreference(1)).toBe(false)
  })
})
