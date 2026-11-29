import { describe, expect, it } from 'vitest'
import { add } from './example'

// Grundtest, der belegt, dass Vitest eingerichtet ist und laeuft (T-116).
describe('Vitest-Grundgeruest', () => {
  it('addiert zwei Zahlen', () => {
    expect(add(2, 3)).toBe(5)
  })
})
