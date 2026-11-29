"""Browser-E2E der Touch-Navigation und Gesten im Mobil-Viewport (T-139, F-MOB-15).

Der Test faehrt den Produktionsbuild des Frontends gegen einen echten
Uvicorn-Prozess mit genau einem Worker (D3, ``e2e_server``, ``FINUE_DEV_MODE=1``,
D6) im Mobil-Viewport (390 x 844, ``has_touch``, ``is_mobile``; D7/F-MOB-15) und
prueft die Bedienung **mit dem Finger**:

- **F-MOB-05** Navigation als Stapel: Tippen Konto -> Buchungen -> Details; Zurueck
  ueber die Schaltflaeche oben links, die Wisch-Geste vom linken Rand
  (Touch-Ereignisse) und die Zurueck-Taste des Browsers bzw. Geraets.
- **F-MOB-06** Menues und Aktionen als Bottom-Sheet: der Zeitraum der Auftraege
  oeffnet ein von unten einfahrendes Panel und schliesst per Wischen nach unten.
- **F-MOB-12** Fixierte Leisten verdecken keinen Listeneintrag; das Listenende
  beachtet den sicheren Bereich (``env(safe-area-inset-bottom)``).
- **F-MOB-09** Keine Funktion nur per Mouseover: der Ausloeser des Zeitraums ist
  ohne Ueberfahren sichtbar und bedienbar.

Der Auswahlmodus (F-MOB-07) und die Wisch-Aktionen einer Buchungszeile (F-MOB-08)
gehoeren zu M7 und werden hier bewusst **nicht** geprueft.

Der Netzwerk-/Konsolenwaechter der ``mobile_page``-Fixture meldet fremde Anfragen
und Fehler als Testfehler; es gibt keinen echten Bankzugriff (D8, N-SEC-02).

Hinweis zur Kontenliste: In diesem Stand ist ``routes/AccountsPane.tsx`` der
T-136-Leerzustand (Startseite ohne Konten) bzw. dessen Platzhalter; die
Kontokarten der Kontenliste folgen mit T-127 und sind nicht Teil dieses Branches.
Der Schritt "Konto antippen" tippt deshalb die Kontokarte nur an, wenn sie
vorliegt, und oeffnet sonst die Kontoroute direkt. Sobald T-127 gemergt ist,
laeuft derselbe Test ohne Aenderung ueber den Tipp-Schritt.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Zielverzeichnis der Bildschirmfotos (F-MOB-15).
ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "projects" / "finanzuebersicht" / "artifacts"

#: Startzone der Randwisch-Erkennung in ``app/StackNavigator.tsx`` (F-MOB-05).
EDGE_ZONE_MAX = 24

#: Wischweg nach unten, ab dem das Bottom-Sheet schliesst (``BottomSheet.tsx``).
SHEET_DISMISS_PX = 120


def _open_account(page: Page, base_url: str, account_id: int) -> bool:
    """Konto -> Buchungen: Kontokarte antippen, sonst die Kontoroute oeffnen.

    Gibt zurueck, ob der Schritt per Tippen erfolgte (Kontokarte vorhanden).
    """

    pane = page.get_by_role("region", name="Konten")
    card = pane.locator('a[href^="/konten/"]')
    tapped = card.count() > 0
    if tapped:
        card.first.click()
    else:
        page.goto(f"{base_url}/konten/{account_id}", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()
    return tapped


def _open_first_detail(page: Page) -> None:
    """Tippt die erste Buchungszeile an und oeffnet die Detailroute (F-MOB-05)."""

    page.get_by_test_id("transaction-row").first.locator("button").first.click()


def _detail_url(account_id: int) -> re.Pattern[str]:
    """Erwartete Detailroute eines Kontos."""

    return re.compile(rf"/konten/{account_id}/buchung/\d+$")


def _edge_swipe(page: Page, *, start_x: int, end_x: int, y: int = 400) -> None:
    """Loest einen Wisch vom Finger aus (Zeigerereignisse vom Typ ``touch``).

    Playwright kennt keine eigene Wisch-Geste; die Randwisch-Erkennung lauscht auf
    ``pointerdown``/``pointermove`` vom Typ ``touch`` auf ``document`` (T-137).
    Die synthetischen Ereignisse tragen dieselben Felder wie eine echte Geste.
    """

    assert start_x <= EDGE_ZONE_MAX, "Der Wisch muss in der Randzone beginnen (F-MOB-05)."

    page.evaluate(
        """([startX, endX, y]) => {
             const base = {
               bubbles: true, cancelable: true, pointerType: 'touch',
               pointerId: 1, isPrimary: true, clientY: y,
             };
             const send = (type, x) => document.dispatchEvent(new PointerEvent(type, { ...base, clientX: x }));
             send('pointerdown', startX);
             send('pointermove', (startX + endX) / 2);
             send('pointermove', endX);
             send('pointerup', endX);
           }""",
        [start_x, end_x, y],
    )


def _swipe_sheet_down(page: Page, *, distance: int = SHEET_DISMISS_PX) -> None:
    """Wischt das offene Bottom-Sheet am Griff nach unten (F-MOB-06).

    Playwright kennt keine eigene Wisch-Geste; die Griff-Flaeche des Sheets
    verarbeitet ``pointerdown``/``pointermove``/``pointerup`` (T-125). Die
    synthetischen Ereignisse tragen dieselben Felder wie eine echte Finger-Geste;
    ``setPointerCapture`` kennt synthetische Zeiger nicht und wird fuer den Test
    ausgeschaltet.
    """

    page.evaluate(
        """([distance]) => {
             const handle = document.querySelector('[role="dialog"] div[aria-hidden="true"]');
             if (handle === null) throw new Error('Bottom-Sheet-Griff fehlt.');
             handle.setPointerCapture = () => {};
             const box = handle.getBoundingClientRect();
             const x = box.left + box.width / 2;
             const startY = box.top + box.height / 2;
             const base = {
               bubbles: true, cancelable: true, pointerType: 'touch',
               pointerId: 1, isPrimary: true, clientX: x,
             };
             const send = (type, y) => handle.dispatchEvent(new PointerEvent(type, { ...base, clientY: y }));
             send('pointerdown', startY);
             const steps = 6;
             for (let step = 1; step <= steps; step += 1) {
               send('pointermove', startY + (distance * step) / steps);
             }
             send('pointerup', startY + distance);
           }""",
        [distance],
    )


def test_tippen_konto_buchungen_details_f_mob_05(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Konto -> Buchungen -> Details ist ein Stapel; Zurueck geht per Schaltflaeche (F-MOB-05)."""

    account_id = demo_data[0]
    mobile_page.goto(e2e_server.base_url, wait_until="load")
    tapped = _open_account(mobile_page, e2e_server.base_url, account_id)
    if tapped:
        expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}$"))

    _open_first_detail(mobile_page)
    expect(mobile_page).to_have_url(_detail_url(account_id))

    back = mobile_page.get_by_test_id("stack-back")
    expect(back).to_be_visible()
    back.click()
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}$"))


def test_zurueck_per_randwisch_f_mob_05(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Ein Wisch vom linken Rand popt den Stapel (F-MOB-05)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)
    _open_first_detail(mobile_page)
    expect(mobile_page).to_have_url(_detail_url(account_id))

    _edge_swipe(mobile_page, start_x=8, end_x=220)
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}$"))


def test_zurueck_per_geraetetaste_f_mob_05(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Die Zurueck-Taste des Browsers bzw. Geraets popt einen Schritt (F-MOB-05)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)
    _open_first_detail(mobile_page)
    expect(mobile_page).to_have_url(_detail_url(account_id))

    mobile_page.go_back()
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}$"))


def test_bottom_sheet_oeffnen_und_wisch_schliessen_f_mob_06(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Der Zeitraum oeffnet ein Bottom-Sheet und schliesst per Wischen (F-MOB-06)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])

    mobile_page.get_by_test_id("orders-horizon").click()
    sheet = mobile_page.get_by_role("dialog")
    expect(sheet).to_be_visible()
    expect(sheet.get_by_role("button", name="naechste 30 Tage")).to_be_visible()

    _swipe_sheet_down(mobile_page)
    expect(mobile_page.get_by_role("dialog")).to_have_count(0)


def test_fixierte_leiste_verdeckt_keinen_eintrag_f_mob_12(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Kopf und sichere Bereiche verdecken keinen Listeneintrag (F-MOB-12)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])

    header = mobile_page.get_by_test_id("app-header").bounding_box()
    row = mobile_page.get_by_test_id("transaction-row").first.bounding_box()
    assert header is not None and row is not None
    assert row["y"] >= header["y"] + header["height"] - 1, (
        f"Kopf verdeckt die erste Buchung: Kopf bis {header['y'] + header['height']}, Zeile ab {row['y']} (F-MOB-12)"
    )

    scroll_classes = mobile_page.get_by_test_id("transaction-scroll").get_attribute("class") or ""
    assert "env(safe-area-inset-bottom)" in scroll_classes, (
        "Das Listenende beachtet den sicheren Bereich nicht (F-MOB-12)."
    )


def test_ausloeser_ohne_hover_sichtbar_f_mob_09(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Der Zeitspanne-Ausloeser ist ohne Ueberfahren sichtbar und bedienbar (F-MOB-09)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])

    trigger = mobile_page.get_by_test_id("orders-horizon")
    expect(trigger).to_be_visible()
    expect(trigger).to_be_enabled()
    box = trigger.bounding_box()
    assert box is not None and box["width"] > 0 and box["height"] >= 44, (
        f"Ausloeser ohne Hover nicht bedienbar: {box} (F-MOB-09)"
    )
    opacity = float(trigger.evaluate("el => getComputedStyle(el).opacity"))
    assert opacity > 0, f"Ausloeser nur per Mouseover sichtbar (opacity {opacity}, F-MOB-09)"


def test_bildschirmfotos_mobile_light_dark_f_mob_15(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Bildschirmfotos der Mobilansicht in Hell und Dunkel (F-MOB-15)."""

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    _open_account(mobile_page, e2e_server.base_url, demo_data[0])

    for scheme in ("light", "dark"):
        mobile_page.emulate_media(color_scheme=scheme)
        mobile_page.screenshot(path=str(ARTIFACTS_DIR / f"M5-mobile-{scheme}.png"), full_page=False)

    for scheme in ("light", "dark"):
        assert (ARTIFACTS_DIR / f"M5-mobile-{scheme}.png").is_file()
