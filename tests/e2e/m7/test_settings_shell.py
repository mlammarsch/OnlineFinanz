"""Browser-E2E des Einstellungsbereichs (T-167, M7).

Oeffnet die Einstellungen ueber das Menue der Kontenliste und kehrt zurueck -
auf dem Desktop (1440x900) ueber die Seitenleiste, im Mobil-Viewport (390x844,
``has_touch``, ``is_mobile``; D7/F-MOB-15) als Stapel mit Zurueck-Schaltflaeche
und Browser-Zurueck (F-MOB-05).

Geprueft werden:

- der Ausloeser im Kontenkopf (``accounts-menu``) und der erste Eintrag
  "Einstellungen" der Registry aus T-167 (Desktop als Dropdown,
  Touch als Bottom-Sheet; F-MOB-06),
- die Einstellungsuebersicht mit der Unternavigation
  (``settings-nav``, F-UI-01),
- der Stapel im Mobil-Viewport: ein Abschnitt ist ein eigener Verlaufseintrag
  mit eigener Ueberschrift und Zurueck-Schaltflaeche (F-MOB-05),
- das Browser-Zurueck zur Kontenliste.

Der Netzwerk-/Konsolenwaechter der Page-Fixtures meldet fremde Anfragen und
Fehler als Testfehler; es gibt keinen Bankzugriff (D8, N-SEC-02).

Referenzierte Anforderungen: F-UI-01, F-MOB-05, F-MOB-06, F-MOB-09.
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Abschnitte der Unternavigation in Anzeigereihenfolge (F-UI-01).
_SECTIONS = ("Banken", "Bankfehler", "Gruppen", "Sitzungen", "Status")


def _open_settings_desktop(page: Page, base_url: str) -> None:
    """Oeffnet die Einstellungen ueber das Kontenkopf-Menue (F-MOB-06/09)."""

    page.goto(base_url, wait_until="load")
    trigger = page.get_by_test_id("accounts-menu")
    expect(trigger).to_be_visible()
    trigger.click()
    page.get_by_role("menuitem", name="Einstellungen", exact=True).click()


def test_einstellungen_desktop_seitenleiste_und_browser_zurueck(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Desktop: Menue -> Einstellungen, Unternavigation sichtbar, Zurueck (F-UI-01, F-MOB-05)."""

    assert demo_data, "Demo-Daten fehlen (F-UI-05)."
    page = desktop_page

    _open_settings_desktop(page, e2e_server.base_url)
    page.wait_for_url(re.compile(r"/einstellungen$"))
    expect(page.get_by_test_id("settings-shell")).to_be_visible()

    nav = page.get_by_test_id("settings-nav")
    expect(nav).to_be_visible()
    for section in _SECTIONS:
        expect(nav.get_by_role("link", name=section, exact=True)).to_be_visible()

    # Zurueck ueber die Verlaufstaste des Browsers (F-MOB-05).
    page.go_back()
    page.wait_for_url(re.compile(r"/$"))
    expect(page.get_by_role("region", name="Konten")).to_be_visible()


def test_einstellungen_mobil_stapel_und_zurueck(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Mobil: Bottom-Sheet -> Uebersicht -> Abschnitt -> Zurueck, Stapel (F-MOB-05/06)."""

    assert demo_data, "Demo-Daten fehlen (F-UI-05)."
    page = mobile_page

    page.goto(e2e_server.base_url, wait_until="load")
    expect(page.get_by_test_id("accounts-menu")).to_be_visible()
    page.get_by_test_id("accounts-menu").click()

    # Touch: das Menue ist ein Bottom-Sheet (F-MOB-06).
    sheet = page.get_by_role("dialog")
    expect(sheet).to_be_visible()
    sheet.get_by_role("button", name="Einstellungen", exact=True).click()

    page.wait_for_url(re.compile(r"/einstellungen$"))
    expect(page.get_by_test_id("settings-shell")).to_be_visible()

    nav = page.get_by_test_id("settings-nav")
    expect(nav).to_be_visible()
    for section in _SECTIONS:
        expect(nav.get_by_role("link", name=section, exact=True)).to_be_visible()

    # Ein Abschnitt ist ein eigener Stapelschritt mit eigener Ueberschrift
    # (F-MOB-05).
    nav.get_by_role("link", name="Bankfehler", exact=True).click()
    page.wait_for_url(re.compile(r"/einstellungen/bankfehler$"))
    expect(page.get_by_test_id("settings-back")).to_be_visible()
    expect(page.get_by_test_id("settings-title")).to_have_text("Bankfehler")

    # Zurueck-Schaltflaeche fuehrt zur Uebersicht.
    page.get_by_test_id("settings-back").click()
    page.wait_for_url(re.compile(r"/einstellungen$"))
    expect(page.get_by_test_id("settings-nav")).to_be_visible()

    # Browser-Zurueck fuehrt zur Kontenliste (F-MOB-05).
    page.go_back()
    page.wait_for_url(re.compile(r"/$"))
    expect(page.get_by_role("region", name="Konten")).to_be_visible()
