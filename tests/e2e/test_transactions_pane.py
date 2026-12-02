"""Browser-E2E der Buchungsliste (T-129, F-BUC-01..05, F-MOB-03, F-DES-05).

Die Tests fahren das gebaute Frontend gegen einen Uvicorn-Prozess mit
Demo-Bestand (``demo_data``, F-UI-05) und pruefen die Anzeige der Buchungsliste:

- **F-BUC-01** Kopf: Bankkennzeichen/Name, Saldo gross, Tab "Buchungen".
- **F-BUC-02** Bereich "Vorgemerkte Buchungen" mit Summe und Saldo inkl. Vormerkungen.
- **F-BUC-03** Tageskopf: Datum (TT.MM.JJJJ), Tagessumme in Klammern, Saldo am Tagesende.
- **F-BUC-04** Zeile: Checkbox (lokaler Auswahlzustand), Statusmarke, Gegenpartei
  halbfett, Verwendungszweck einzeilig gekuerzt, Betrag (Vorzeichen/Farbe, nie
  gekuerzt), Klick navigiert zur Detailroute.
- **F-BUC-05** Gruppenansicht mit Kontokennzeichnung je Zeile.
- **F-MOB-03** Buchungszeile im Touch-Modus mindestens 64 px hoch.

Der Demo-Bestand liegt 2024 und faellt aus dem Standardzeitraum (365 Tage,
F-SUC-04); die Listen werden daher mit ``?period=all`` geoeffnet. Der
Netzwerkwaechter der Page-Fixtures meldet fremde Anfragen und Konsolenfehler als
Testfehler. Es gibt keinen echten Bankzugriff (D8, N-SEC-02).
"""

from __future__ import annotations

import re

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

# Demo-Kontonamen aus backend/finue/demo.py (rein erfunden).
GIROKONTO = "Demo Girokonto"
GRUPPE = "Demo-Gruppe"


def _open_account(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet die Buchungsliste eines Kontos und wartet auf den Kopf (F-BUC-01)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()


def test_kopf_vormerkungen_und_tagesgruppen(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Kopf, Vormerkungen und Tagesgruppen der Buchungsliste (F-BUC-01..03)."""

    account_id = demo_data[0]
    _open_account(desktop_page, e2e_server.base_url, account_id)

    # Kopf (F-BUC-01): Name, Saldo gross mit Vorzeichen, Tab "Buchungen".
    head = desktop_page.get_by_test_id("transactions-head")
    expect(head).to_contain_text(GIROKONTO)
    expect(head).to_contain_text("Buchungen")
    balance = desktop_page.get_by_test_id("head-balance")
    expect(balance).to_be_visible()
    assert re.match(r"^[+-]\d", balance.inner_text().strip()), balance.inner_text()

    # Vorgemerkungen (F-BUC-02): Bereich mit Summe und Saldo inkl. Vormerkungen.
    pending = desktop_page.get_by_test_id("pending-section")
    expect(pending).to_be_visible()
    expect(pending).to_contain_text("Vorgemerkte Buchungen")
    expect(desktop_page.get_by_test_id("pending-sum")).to_be_visible()
    expect(desktop_page.get_by_test_id("pending-balance")).to_be_visible()
    expect(pending.get_by_test_id("transaction-row").first).to_be_visible()

    # Tagesgruppe (F-BUC-03): Datum, Tagessumme in Klammern, Saldo Tagesende.
    first_day = desktop_page.get_by_test_id("day-group").first
    expect(first_day).to_be_visible()
    day_date = first_day.get_by_test_id("day-date").inner_text().strip()
    assert re.match(r"^\d{2}\.\d{2}\.\d{4}$", day_date), day_date
    day_sum = first_day.get_by_test_id("day-sum").inner_text().strip()
    assert re.match(r"^\(.*\)$", day_sum), day_sum
    expect(first_day.get_by_test_id("day-balance")).to_be_visible()


def test_zeile_aufbau_betragsfarbe_und_kuerzung(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Zeilenaufbau, Betrags-Vorzeichen/Farbe und Kuerzung (F-BUC-04, F-DES-05)."""

    _open_account(desktop_page, e2e_server.base_url, demo_data[0])

    row = desktop_page.get_by_test_id("transaction-row").first
    expect(row).to_be_visible()

    # Gegenpartei halbfett (F-BUC-04): die Hauptbeschriftung traegt font-semibold.
    counterparty = row.locator("button span.font-semibold").first
    expect(counterparty).to_be_visible()

    # Betrag: Vorzeichen und Farbe stimmen ueberein und der Betrag ist nicht gekuerzt.
    amount = row.locator(".amount-nums").first
    text = amount.inner_text().strip()
    classes = amount.get_attribute("class") or ""
    if text.startswith("-"):
        assert "text-error" in classes, classes
    else:
        assert "text-success" in classes, classes
    assert amount.evaluate("el => getComputedStyle(el).whiteSpace") == "nowrap"

    # Verwendungszweck einzeilig gekuerzt (F-BUC-04).
    purpose = row.get_by_test_id("row-purpose")
    style = purpose.evaluate(
        "el => { const s = getComputedStyle(el); return s.whiteSpace + '|' + s.textOverflow + '|' + s.overflow; }"
    )
    assert style == "nowrap|ellipsis|hidden", style


def test_checkbox_haelt_lokalen_auswahlzustand(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Zeilen-Checkbox haelt lokalen Auswahlzustand, ohne zu navigieren (F-BUC-04)."""

    _open_account(desktop_page, e2e_server.base_url, demo_data[0])

    row = desktop_page.get_by_test_id("transaction-row").first
    checkbox = row.locator('input[type="checkbox"]')
    expect(checkbox).not_to_be_checked()

    url_before = desktop_page.url
    row.locator("label").first.click()
    expect(checkbox).to_be_checked()

    # Kein Navigieren beim Setzen des Zustands. Seit M6 (F-SEL-01) erscheint
    # dabei die Auswahlleiste und zaehlt die Auswahl.
    assert desktop_page.url == url_before
    expect(desktop_page.get_by_test_id("selection-bar")).to_be_visible()
    expect(desktop_page.get_by_test_id("selection-count")).to_have_text("Auswahl (1)")


def test_klick_auf_zeile_navigiert_zur_detailroute(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Ein Klick auf die Zeilenflaeche oeffnet die Detailroute (F-BUC-04, F-UI-01)."""

    account_id = demo_data[0]
    _open_account(desktop_page, e2e_server.base_url, account_id)

    row = desktop_page.get_by_test_id("transaction-row").first
    row.locator("button").first.click()
    expect(desktop_page).to_have_url(re.compile(rf"/konten/{account_id}/buchung/\d+$"))


def test_zeile_touch_mindestens_64_px(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Die Zeile ist im Touch-Modus mindestens 64 px hoch (F-MOB-03)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])

    row = mobile_page.get_by_test_id("transaction-row").first
    expect(row).to_be_visible()
    box = row.bounding_box()
    assert box is not None, "Die Zeile hat keine Bounding-Box."
    assert box["height"] >= 64, box


def test_gruppenansicht_mit_kontokennzeichnung(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Gruppenansicht nutzt dieselbe Liste mit Kontokennzeichnung je Zeile (F-BUC-05)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        groups = client.get("/api/groups").json()["items"]
    assert groups, "Der Demo-Bestand enthaelt mindestens eine Gruppe."
    group_id = int(groups[0]["id"])

    desktop_page.goto(f"{e2e_server.base_url}/gruppen/{group_id}?period=all", wait_until="load")
    head = desktop_page.get_by_test_id("transactions-head")
    expect(head).to_be_visible()
    expect(head).to_contain_text(GRUPPE)

    account_tag = desktop_page.get_by_test_id("transaction-row").first.get_by_test_id("row-account")
    expect(account_tag).to_be_visible()
    assert account_tag.inner_text().strip().startswith("Demo ")
