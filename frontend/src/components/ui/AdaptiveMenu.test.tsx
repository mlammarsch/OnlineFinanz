import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it } from 'vitest'

import { AdaptiveMenu } from './AdaptiveMenu'
import { Button } from './Button'

// Der Ausloeser des adaptiven Menues ist in beiden Eingabemodi immer sichtbar
// (F-MOB-09). Der serverseitige Renderer zeichnet nur den Ausloeser; der
// Sheet-/Dropdown-Inhalt liegt in einem Portal und erscheint erst beim Oeffnen.
// So ist die Sichtbarkeit ohne DOM pruefbar.

const items = [{ label: 'Bearbeiten', onSelect: () => {} }]

function renderTrigger(): string {
  return renderToStaticMarkup(
    <AdaptiveMenu label="Kontomenue" trigger={<Button variant="secondary">Menue</Button>} items={items} />,
  )
}

/** Minimaler `matchMedia`-Ersatz fuer den Touch-Zweig (kein DOM vorhanden). */
function stubTouchMedia(matches: boolean): void {
  ;(globalThis as { window?: unknown }).window = {
    matchMedia: () => ({
      matches,
      addEventListener: () => {},
      removeEventListener: () => {},
    }),
  }
}

afterEach(() => {
  delete (globalThis as { window?: unknown }).window
})

describe('AdaptiveMenu (F-MOB-06, F-MOB-09)', () => {
  it('zeigt den Ausloeser auf dem Desktop (Maus/Tastatur)', () => {
    const html = renderTrigger()
    expect(html).toContain('Menue')
    expect(html).toContain('aria-haspopup="menu"')
  })

  it('zeigt denselben Ausloeser im Touch-Modus (pointer: coarse)', () => {
    stubTouchMedia(true)
    const html = renderTrigger()
    expect(html).toContain('Menue')
    expect(html).toContain('aria-haspopup="dialog"')
  })
})
