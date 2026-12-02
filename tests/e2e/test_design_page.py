"""Browser-E2E-Test der Design-Uebersicht ``/design`` (T-128, F-DES-10).

Belegt in einem echten Browser gegen den echten Server, dass

1. die Seite ``/design`` im Entwicklungsmodus (``GET /api/app-info`` meldet
   ``dev_mode=true``, F-UI-05) den vollstaendigen Katalog in **Hell und Dunkel**
   rendert (F-DES-10): zwei Spalten nebeneinander, die rechte traegt die Klasse
   ``dark`` und zeigt dadurch die Dark-Farbtokens (F-DES-05), und
2. die Seite **ohne** Entwicklungsmodus nicht erreichbar ist - statt des
   Katalogs erscheint ein Hinweis mit Rueckweg.

Geprueft werden ausserdem die geforderten Zustandsbeispiele (Betrag positiv/
negativ/null, Bankkennzeichen mit Bild und Initialen, Ausloeser fuer Bottom-Sheet
und Menue) sowie die Touch-Groessen-Vorschau (F-MOB-02/03). Der Netzwerkwaechter
der Page-Fixtures (``tests/e2e/conftest.py``) meldet fremde Anfragen und
Konsolen-/Seitenfehler als Testfehler; es gibt keinen echten Bankzugriff
(D8, N-SEC-02).
"""

from __future__ import annotations

import json

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Vorgabefarben der Spalte "Hell" fuer ``--color-background`` (F-DES-05,
#: ``docs/design.md``).
LIGHT_BACKGROUND = "rgb(246, 246, 243)"  # #f6f6f3

#: Dark-Farbwerte derselben Variable unter der Klasse ``.dark`` (F-DES-05).
DARK_BACKGROUND = "rgb(19, 19, 16)"  # #131310

#: Globs der App-Info-Antwort, die den Entwicklungsmodus meldet.
_APP_INFO_GLOB = "**/api/app-info"


def _design_url(base_url: str) -> str:
    """Adresse der Designseite (D6, SPA-Fallback)."""

    return f"{base_url}/design"


def _background_color(locator) -> str:
    """Berechnete Hintergrundfarbe eines Farbfelds."""

    return str(locator.evaluate("el => getComputedStyle(el).backgroundColor"))


def test_design_rendert_komponenten_hell_und_dunkel(e2e_server, desktop_page: Page) -> None:
    """Mit ``dev_mode`` rendert ``/design`` den Katalog in Hell und Dunkel (F-DES-10).

    F-DES-10, F-DES-05 (Farbtokens), F-MOB-02/03 (Touch-Groessen-Vorschau).
    """

    # Vorgabe "hell" erzwingen, damit die linke Spalte die Light-Tokens zeigt
    # (F-DES-10); entspricht ``set_color_scheme`` aus ``tests/e2e/conftest.py``.
    desktop_page.emulate_media(color_scheme="light")
    desktop_page.goto(_design_url(e2e_server.base_url), wait_until="load")

    catalog = desktop_page.get_by_test_id("design-catalog")
    expect(catalog).to_be_visible()

    # Zwei Spalten nebeneinander; die rechte ist ueber die Klasse ``dark`` dunkel.
    light = desktop_page.get_by_test_id("design-light")
    dark = desktop_page.get_by_test_id("design-dark")
    expect(light).to_be_visible()
    expect(dark).to_be_visible()
    assert "dark" in (dark.get_attribute("class") or "").split()

    # Beide Spalten zeigen die Bereiche Farb-Tokens, Schriftstufen, Radien,
    # Abstaende, Komponenten und die Touch-Groessen-Vorschau.
    for heading in ("Farb-Tokens", "Schriftstufen", "Radien", "Abstaende", "Komponenten", "Touch-Groessen"):
        expect(light.get_by_text(heading, exact=False)).to_be_visible()
        expect(dark.get_by_text(heading, exact=False)).to_be_visible()

    # Zustandsbeispiele gemaess DoD.
    expect(light.get_by_text("Primaer", exact=True)).to_be_visible()
    expect(light.get_by_text("Deaktiviert", exact=False).first).to_be_visible()
    expect(light.get_by_text("Fokus", exact=True)).to_be_visible()
    expect(light.get_by_text("Ladeplatzhalter", exact=False)).to_be_visible()
    expect(light.get_by_text("Bankkennzeichen", exact=False)).to_be_visible()

    # Betrag positiv/negativ/null (Vorzeichen immer gesetzt, F-DES-05).
    amounts = light.locator(".amount-nums")
    texts = [amounts.nth(index).inner_text() for index in range(amounts.count())]
    assert any(text.startswith("+1.234,56") for text in texts), texts
    assert any(text.startswith("-50,00") for text in texts), texts

    # Bankkennzeichen mit Bild (data:-SVG, keine Fremdanfrage) und mit Initialen.
    expect(light.locator("img[alt='Beispielbank']")).to_be_visible()
    expect(light.get_by_text("DG", exact=True)).to_be_visible()
    expect(light.get_by_text("SP", exact=True)).to_be_visible()

    # Bottom-Sheet- und Menue-Ausloeser sind sichtbar.
    expect(light.get_by_role("button", name="Sheet oeffnen")).to_be_visible()
    expect(light.get_by_role("button", name="Weitere Aktionen")).to_be_visible()

    # Touch-Groessen-Vorschau (F-MOB-02/03).
    expect(light.get_by_text("Trefferflaeche 48 px")).to_be_visible()
    expect(light.get_by_text("Zeilenhoehe 64 px")).to_be_visible()

    # Die Klasse ``dark`` wirkt: dasselbe Tokens-Feld hat in der rechten Spalte
    # den Dark-Wert (F-DES-05).
    light_swatch = light.locator('[data-swatch="background"]')
    dark_swatch = dark.locator('[data-swatch="background"]')
    assert _background_color(light_swatch) == LIGHT_BACKGROUND
    assert _background_color(dark_swatch) == DARK_BACKGROUND


def test_design_ohne_dev_mode_nicht_erreichbar(e2e_server, desktop_page: Page) -> None:
    """Ohne ``dev_mode`` ist ``/design`` nicht erreichbar: Hinweis statt Katalog (F-DES-10).

    ``GET /api/app-info`` meldet hier ``dev_mode=false`` (wie ein Server ohne
    Entwicklungsmodus, vgl. ``tests/unit/test_dev_api.py``). Die Seite darf dann
    keinen Katalog zeigen, sondern einen Hinweis mit Rueckweg.
    """

    desktop_page.route(
        _APP_INFO_GLOB,
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({"version": "0.0.0", "dev_mode": False, "has_accounts": False}),
        ),
    )

    desktop_page.goto(_design_url(e2e_server.base_url), wait_until="load")

    expect(desktop_page.get_by_text("ist nur im Entwicklungsmodus verfuegbar", exact=False)).to_be_visible()
    expect(desktop_page.get_by_test_id("design-catalog")).to_have_count(0)
    expect(desktop_page.get_by_role("link", name="Zurueck zur Startseite")).to_be_visible()


def test_design_dialoge_und_konfliktdialog(e2e_server, desktop_page: Page) -> None:
    """``/design`` zeigt Dialog und Konfliktdialog mit beiden Staenden (F-CON-02, F-DES-10).

    Auf der Designseite (T-128, F-DES-10) stehen der generische Dialog-Baustein
    und der Konfliktdialog als Ausloeser. Der Test oeffnet beide im echten Browser
    gegen den echten Server:

    - der Dialog oeffnet sich als modales Fenster mit Titel und Aktionsleiste und
      schliesst per Escape (F-DES-03, F-MOB-12),
    - der Konfliktdialog nennt den Klartext 'Wurde zwischenzeitlich auf einem
      anderen Geraet geaendert' und zeigt je abweichendem Feld 'Ihr Stand' und
      'Aktueller Stand' nebeneinander sowie die beiden Auswahl-Schaltflaechen
      'Meinen Stand uebernehmen' und 'Aktuellen Stand behalten' (F-CON-02).

    Es gibt keinen Bankzugriff und keine echten Zugangsdaten (D8, N-SEC-01/02);
    der Netzwerk-/Fehlerwaechter der Page-Fixture bleibt aktiv.
    """

    desktop_page.emulate_media(color_scheme="light")
    desktop_page.goto(_design_url(e2e_server.base_url), wait_until="load")
    desktop_page.get_by_test_id("design-catalog").wait_for()

    light = desktop_page.get_by_test_id("design-light")
    expect(light.get_by_text("Dialoge", exact=True)).to_be_visible()

    # Generischer Dialog: Ausloeser oeffnet ein modales Fenster mit Titel und
    # Aktionsleiste; Escape schliesst es wieder (F-DES-03).
    light.get_by_role("button", name="Dialog oeffnen").click()
    dialog = desktop_page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("Beispiel-Dialog", exact=True)).to_be_visible()
    expect(dialog.get_by_role("button", name="Abbrechen")).to_be_visible()
    expect(dialog.get_by_role("button", name="Speichern")).to_be_visible()
    desktop_page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)

    # Konfliktdialog: Klartext, beide Staende je Feld und die beiden Auswahlen
    # (F-CON-02).
    light.get_by_role("button", name="Konflikt anzeigen").click()
    conflict = desktop_page.get_by_role("dialog")
    expect(conflict).to_be_visible()
    expect(
        conflict.get_by_text("Wurde zwischenzeitlich auf einem anderen Geraet geaendert.", exact=True)
    ).to_be_visible()

    # Zwei abweichende Felder, je "Ihr Stand" und "Aktueller Stand" (F-CON-02).
    expect(conflict.get_by_text("Ihr Stand", exact=True)).to_have_count(2)
    expect(conflict.get_by_text("Aktueller Stand", exact=True)).to_have_count(2)
    expect(conflict.get_by_text("Notiz", exact=True)).to_be_visible()
    expect(conflict.get_by_text("Externe Referenz", exact=True)).to_be_visible()
    expect(conflict.get_by_text("Rechnung geprueft.", exact=True)).to_be_visible()
    expect(conflict.get_by_text("Rechnung noch offen.", exact=True)).to_be_visible()
    expect(conflict.get_by_role("button", name="Meinen Stand uebernehmen")).to_be_visible()
    expect(conflict.get_by_role("button", name="Aktuellen Stand behalten")).to_be_visible()

    # "Aktuellen Stand behalten" schliesst den Dialog (Serverstand bleibt).
    conflict.get_by_role("button", name="Aktuellen Stand behalten").click()
    expect(conflict).to_have_count(0)
