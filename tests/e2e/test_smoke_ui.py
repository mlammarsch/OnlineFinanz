"""Browser-Smoke-Tests der Startseite (T-122, D7, D6).

Belegt, dass die Startseite im **Desktop-Viewport (1440x900)** und im **mobilen
Viewport (390x844 mit Touch)** laedt und die App-Ueberschrift rendert. Der
Netzwerkwaechter der Page-Fixtures meldet dabei Konsolenfehler, Seitenfehler und
Anfragen an fremde Hosts als Testfehler.

Anforderungen: F-UI-01 (Grundlayout der Startseite), F-MOB-15 (mobile Ansicht),
F-UI-05 (Demo-Daten laden), Review-Checkliste AGENTS.md (keine Anfragen an fremde
Server, keine Funktion nur per Mouseover - hier noch nicht beruehrt). Es gibt
keinen echten Bankzugriff (D8, N-SEC-02).
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

_TITLE = "Finanzuebersicht"


def test_startseite_desktop_laedt(e2e_server, desktop_page: Page) -> None:
    """Die Startseite laedt im Desktop-Viewport (1440x900) ohne Fehler (F-UI-01)."""

    assert desktop_page.viewport_size == {"width": 1440, "height": 900}
    desktop_page.goto(e2e_server.base_url, wait_until="load")
    # Die SPA ist eingebunden (Wurzelelement gefuellt) und zeigt den App-Titel.
    expect(desktop_page.locator("#root")).not_to_be_empty()
    expect(desktop_page.locator("body")).to_contain_text(_TITLE)
    # Der Waechter prueft beim Teardown: keine fremden Anfragen, keine Konsolenfehler.


def test_startseite_mobil_laedt(e2e_server, mobile_page: Page) -> None:
    """Die Startseite laedt im mobilen Viewport mit Touch (390x844) (F-MOB-15)."""

    assert mobile_page.viewport_size == {"width": 390, "height": 844}
    mobile_page.goto(e2e_server.base_url, wait_until="load")
    expect(mobile_page.locator("#root")).not_to_be_empty()
    expect(mobile_page.locator("body")).to_contain_text(_TITLE)
    # has_touch: der Browser meldet eine Beruehrungsflaeche (D7).
    assert mobile_page.evaluate("navigator.maxTouchPoints") > 0


def test_demo_daten_und_startseite(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Demo-Daten laden (F-UI-05) und die Startseite danach ohne Fehler rendern."""

    assert demo_data, "Der Demo-Bestand enthaelt mindestens ein Konto."
    desktop_page.goto(e2e_server.base_url, wait_until="load")
    expect(desktop_page.locator("#root")).not_to_be_empty()
    expect(desktop_page.locator("body")).to_contain_text(_TITLE)
