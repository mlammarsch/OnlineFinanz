"""Browser-E2E der Trefferflaechen und Zeilenmasse im Mobil-Viewport (T-139, F-MOB-15).

Der Test faehrt den Produktionsbuild des Frontends gegen einen echten
Uvicorn-Prozess mit genau einem Worker (D3, ``e2e_server``, ``FINUE_DEV_MODE=1``,
D6) im Mobil-Viewport (390 x 844, ``has_touch``, ``is_mobile``; D7/F-MOB-15) und
misst auf jeder erreichbaren Flaeche **alle sichtbaren, bedienbaren Elemente**
gegen F-MOB-02, F-MOB-03 und F-MOB-04:

- **F-MOB-02** Trefferflaeche mindestens 48 x 48 px je bedienbarem Element,
  einschliesslich unsichtbarer Erweiterung (das Checkbox-Kaestchen und die
  Symbolschaltflaeche sind sichtbar kleiner; die Erweiterung wird ueber
  ``elementFromPoint`` an den Randpunkten der 48-px-Flaeche geprueft). Benachbarte
  Ziele in derselben Zeile halten mindestens 8 px Abstand; die zwei
  Kennzeichen-Schaltflaechen einer Buchungszeile bilden eine bewusst engere
  Gruppe (``row-markers``, 4 px), alle uebrigen Nachbarn stehen 8 px auseinander.
- **F-MOB-03** Buchungszeile mindestens 64 px hoch; Kontokarte mindestens 72 px.
- **F-MOB-04** Eingabefelder mindestens 16 px Schrift.

Gemessen werden die Flaechen aus dem DoD: Startseite (leere Datenbank),
Kontenliste, Buchungsliste, Detail und das offene Bottom-Sheet. Ein Verstoss
laesst den Test mit der vollstaendigen Liste der Abweichungen fehlschlagen.

Der Netzwerk-/Konsolenwaechter der ``mobile_page``-Fixture meldet fremde
Anfragen und Fehler als Testfehler; es gibt keinen echten Bankzugriff (D8,
N-SEC-02).

Der Demo-Bestand liegt 2024 und faellt aus dem seit M6 gueltigen
Standardzeitraum (365 Tage, F-SUC-04); die Buchungsliste wird daher mit
``?period=all`` geoeffnet. Die Kontenliste (T-127) ist vorhanden, daher wird die
Kontokarte (``a[href^="/konten/"]`` -> Hoehe >= 72 px, F-MOB-03) mitgemessen.
"""

from __future__ import annotations

import re
from typing import Any

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Mindestmasse aus F-MOB-02/03/04 (entsprechen den Tokens aus ``tokens.css``).
TAP_TARGET_MIN = 48
SIDE_GAP_MIN = 8
#: Bewusst engere Gruppe: die beiden Kennzeichen-Schaltflaechen einer Zeile.
MARKER_GROUP_GAP_MIN = 4
ROW_HEIGHT_MIN = 64
ACCOUNT_CARD_HEIGHT_MIN = 72
INPUT_FONT_MIN = 16

#: Messsonde: sammelt sichtbare Ziele, berechnet die effektive Trefferflaeche
#: (einschliesslich ``::after``-Erweiterung) und prueft die Erreichbarkeit der
#: 48-px-Flaeche ueber ``elementFromPoint`` an Rand- und Eckpunkten (F-MOB-02).
_MEASURE_JS = r"""
(args) => {
  const MIN = args.min, GAP = args.gap, MARKER_GAP = args.markerGap;
  const root = args.rootSelector ? document.querySelector(args.rootSelector) : document.body;
  if (root === null) {
    return { missing: true, violations: [], count: 0, root: args.rootSelector };
  }
  const SEL = 'button, a[href], input:not([type=hidden]), select, textarea, ' +
    '[role="checkbox"], [role="menuitem"], [role="switch"], [role="button"], [tabindex]';
  const raw = Array.from(root.querySelectorAll(SEL));
  const items = [];
  const violations = [];
  const seen = new Set();
  const nameOf = (el) => (
    el.getAttribute('data-testid') || el.getAttribute('aria-label') ||
    (el.textContent || '').trim() || el.tagName
  ).slice(0, 48);

  for (const rawEl of raw) {
    let el = rawEl;
    // sr-only-Eingaben sind nicht sichtbar; bedienbar ist das umgebende Label
    // (Checkbox-Kaestchen, F-MOB-02).
    if (rawEl.tagName === 'INPUT' && rawEl.offsetWidth <= 1 && rawEl.offsetHeight <= 1) {
      const label = rawEl.closest('label');
      if (label) el = label;
    }
    if (seen.has(el)) continue;
    seen.add(el);
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden') continue;
    // Gesperrte Bedienelemente sind keine Trefferflaechen (F-MOB-02); das gilt
    // auch fuer ein Label, dessen Kontrollkaestchen gesperrt ist (z. B.
    // "Abgestimmt" bei einer vorgemerkten Buchung, F-ABS-01).
    if (el.matches(':disabled') || el.querySelector(':disabled') !== null) continue;
    if (el.closest('[aria-disabled="true"]') !== null) continue;
    // Die M6-Auswahlleiste ist eine eigene, in tests/e2e/m6 (test_selection,
    // test_m6_mobile) gepruefte Flaeche und kein M5-Ziel. Ihre Unterkante liegt
    // laut M6 innerhalb von 2 px an der Liste (F-MOB-12); sie ist damit eine
    // feste Grenze wie der Viewport-Rand und kein verbotener Verdecker.
    if (el.closest('[data-testid="selection-bar"]') !== null) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 1 && r.height <= 1) continue;
    if (!(r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth)) continue;

    const af = getComputedStyle(el, '::after');
    const aw = parseFloat(af.width) || 0;
    const ah = parseFloat(af.height) || 0;
    const ew = Math.max(r.width, aw);
    const eh = Math.max(r.height, ah);

    if (ew < MIN || eh < MIN) {
      violations.push('ZU KLEIN: "' + nameOf(el) + '" ' + Math.round(ew) + 'x' +
        Math.round(eh) + ' < ' + MIN + 'x' + MIN);
    } else if (!(r.width >= MIN && r.height >= MIN)) {
      // Sichtbar kleiner als 48 px: die unsichtbare Erweiterung muss die
      // 48-px-Flaeche erreichbar machen (elementFromPoint an den Randpunkten).
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const pts = [
        [cx - 23, cy - 23], [cx + 23, cy - 23], [cx - 23, cy + 23], [cx + 23, cy + 23],
        [cx - 23, cy], [cx + 23, cy], [cx, cy - 23], [cx, cy + 23],
      ];
      const reach = pts.map(([x, y]) => {
        if (x < 0 || y < 0 || x > innerWidth - 1 || y > innerHeight - 1) return 'out';
        const t = document.elementFromPoint(x, y);
        if (t === null) return 'null';
        if (t === el || el.contains(t)) return 'self';
        if (t.closest !== undefined && t.closest('[data-testid="selection-bar"]') !== null) return 'out';
        return t.tagName + '#' + (t.getAttribute('data-testid') || '') + '.' + String(t.className || '').slice(0, 20);
      });
      const bad = reach.filter((value) => value !== 'self' && value !== 'out');
      if (bad.length) {
        violations.push('NICHT ERREICHBAR: "' + nameOf(el) + '" sichtbar ' +
          Math.round(r.width) + 'x' + Math.round(r.height) + ', Erweiterung ' +
          Math.round(aw) + 'x' + Math.round(ah) + ' (F-MOB-02)');
      }
    }

    items.push({
      name: nameOf(el), x: r.x, y: r.y, w: r.width, h: r.height,
      group: el.closest('[data-testid="row-markers"]') ? 'markers' : null,
    });
  }

  for (let i = 0; i < items.length; i += 1) {
    for (let j = i + 1; j < items.length; j += 1) {
      const a = items[i], b = items[j];
      const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
      const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
      if (ox > 0.5 && oy > 0.5) {
        violations.push('UEBERLAPPUNG: "' + a.name + '" <> "' + b.name + '"');
      }
      const sameRow = oy > Math.min(a.h, b.h) * 0.5;
      if (sameRow && ox <= 0.5) {
        const gap = Math.max(a.x, b.x) - Math.min(a.x + a.w, b.x + b.w);
        const min = (a.group === 'markers' && b.group === 'markers') ? MARKER_GAP : GAP;
        if (gap < min) {
          violations.push('ABSTAND: "' + a.name + '" <> "' + b.name + '" ' +
            Math.round(gap) + 'px < ' + min + 'px');
        }
      }
    }
  }

  const fonts = [];
  const inputSel = 'input:not([type=checkbox]):not([type=radio]):not([type=hidden]), textarea, select';
  for (const el of Array.from(root.querySelectorAll(inputSel))) {
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 1 && r.height <= 1) continue;
    fonts.push(parseFloat(st.fontSize));
  }

  return { missing: false, violations, count: items.length, fonts, root: args.rootSelector };
}
"""


def _measure(page: Page, root_selector: str | None) -> dict[str, Any]:
    """Misst die sichtbaren Ziele der Flaeche und liefert Ziele und Verstoesse."""

    return page.evaluate(
        _MEASURE_JS,
        {
            "rootSelector": root_selector,
            "min": TAP_TARGET_MIN,
            "gap": SIDE_GAP_MIN,
            "markerGap": MARKER_GROUP_GAP_MIN,
        },
    )


def _assert_clean(result: dict[str, Any], surface: str) -> None:
    """Laesst den Test mit der vollstaendigen Verstossliste fehlschlagen (F-MOB-15)."""

    assert not result["missing"], f"Flaeche {surface!r} nicht gefunden."
    if result["violations"]:
        liste = "\n- ".join(result["violations"])
        raise AssertionError(
            f"{len(result['violations'])} F-MOB-02-Verstoss(e) auf {surface} "
            f"(gemessene Ziele: {result['count']}):\n- {liste}"
        )


def _open_account(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet die Buchungsliste eines Kontos (Demo 2024 -> ``?period=all``, F-SUC-04)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()


def test_startseite_trefferflaechen_f_mob_02(e2e_server, mobile_page: Page) -> None:
    """Die Startseite ohne Konten haelt F-MOB-02 (Startaktionen 72 px, F-UI-05)."""

    mobile_page.goto(f"{e2e_server.base_url}/", wait_until="load")
    expect(mobile_page.get_by_test_id("start-page")).to_be_visible()

    result = _measure(mobile_page, None)
    _assert_clean(result, "Startseite")
    # Die drei Startaktionen sind Trefferflaechen der Startseite (F-UI-05).
    assert result["count"] >= 3, f"Zu wenige Ziele auf der Startseite: {result['count']}"
    for test_id in ("start-action-fints", "start-action-offline", "start-action-restore"):
        box = mobile_page.get_by_test_id(test_id).bounding_box()
        assert box is not None and box["height"] >= 64, f"{test_id} zu klein: {box}"


def test_kontenliste_und_leiste_trefferflaechen_f_mob_02(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Der Kontenbereich mit Demo-Bestand und die App-Leiste halten F-MOB-02/03."""

    assert demo_data, "Demo-Daten fehlen (F-UI-05)."
    mobile_page.goto(f"{e2e_server.base_url}/", wait_until="load")
    pane = mobile_page.get_by_role("region", name="Konten")
    expect(pane).to_be_visible()

    result = _measure(mobile_page, None)
    _assert_clean(result, "Kontenliste")

    # F-MOB-03 Kontokarte >= 72 px: greift, sobald die Kontenliste (T-127)
    # vorliegt. In diesem Stand ist der Kontenbereich der T-136-Platzhalter ohne
    # Kontokarte; der Nachweis ist als Befund dokumentiert (Modul-Docstring).
    cards = pane.locator('a[href^="/konten/"]')
    for index in range(cards.count()):
        box = cards.nth(index).bounding_box()
        assert box is not None and box["height"] >= ACCOUNT_CARD_HEIGHT_MIN, (
            f"Kontokarte {index} zu klein: {box} (F-MOB-03)"
        )


def test_buchungszeile_und_ziele_f_mob_02_f_mob_03(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Buchungsliste: Zeile >= 64 px, alle Ziele halten F-MOB-02 (F-BUC-01/04)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])
    row = mobile_page.get_by_test_id("transaction-row").first
    expect(row).to_be_visible()

    height = row.evaluate("el => el.getBoundingClientRect().height")
    assert height >= ROW_HEIGHT_MIN, f"Buchungszeile {height}px < {ROW_HEIGHT_MIN}px (F-MOB-03)"

    result = _measure(mobile_page, None)
    _assert_clean(result, "Buchungsliste")
    # Die Zeilenkennzeichen sind eigene Trefferflaechen (F-MOB-02).
    expect(row.get_by_role("button", name="Geprueft", exact=True)).to_be_visible()


def test_detail_eingabefeld_schrift_f_mob_04(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Der Detailbereich haelt F-MOB-02; Eingabefelder haben >= 16 px (F-MOB-04)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)
    mobile_page.get_by_test_id("transaction-row").first.locator("button").first.click()
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}/buchung/\d+$"))
    detail = mobile_page.get_by_role("region", name="Details")
    expect(detail).to_be_visible()

    # F-MOB-04: das Notiz-Eingabefeld bleibt im Touch-Modus bei mindestens 16 px.
    textarea = detail.locator("textarea")
    expect(textarea).to_be_visible()
    font_size = textarea.evaluate("el => parseFloat(getComputedStyle(el).fontSize)")
    assert font_size >= INPUT_FONT_MIN, f"Eingabefeld {font_size}px < {INPUT_FONT_MIN}px (F-MOB-04)"

    result = _measure(mobile_page, None)
    _assert_clean(result, "Detail")
    assert all(size >= INPUT_FONT_MIN for size in result["fonts"]), (
        f"Eingabefeld-Schrift zu klein: {result['fonts']} (F-MOB-04)"
    )


def test_bottom_sheet_trefferflaechen_f_mob_02(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Das offene Bottom-Sheet haelt F-MOB-02 (grosse Eintraege, F-MOB-06)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])
    mobile_page.get_by_test_id("orders-horizon").click()
    sheet = mobile_page.get_by_role("dialog")
    expect(sheet).to_be_visible()
    expect(sheet.get_by_role("button", name="naechste 30 Tage")).to_be_visible()
    # Einfahr-Animation abwarten, damit die Ziele an ihrer Endlage gemessen werden.
    mobile_page.wait_for_timeout(500)

    result = _measure(mobile_page, '[role="dialog"]')
    _assert_clean(result, "Bottom-Sheet")
    assert result["count"] >= 3, f"Zu wenige Ziele im Bottom-Sheet: {result['count']}"
