"""M6-E2E der Import-Zuordnung und Vorlagen (T-156; F-IMP-03/05).

Prueft den Zuordnungsschritt des Import-Assistenten im echten Browser (Uvicorn,
ein Worker D3, Demo-Bestand F-UI-05) ueber das "..."-Menue der Listen-Toolbar
in der Kontoansicht:

- **F-IMP-03** Manuelle Zuordnung: Buchungstag und Betrag sind Pflicht; "Weiter"
  bleibt gesperrt, bis die Zuordnung vollstaendig ist.
- **F-IMP-03** Betrag aus getrennten Soll/Haben-Spalten samt Vorzeichenumkehr
  (Kreditkartenabrechnung).
- **F-IMP-05** Vorlage speichern und beim naechsten Import vorschlagen; das
  Anwenden stellt die gespeicherte Zuordnung wieder her.

Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und keine
echten Zugangsdaten (N-SEC-01/02). Der Netzwerk-/Konsolenwaechter der
Page-Fixtures prueft zusaetzlich fremde Anfragen und Fehler.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Erfundene CSV mit Kopfzeile und getrennten Soll/Haben-Spalten (F-IMP-03).
CSV_SOLL_HABEN = (
    "Datum;Soll;Haben;Gegenpartei;Zweck\n"
    "01.02.2024;12,34;;Muster GmbH;Einkauf\n"
    "02.02.2024;;50,00;Erika Musterfrau;Erstattung\n"
).encode("utf-8")

#: Vorlagenname des Tests (eindeutig, um den Vorschlag wiederzufinden).
TEMPLATE_NAME = "Test-Vorlage Soll-Haben"


def _open_import(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet den Import-Assistenten ueber das "..."-Menue der Kontoansicht (F-IMP-01)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(page.get_by_test_id("list-toolbar")).to_be_visible()
    page.get_by_test_id("toolbar-menu").click()
    page.get_by_role("menuitem", name="Datei importieren").click()
    expect(page.get_by_test_id("import-wizard")).to_be_visible()


def _upload_csv(page: Page) -> None:
    """Laedt die erfundene Soll/Haben-CSV und wechselt in den Zuordnungsschritt."""

    page.get_by_test_id("import-file-input").set_input_files(
        {"name": "konto.csv", "mimeType": "text/csv", "buffer": CSV_SOLL_HABEN}
    )
    expect(page.get_by_test_id("import-kind")).to_contain_text("CSV")
    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-step-mapping")).to_be_visible()


def _fill_split_mapping(page: Page) -> None:
    """Setzt eine vollstaendige Soll/Haben-Zuordnung inklusive Vorzeichenumkehr."""

    page.get_by_test_id("mapping-booking_date").fill("Datum")
    page.get_by_test_id("mapping-amount-mode-split").click()
    page.get_by_test_id("mapping-amount-soll").fill("Soll")
    page.get_by_test_id("mapping-amount-haben").fill("Haben")
    page.get_by_test_id("mapping-counterparty").fill("Gegenpartei")
    page.get_by_test_id("mapping-purpose").fill("Zweck")
    page.get_by_test_id("mapping-invert-sign").check()


def test_zuordnung_manuell_und_pflichtfeld_gate(e2e_server, demo_data, desktop_page: Page) -> None:
    """Weiter erst bei gueltiger Zuordnung; Pflichtfelder werden genannt (F-IMP-03)."""

    _open_import(desktop_page, e2e_server.base_url, demo_data[0])
    _upload_csv(desktop_page)

    # Zu Beginn fehlen Buchungstag und Betrag; "Weiter" ist gesperrt.
    expect(desktop_page.get_by_test_id("import-next")).to_be_disabled()
    expect(desktop_page.get_by_test_id("mapping-validation")).to_contain_text("Buchungstag")
    expect(desktop_page.get_by_test_id("mapping-validation")).to_contain_text("Betrag")

    # Nur der Buchungstag gesetzt: der Betrag fehlt weiterhin.
    desktop_page.get_by_test_id("mapping-booking_date").fill("Datum")
    expect(desktop_page.get_by_test_id("import-next")).to_be_disabled()

    # Einzelbetrag ergaenzt: die Zuordnung ist gueltig, "Weiter" wird frei.
    desktop_page.get_by_test_id("mapping-amount_cents").fill("Soll")
    expect(desktop_page.get_by_test_id("mapping-validation")).to_contain_text("vollstaendig")
    expect(desktop_page.get_by_test_id("import-next")).to_be_enabled()


def test_soll_haben_und_vorzeichenumkehr(e2e_server, demo_data, desktop_page: Page) -> None:
    """Betrag aus Soll/Haben-Spalten samt Vorzeichenumkehr (F-IMP-03)."""

    _open_import(desktop_page, e2e_server.base_url, demo_data[0])
    _upload_csv(desktop_page)

    # Umschalten auf Soll/Haben blendet beide Spaltenfelder ein.
    desktop_page.get_by_test_id("mapping-amount-mode-split").click()
    expect(desktop_page.get_by_test_id("mapping-amount-soll")).to_be_visible()
    expect(desktop_page.get_by_test_id("mapping-amount-haben")).to_be_visible()

    desktop_page.get_by_test_id("mapping-booking_date").fill("Datum")
    desktop_page.get_by_test_id("mapping-amount-soll").fill("Soll")
    # Nur eine Spalte gefuellt: der Betrag gilt noch nicht als vollstaendig.
    expect(desktop_page.get_by_test_id("import-next")).to_be_disabled()

    desktop_page.get_by_test_id("mapping-amount-haben").fill("Haben")
    desktop_page.get_by_test_id("mapping-invert-sign").check()
    expect(desktop_page.get_by_test_id("mapping-invert-sign")).to_be_checked()
    expect(desktop_page.get_by_test_id("mapping-validation")).to_contain_text("vollstaendig")
    expect(desktop_page.get_by_test_id("import-next")).to_be_enabled()


def test_vorlage_speichern_und_vorschlagen(e2e_server, demo_data, desktop_page: Page) -> None:
    """Vorlage speichern, beim naechsten Import vorgeschlagen und angewendet (F-IMP-05)."""

    account_id = demo_data[0]
    _open_import(desktop_page, e2e_server.base_url, account_id)
    _upload_csv(desktop_page)
    _fill_split_mapping(desktop_page)

    # Als Vorlage speichern (POST /api/import-templates).
    desktop_page.get_by_test_id("template-name").fill(TEMPLATE_NAME)
    desktop_page.get_by_test_id("template-save").click()
    expect(desktop_page.get_by_test_id("template-message")).to_contain_text("gespeichert")
    expect(desktop_page.get_by_test_id("template-select")).to_contain_text(TEMPLATE_NAME)

    # Assistent schliessen und fuer dasselbe Konto erneut oeffnen.
    desktop_page.get_by_role("button", name="Abbrechen").click()
    expect(desktop_page.get_by_test_id("import-wizard")).to_have_count(0)

    _open_import(desktop_page, e2e_server.base_url, account_id)
    _upload_csv(desktop_page)

    # Die gespeicherte Vorlage wird als Vorschlag gefuehrt (GET ?account_id=).
    template_select = desktop_page.get_by_test_id("template-select")
    expect(template_select).to_contain_text(TEMPLATE_NAME)

    # Anwenden stellt die gespeicherte Zuordnung wieder her (Soll/Haben + Umkehr).
    template_select.select_option(label=TEMPLATE_NAME)
    desktop_page.get_by_test_id("template-apply").click()
    expect(desktop_page.get_by_test_id("mapping-booking_date")).to_have_value("Datum")
    expect(desktop_page.get_by_test_id("mapping-amount-soll")).to_have_value("Soll")
    expect(desktop_page.get_by_test_id("mapping-amount-haben")).to_have_value("Haben")
    expect(desktop_page.get_by_test_id("mapping-invert-sign")).to_be_checked()
