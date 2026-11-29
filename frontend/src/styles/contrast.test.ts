import { describe, expect, it } from 'vitest'
// tokens.css wird als Rohtext von der Platte gelesen, damit der Test die
// EINZIGE Quelle der Tokens prueft und nicht gegen eine eigene Kopie driftet.
// (@types/node ist in diesem Projekt absichtlich nicht installiert - nur
// vite/client; zur Laufzeit liefert Node das Modul.)
// @ts-expect-error @types/node fehlt absichtlich (nur vite/client); Node stellt node:fs zur Laufzeit bereit.
import { readFileSync } from 'node:fs'

const tokensCss = readFileSync(new URL('./tokens.css', import.meta.url), 'utf8')

// ---------------------------------------------------------------------------
// Farb-Kontraste nach WCAG 2.2 AA (F-DES-05, F-DES-06)
// ---------------------------------------------------------------------------

type Rgb = { r: number; g: number; b: number }

function hexToRgb(hex: string): Rgb {
  const value = hex.replace('#', '')
  const full =
    value.length === 3
      ? value
          .split('')
          .map((c) => c + c)
          .join('')
      : value
  return {
    r: Number.parseInt(full.slice(0, 2), 16),
    g: Number.parseInt(full.slice(2, 4), 16),
    b: Number.parseInt(full.slice(4, 6), 16),
  }
}

// Relative Luminanz nach WCAG 2.2 (sRGB).
function relativeLuminance(hex: string): number {
  const { r, g, b } = hexToRgb(hex)
  const channel = (c: number): number => {
    const s = c / 255
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
  }
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
}

function contrastRatio(a: string, b: string): number {
  const la = relativeLuminance(a)
  const lb = relativeLuminance(b)
  const lighter = Math.max(la, lb)
  const darker = Math.min(la, lb)
  return (lighter + 0.05) / (darker + 0.05)
}

// Block eines Selektors aus dem CSS-Rohtext holen (passende Klammern zaehlen).
function extractBlock(source: string, selector: RegExp): string {
  const match = selector.exec(source)
  if (match === null) {
    throw new Error(`Tokens-Block nicht gefunden: ${selector}`)
  }
  const open = source.indexOf('{', match.index)
  let depth = 0
  for (let i = open; i < source.length; i += 1) {
    if (source[i] === '{') depth += 1
    else if (source[i] === '}') {
      depth -= 1
      if (depth === 0) return source.slice(open + 1, i)
    }
  }
  throw new Error(`Tokens-Block nicht geschlossen: ${selector}`)
}

// Alle `--color-*: #hex;` eines Blocks als Zuordnung Name -> Hexwert.
function parseColors(block: string): Record<string, string> {
  const colors: Record<string, string> = {}
  const pattern = /--color-([a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})\s*;/g
  let match: RegExpExecArray | null
  while ((match = pattern.exec(block)) !== null) {
    colors[match[1]] = match[2]
  }
  return colors
}

const lightColors = parseColors(extractBlock(tokensCss, /(^|\n)\s*@theme\s*\{/))
const darkColors = parseColors(extractBlock(tokensCss, /(^|\n)\s*\.dark\s*\{/))

const MODES: Array<[string, Record<string, string>]> = [
  ['Light', lightColors],
  ['Dark', darkColors],
]

const SURFACES = ['background', 'surface-1', 'surface-2', 'surface-3'] as const
// Textfarben, die als Fliesstext mindestens 4,5:1 erreichen muessen.
const TEXT_TOKENS = ['text-primary', 'text-secondary', 'success', 'error', 'warning'] as const

describe('Kontraste WCAG 2.2 AA (F-DES-05, F-DES-06)', () => {
  it.each(MODES)('%s: jeder Flaechen-/Text-Token ist definiert', (_mode, colors) => {
    for (const token of [...SURFACES, ...TEXT_TOKENS, 'line', 'accent', 'on-accent']) {
      expect(colors[token], `--color-${token} fehlt`).toBeDefined()
    }
  })

  it.each(MODES)('%s: Text auf jeder Flaeche mindestens 4,5:1', (mode, colors) => {
    for (const text of TEXT_TOKENS) {
      for (const surface of SURFACES) {
        const ratio = contrastRatio(colors[text], colors[surface])
        expect(
          ratio,
          `F-DES-06 ${mode}: --color-${text} auf --color-${surface} = ${ratio.toFixed(2)}:1`,
        ).toBeGreaterThanOrEqual(4.5)
      }
    }
  })

  it.each(MODES)('%s: Akzent als Bedienelement mindestens 3:1', (mode, colors) => {
    for (const surface of SURFACES) {
      const ratio = contrastRatio(colors.accent, colors[surface])
      expect(
        ratio,
        `F-DES-06 ${mode}: --color-accent auf --color-${surface} = ${ratio.toFixed(2)}:1`,
      ).toBeGreaterThanOrEqual(3)
    }
  })

  it.each(MODES)('%s: Beschriftung auf dem Akzent mindestens 4,5:1', (mode, colors) => {
    const ratio = contrastRatio(colors['on-accent'], colors.accent)
    expect(ratio, `F-DES-06 ${mode}: --color-on-accent auf --color-accent = ${ratio.toFixed(2)}:1`).toBeGreaterThanOrEqual(
      4.5,
    )
  })

  it.each(MODES)('%s: Trennlinie ist von der Karte unterscheidbar', (mode, colors) => {
    const ratio = contrastRatio(colors.line, colors['surface-1'])
    expect(
      ratio,
      `F-DES-04 ${mode}: --color-line auf --color-surface-1 = ${ratio.toFixed(2)}:1`,
    ).toBeGreaterThanOrEqual(1.15)
  })
})

// ---------------------------------------------------------------------------
// Struktur der Tokens (F-DES-01..09, F-MOB-01..04)
// ---------------------------------------------------------------------------

describe('Design-Tokens Struktur (F-DES-01..09, F-MOB-01..04)', () => {
  it('bindet Inter self-hosted und nur Latin/Latin-Extended ein (F-DES-01)', () => {
    expect(tokensCss).toContain('@fontsource-variable/inter')
    expect(tokensCss).toContain('inter-latin-wght-normal.woff2')
    expect(tokensCss).toContain('inter-latin-ext-wght-normal.woff2')
    expect(tokensCss).toContain('font-display: swap')
    // Keine fremde Schriftquelle (N-SEC-05).
    expect(tokensCss).not.toContain('fonts.googleapis.com')
    expect(tokensCss).not.toContain('fonts.gstatic.com')
  })

  it('haelt alle Schriftstaerken bei hoechstens drei (F-DES-02)', () => {
    const weights = tokensCss.match(/--font-weight-[a-z]+:/g) ?? []
    expect(weights.length).toBe(3)
  })

  it('definiert feste Schriftstufen und Zeilenhoehen (F-DES-02)', () => {
    for (const token of ['--text-small:', '--text-body:', '--text-balance:', '--text-total:', '--leading-normal:']) {
      expect(tokensCss).toContain(token)
    }
  })

  it('definiert die vier F-DES-03-Radien', () => {
    for (const token of ['--radius-control:', '--radius-card:', '--radius-sheet:', '--radius-pill:']) {
      expect(tokensCss).toContain(token)
    }
  })

  it('nutzt ein 4-px-Abstandsraster und Light-/Dark-Tiefe (F-DES-04)', () => {
    expect(tokensCss).toContain('--spacing: 0.25rem')
    expect(tokensCss).toContain('--shadow-card:')
  })

  it('schaltet Dark ueber die Klasse .dark (F-DES-05)', () => {
    expect(tokensCss).toContain('@custom-variant dark')
    expect(tokensCss).toMatch(/\.dark\s*\{/)
  })

  it('liefert in Dark einen Wert fuer jeden Light-Farbtoken (F-DES-05)', () => {
    expect(Object.keys(darkColors).sort()).toEqual(Object.keys(lightColors).sort())
  })

  it('definiert Bewegung 150-250 ms und prefers-reduced-motion (F-DES-08)', () => {
    expect(tokensCss).toContain('--duration-fast: 150ms')
    expect(tokensCss).toContain('--duration-slow: 250ms')
    expect(tokensCss).toContain('prefers-reduced-motion')
  })

  it('macht Komponenten ueber eine Touch-Variante adressierbar (F-MOB-01)', () => {
    expect(tokensCss).toContain('@custom-variant touch (@media (pointer: coarse))')
  })

  it('haelt die Touch-Masse ein (F-MOB-02, F-MOB-03)', () => {
    expect(tokensCss).toContain('--tap-target-min: 48px')
    expect(tokensCss).toContain('--tap-target-gap: 8px')
    expect(tokensCss).toContain('--row-height: 64px')
    expect(tokensCss).toContain('--account-card-height: 72px')
  })

  it('hebt Eingabefelder im Touch-Modus auf mindestens 16 px (F-MOB-04)', () => {
    const touchBlock = extractBlock(tokensCss, /@media\s*\(pointer:\s*coarse\)\s*\{/)
    expect(touchBlock).toContain('--text-input: 1rem')
    expect(touchBlock).toContain('--text-body: 1rem')
  })

  it('bietet eine tabular-nums-Utility fuer Betraege (F-DES-01)', () => {
    expect(tokensCss).toContain('@utility amount-nums')
    expect(tokensCss).toContain('font-variant-numeric: tabular-nums')
  })
})
