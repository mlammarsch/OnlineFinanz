"""Browser-E2E der Touch-Navigation im Mobil-Viewport (T-137, F-MOB-05/F-MOB-12).

Die Tests fahren das gebaute Frontend gegen einen Uvicorn-Prozess mit Demo-Bestand
(``demo_data``, F-UI-05) im Mobil-Viewport (390 x 844, ``has_touch``, ``is_mobile``,
D7/F-MOB-15) und belegen die Einspalten-Navigation als Stapel (T-137):

- **F-MOB-05** Konten -> Buchungen -> Details ist ein Stapel: jeder Schritt ist ein
  eigener Verlaufseintrag, Zurueck geht ueber die Schaltflaeche oben links, die
  Wisch-Geste vom linken Rand und die Zurueck-Taste des Browsers.
- **F-MOB-12** Kopf und Listenende beruecksichtigen die sicheren Bereiche des
  Geraets (``env(safe-area-inset-*)``).

Der Netzwerk-/Konsolenwaechter der ``mobile_page``-Fixture meldet fremde Anfragen
und Fehler als Testfehler; es gibt keinen echten Bankzugriff (D8, N-SEC-02).
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Startzone und Schwelle der Randwisch-Erkennung (``app/StackNavigator.tsx``).
_EDGE_ZONE_MAX = 24


def _account_url(account_id: int) -> re.Pattern[str]:
    """Erwartete Kontoroute; der Zeitraum-Parameter ist zulaessig (F-SUC-04)."""

    return re.compile(rf"/konten/{account_id}(\?.*)?$")


def _open_account(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet die Buchungsliste eines Kontos (Demo 2024 -> ``?period=all``, F-SUC-04)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()


def _open_first_detail(page: Page) -> None:
    """Klickt die erste Buchungszeile an und oeffnet die Detailroute (F-MOB-05)."""

    page.get_by_test_id("transaction-row").first.locator("button").first.click()


def _edge_swipe(page: Page, *, start_x: int, end_x: int, y: int = 400) -> None:
    """Loest einen Wisch vom Finger aus (Zeigerereignisse vom Typ ``touch``).

    Playwright kennt keine eigene Wisch-Geste; die Randwisch-Erkennung lauscht auf
    ``pointerdown``/``pointermove`` vom Typ ``touch`` auf ``document``. Die
    synthetischen Ereignisse tragen dieselben Felder wie eine echte Geste.
    """

    page.evaluate(
        """([startX, endX, y]) => {
             const base = {
               bubbles: true,
               cancelable: true,
               pointerType: 'touch',
               pointerId: 1,
               isPrimary: true,
               clientY: y,
             };
             const send = (type, x) => document.dispatchEvent(new PointerEvent(type, { ...base, clientX: x }));
             send('pointerdown', startX);
             send('pointermove', (startX + endX) / 2);
             send('pointermove', endX);
             send('pointerup', endX);
           }""",
        [start_x, end_x, y],
    )


def test_stapel_schritte_sind_eigene_verlaufseintraege_f_mob_05(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Jeder Schritt ist ein eigener Verlaufseintrag; Zurueck-Taste geht zurueck (F-MOB-05)."""

    account_id = demo_data[0]
    # Konten -> Buchungen -> Details: je ein Verlaufseintrag.
    mobile_page.goto(e2e_server.base_url, wait_until="load")
    _open_account(mobile_page, e2e_server.base_url, account_id)
    _open_first_detail(mobile_page)
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}/buchung/\d+$"))

    # Die Zurueck-Taste des Browsers popt genau einen Schritt (Details -> Buchungen).
    mobile_page.go_back()
    expect(mobile_page).to_have_url(_account_url(account_id))

    # Danach der vorige Schritt (Buchungen -> Konten).
    mobile_page.go_back()
    expect(mobile_page).to_have_url(re.compile(re.escape(e2e_server.base_url) + r"/$"))


def test_zurueck_schaltflaeche_oben_links_f_mob_05(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Die Zurueck-Schaltflaeche oben links popt den Stapel (F-MOB-05)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)
    _open_first_detail(mobile_page)
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}/buchung/\d+$"))

    back = mobile_page.get_by_test_id("stack-back")
    expect(back).to_be_visible()
    back.click()
    expect(mobile_page).to_have_url(_account_url(account_id))


def test_stapel_slide_richtung_f_mob_05(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Der Stapel ist einspaltig und fahert beim Vorwaertsschritt ein (F-MOB-05)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)

    container = mobile_page.get_by_test_id("pane-container")
    expect(container).to_have_attribute("data-stack", "stack")

    # Vorwaertsschritt (Buchungen -> Details): Slide von rechts.
    _open_first_detail(mobile_page)
    expect(container).to_have_attribute("data-stack-direction", "forward")
    assert "starting:translate-x-full" in (container.get_attribute("class") or "")

    # Zurueck-Schaltflaeche popt den Schritt (Zurueck ist ein Verlaufseintrag).
    mobile_page.get_by_test_id("stack-back").click()
    expect(mobile_page).to_have_url(_account_url(account_id))


def test_randwisch_vom_linken_rand_f_mob_05(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Ein Wisch vom linken Rand loest die Zurueck-Navigation aus (F-MOB-05)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)
    _open_first_detail(mobile_page)
    expect(mobile_page).to_have_url(re.compile(rf"/konten/{account_id}/buchung/\d+$"))

    # Start innerhalb der Startzone, Ziel weit rechts -> Zurueck.
    _edge_swipe(mobile_page, start_x=8, end_x=220)
    expect(mobile_page).to_have_url(_account_url(account_id))


def test_randwisch_ausserhalb_der_zone_loest_nicht_aus_f_mob_05(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Ein Wisch ausserhalb der Startzone loest keine Navigation aus (F-MOB-05)."""

    account_id = demo_data[0]
    _open_account(mobile_page, e2e_server.base_url, account_id)
    before_url = mobile_page.url

    _edge_swipe(mobile_page, start_x=_EDGE_ZONE_MAX + 120, end_x=_EDGE_ZONE_MAX + 320)
    # Keine Navigation: die Ansicht bleibt unveraendert.
    assert mobile_page.url == before_url


def test_sichere_bereiche_kopf_und_listenende_f_mob_12(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Kopf und Listenende beruecksichtigen die sicheren Bereiche (F-MOB-12)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])

    header_classes = mobile_page.get_by_test_id("app-header").get_attribute("class") or ""
    assert "env(safe-area-inset-top)" in header_classes

    scroll_classes = mobile_page.get_by_test_id("transaction-scroll").get_attribute("class") or ""
    assert "env(safe-area-inset-bottom)" in scroll_classes
