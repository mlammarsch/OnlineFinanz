import { describe, expect, it } from 'vitest'

import { CONFLICT_TEXT } from './ConflictDialog'
import { diffFields } from './ConflictDialog'
import type { ConflictField } from './ConflictDialog'

// Reine Funktion `diffFields` des Konfliktdialogs (F-CON-02): Sie liefert genau
// die Felder, deren eigener Stand vom aktuellen Serverstand abweicht. Der
// Dialog zeigt nur diese Felder; gleiche Staende werden ausgeblendet. Der Test
// laeuft ohne DOM (node), weil `diffFields` eine reine Funktion ist.

function field(key: string, mine: string, current: string): ConflictField {
  return { key, label: key, mine, current }
}

describe('diffFields (F-CON-02)', () => {
  it('liefert nur die abweichenden Felder', () => {
    const fields = [field('notiz', 'Neu', 'Alt'), field('referenz', 'X', 'X'), field('geprueft', 'ja', 'nein')]
    const changed = diffFields(fields)
    expect(changed.map((item) => item.key)).toEqual(['notiz', 'geprueft'])
  })

  it('behaelt die Reihenfolge der Eingabe bei', () => {
    const fields = [field('c', '1', '2'), field('a', '3', '4'), field('b', '5', '6')]
    expect(diffFields(fields).map((item) => item.key)).toEqual(['c', 'a', 'b'])
  })

  it('liefert eine leere Liste, wenn alle Staende gleich sind', () => {
    expect(diffFields([field('notiz', 'gleich', 'gleich'), field('referenz', '', '')])).toEqual([])
  })

  it('behandelt eine leere Feldliste', () => {
    expect(diffFields([])).toEqual([])
  })

  it('nennt den Konflikt klartextlich (F-CON-02)', () => {
    expect(CONFLICT_TEXT).toBe('Wurde zwischenzeitlich auf einem anderen Geraet geaendert.')
  })
})
