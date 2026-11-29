import { describe, expect, it } from 'vitest'

import { SHEET_DISMISS_THRESHOLD_PX, clampSheetOffset, shouldDismissSheet } from './BottomSheet'

// Reine Wisch-Schwellenlogik des Bottom-Sheets (T-125). Requirement F-MOB-06:
// Das Sheet schliesst per Wischen nach unten ab einer Schwelle; die Logik ist
// DOM-frei und wird hier direkt geprueft.
describe('BottomSheet Wischlogik (F-MOB-06)', () => {
  it('begrenzt den Versatz nach unten und ignoriert Bewegungen nach oben', () => {
    expect(clampSheetOffset(200, 260)).toBe(60)
    expect(clampSheetOffset(200, 200)).toBe(0)
    expect(clampSheetOffset(200, 150)).toBe(0)
  })

  it('schliesst erst ab der Schwelle', () => {
    expect(shouldDismissSheet(0, SHEET_DISMISS_THRESHOLD_PX - 1)).toBe(false)
    expect(shouldDismissSheet(0, SHEET_DISMISS_THRESHOLD_PX)).toBe(true)
    expect(shouldDismissSheet(0, SHEET_DISMISS_THRESHOLD_PX + 50)).toBe(true)
  })

  it('schliesst nicht bei einer Bewegung nach oben', () => {
    expect(shouldDismissSheet(300, 100)).toBe(false)
  })

  it('beruecksichtigt eine abweichende Schwelle', () => {
    expect(shouldDismissSheet(100, 140, 32)).toBe(true)
    expect(shouldDismissSheet(100, 130, 32)).toBe(false)
  })
})
