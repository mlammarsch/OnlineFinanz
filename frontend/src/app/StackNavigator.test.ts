import { describe, expect, it } from 'vitest'

import {
  EDGE_SWIPE_START_ZONE_PX,
  EDGE_SWIPE_THRESHOLD_PX,
  isInEdgeZone,
  shouldNavigateBack,
  stackDirection,
} from './StackNavigator'

// Reine Randwisch-Erkennung der Stapel-Navigation (T-137, F-MOB-05). Die Logik
// ist DOM-frei: Der Wisch muss am linken Rand beginnen und nach rechts die
// Schwelle ueberschreiten, damit er die Zurueck-Navigation ausloest.
describe('Randwisch-Erkennung der Stapel-Navigation (F-MOB-05)', () => {
  it('beginnt nur in der Startzone am linken Rand', () => {
    expect(isInEdgeZone(0)).toBe(true)
    expect(isInEdgeZone(EDGE_SWIPE_START_ZONE_PX)).toBe(true)
    expect(isInEdgeZone(EDGE_SWIPE_START_ZONE_PX + 1)).toBe(false)
    expect(isInEdgeZone(-5)).toBe(false)
    expect(isInEdgeZone(190)).toBe(false)
  })

  it('loest ab der Schwelle aus und davor nicht', () => {
    const start = 10
    expect(shouldNavigateBack(start, start + EDGE_SWIPE_THRESHOLD_PX - 1)).toBe(false)
    expect(shouldNavigateBack(start, start + EDGE_SWIPE_THRESHOLD_PX)).toBe(true)
    expect(shouldNavigateBack(start, start + EDGE_SWIPE_THRESHOLD_PX + 100)).toBe(true)
  })

  it('loest nicht aus, wenn der Wisch ausserhalb der Startzone beginnt', () => {
    expect(shouldNavigateBack(200, 400)).toBe(false)
  })

  it('loest nicht bei einer Bewegung nach links aus', () => {
    expect(shouldNavigateBack(10, -40)).toBe(false)
  })

  it('beruecksichtigt abweichende Zonen und Schwellen', () => {
    expect(shouldNavigateBack(40, 100, 48, 40)).toBe(true)
    expect(shouldNavigateBack(40, 70, 48, 40)).toBe(false)
  })
})

// Richtung des Slide-Uebergangs (T-137, F-MOB-05): Zurueck (`POP`) fahert von
// links ein, Vorwaerts (`PUSH`/`REPLACE`) von rechts.
describe('Slide-Richtung der Stapel-Navigation (F-MOB-05)', () => {
  it('ordnet POP als Zurueck und PUSH/REPLACE als Vorwaerts zu', () => {
    expect(stackDirection('POP')).toBe('back')
    expect(stackDirection('PUSH')).toBe('forward')
    expect(stackDirection('REPLACE')).toBe('forward')
  })
})
