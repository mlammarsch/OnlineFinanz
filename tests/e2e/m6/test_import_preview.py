"""M6-E2E der Import-Vorschau, Wiederherstellung und des Imports (T-158; F-IMP-06/07).

Prueft den Abschluss des Import-Assistenten im echten Browser (Uvicorn, ein
Worker D3, Demo-Bestand F-UI-05) ueber das "..."-Menue der Listen-Toolbar in der
Kontoansicht:

- **F-IMP-06** Neue CSV: Vorschau je Zeile mit Status "neu" und Zaehlern, Filter
  nach Status, Import ausfuehren und Ergebnis mit Laufstatus und Zaehlern; danach
  ist die Buchungsliste neu geladen (Invalidierung, F-UI-07).
- **F-DUP-02** Wiederholung derselben CSV: 0 neu, alle Zeilen "bereits vorhanden".
- **F-IMP-07** Eigenes JSON mit Notiz/Kennzeichen: die Wiederherstellungsoption
  erscheint nur, wenn die Datei solche Werte traegt, ist standardmaessig aus und
  setzt auf Wunsch die Kennzeichen bereits vorhandener Buchungen.
- **F-EXP-06** CSV-Roundtrip: Export (Standardprofil) -> Re-Import 0 neu.
- **F-IMP-06** Verdachtsdubletten sind nur ein Hinweis (eigene Zeile).

Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und keine
echten Zugangsdaten (N-SEC-01/02). Der Netzwerk-/Konsolenwaechter der
Page-Fixtures prueft zusaetzlich fremde Anfragen und Fehler.
"""

from __future__ import annotations

from datetime import date, timedelta

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Mapping der Test-CSV auf Buchungsfelder fuer die API-Aufrufe (F-IMP-03).
MAPPING_API: dict[str, str] = {
    "Datum": "booking_date",
    "Wertstellung": "value_date",
    "Betrag": "amount_cents",
    "Gegenpartei": "counterparty",
    "IBAN": "counterparty_iban",
    "Zweck": "purpose",
}


def _days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als TT.MM.JJJJ (bleibt im Standardzeitraum)."""

    return (date.today() - timedelta(days=days)).strftime("%d.%m.%Y")


#: Neue CSV mit zwei eindeutigen Zeilen (F-IMP-06).
CSV_NEU = (
    "Datum;Betrag;Gegenpartei;Zweck\n"
    f"{_days_ago(3)};-21,50;E2E Import GmbH;E2E-Import-Neu\n"
    f"{_days_ago(2)};99,00;E2E Import AG;E2E-Import-Gutschrift\n"
).encode("utf-8")

#: CSV mit allen Fingerprint-Feldern fuer den Export-Roundtrip (F-EXP-06).
CSV_ROUNDTRIP = (
    "Datum;Wertstellung;Betrag;Gegenpartei;IBAN;Zweck\n"
    f"{_days_ago(6)};{_days_ago(5)};-31,25;E2E Roundtrip GmbH;DE02120300000000202051;E2E-Roundtrip\n"
).encode("utf-8")


def _open_import(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet den Import-Assistenten ueber das "..."-Menue der Kontoansicht (F-IMP-01)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(page.get_by_test_id("list-toolbar")).to_be_visible()
    page.get_by_test_id("toolbar-menu").click()
    page.get_by_role("menuitem", name="Datei importieren").click()
    expect(page.get_by_test_id("import-wizard")).to_be_visible()


def _upload(page: Page, name: str, content: bytes, mime: str) -> None:
    """Laedt eine Datei in das Datei-Feld des Assistenten (F-IMP-01)."""

    page.get_by_test_id("import-file-input").set_input_files({"name": name, "mimeType": mime, "buffer": content})


def _csv_to_preview(page: Page, content: bytes) -> None:
    """Laedt eine einfache CSV, ordnet Buchungstag/Betrag/Gegenpartei/Zweck zu und oeffnet die Vorschau."""

    _upload(page, "konto.csv", content, "text/csv")
    expect(page.get_by_test_id("import-kind")).to_contain_text("CSV")
    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-step-mapping")).to_be_visible()

    page.get_by_test_id("mapping-booking_date").fill("Datum")
    page.get_by_test_id("mapping-amount_cents").fill("Betrag")
    page.get_by_test_id("mapping-counterparty").fill("Gegenpartei")
    page.get_by_test_id("mapping-purpose").fill("Zweck")
    expect(page.get_by_test_id("import-next")).to_be_enabled()

    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-preview-summary")).to_be_visible()


def _fill_full_mapping(page: Page) -> None:
    """Ordnet alle Fingerprint-Felder des eigenen CSV-Exports zu (F-EXP-06)."""

    page.get_by_test_id("mapping-booking_date").fill("Buchungstag")
    page.get_by_test_id("mapping-value_date").fill("Wertstellung")
    page.get_by_test_id("mapping-amount_cents").fill("Betrag")
    page.get_by_test_id("mapping-currency").fill("Waehrung")
    page.get_by_test_id("mapping-counterparty").fill("Gegenpartei")
    page.get_by_test_id("mapping-counterparty_iban").fill("IBAN Gegenpartei")
    page.get_by_test_id("mapping-purpose").fill("Verwendungszweck")
    expect(page.get_by_test_id("import-next")).to_be_enabled()


def _execute_import(page: Page) -> None:
    """Wechselt in den Import-Schritt, fuehrt aus und wartet auf das Ergebnis (F-IMP-06)."""

    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-execute")).to_be_visible()
    page.get_by_test_id("import-execute").click()
    expect(page.get_by_test_id("import-result-status")).to_be_visible()


def _import_csv_api(client: httpx.Client, account_id: int, content: bytes) -> None:
    """Importiert eine CSV ueber die echte Schnittstelle (F-IMP-01..04)."""

    detected = client.post("/api/import/detect", content=content)
    assert detected.status_code == 200, detected.text
    executed = client.post(
        "/api/import/execute",
        json={"token": detected.json()["token"], "account_id": account_id, "mapping": MAPPING_API},
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["new_count"] >= 1, executed.text


def _search(client: httpx.Client, query: str) -> list[dict]:
    """Sucht Buchungen ueber die API (F-SUC-01)."""

    response = client.get(
        "/api/search",
        params={"q": query, "scope": "all", "period": "365", "sort": "date", "direction": "desc"},
    )
    assert response.status_code == 200, response.text
    return list(response.json()["items"])


def test_csv_import_neu_vorschau_lauf_und_invalidierung(e2e_server, demo_data, desktop_page: Page) -> None:
    """Neue CSV: Vorschau, Zaehler, Import und neu geladene Liste (F-IMP-06)."""

    account_id = demo_data[0]
    _open_import(desktop_page, e2e_server.base_url, account_id)
    _csv_to_preview(desktop_page, CSV_NEU)

    # Zaehler und Zeilenstatus (F-IMP-06).
    expect(desktop_page.get_by_test_id("import-count-new")).to_contain_text("2")
    expect(desktop_page.get_by_test_id("import-count-existing")).to_contain_text("0")
    expect(desktop_page.get_by_test_id("import-count-suspected")).to_contain_text("0")
    rows = desktop_page.get_by_test_id("import-preview-row")
    expect(rows).to_have_count(2)
    expect(rows.first).to_have_attribute("data-status", "neu")

    # CSV traegt keine wiederherstellbaren Werte: keine Option (F-IMP-07).
    expect(desktop_page.get_by_test_id("import-restore-checkbox")).to_have_count(0)
    expect(desktop_page.get_by_test_id("import-restore-unavailable")).to_be_visible()

    # Import ausfuehren (F-IMP-06).
    _execute_import(desktop_page)
    expect(desktop_page.get_by_test_id("import-result-status")).to_contain_text("Erfolgreich")
    expect(desktop_page.get_by_test_id("import-result-new")).to_contain_text("2")
    expect(desktop_page.get_by_test_id("import-result-failed")).to_contain_text("0")

    # Assistent schliessen: Liste und Konten sind neu geladen (Invalidierung, F-UI-07).
    desktop_page.get_by_test_id("import-finish").click()
    expect(desktop_page.get_by_test_id("import-wizard")).to_have_count(0)
    expect(desktop_page.get_by_text("E2E-Import-Neu").first).to_be_visible()

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        assert len(_search(client, "E2E-Import")) == 2


def test_csv_wiederholung_null_neu_und_filter(e2e_server, demo_data, desktop_page: Page) -> None:
    """Wiederholung derselben CSV: 0 neu, alle vorhanden; Filter nach Status (F-DUP-02, F-IMP-06)."""

    account_id = demo_data[0]

    # Erster Import legt beide Zeilen an.
    _open_import(desktop_page, e2e_server.base_url, account_id)
    _csv_to_preview(desktop_page, CSV_NEU)
    _execute_import(desktop_page)
    expect(desktop_page.get_by_test_id("import-result-new")).to_contain_text("2")
    desktop_page.get_by_test_id("import-finish").click()
    expect(desktop_page.get_by_test_id("import-wizard")).to_have_count(0)

    # Zweiter Import derselben Datei: alle Zeilen sind bereits vorhanden (F-DUP-02).
    _open_import(desktop_page, e2e_server.base_url, account_id)
    _csv_to_preview(desktop_page, CSV_NEU)
    expect(desktop_page.get_by_test_id("import-count-new")).to_contain_text("0")
    expect(desktop_page.get_by_test_id("import-count-existing")).to_contain_text("2")
    expect(desktop_page.get_by_test_id("import-count-suspected")).to_contain_text("0")

    # Filter: "Neu" ist leer, "Bereits vorhanden" zeigt beide Zeilen (F-IMP-06).
    desktop_page.get_by_test_id("import-filter-neu").click()
    expect(desktop_page.get_by_test_id("import-preview-empty")).to_be_visible()
    desktop_page.get_by_test_id("import-filter-vorhanden").click()
    expect(desktop_page.get_by_test_id("import-preview-row")).to_have_count(2)

    _execute_import(desktop_page)
    expect(desktop_page.get_by_test_id("import-result-status")).to_contain_text("Erfolgreich")
    expect(desktop_page.get_by_test_id("import-result-new")).to_contain_text("0")
    expect(desktop_page.get_by_test_id("import-result-skipped")).to_contain_text("2")

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        assert len(_search(client, "E2E-Import")) == 2  # keine Dubletten


def test_eigenes_json_mit_wiederherstellung(e2e_server, demo_data, desktop_page: Page) -> None:
    """Eigenes JSON mit Notiz/Kennzeichen stellt vorhandene Buchungen wieder her (F-IMP-07)."""

    account_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        # Ausgangsbuchung anlegen und mit Notiz + Kennzeichen versehen.
        _import_csv_api(client, account_id, CSV_ROUNDTRIP)
        items = _search(client, "E2E-Roundtrip")
        assert len(items) == 1, items
        transaction_id = int(items[0]["id"])

        detail = client.get(f"/api/transactions/{transaction_id}").json()
        noted = client.put(
            f"/api/transactions/{transaction_id}/note",
            json={"text": "Wiederherstellungsnotiz", "version": detail["version"]},
        )
        assert noted.status_code == 200, noted.text
        checked = client.put(
            f"/api/transactions/{transaction_id}/checked",
            json={"value": True, "version": noted.json()["version"]},
        )
        assert checked.status_code == 200, checked.text

        # Eigenes JSON exportieren (traegt Notiz und Kennzeichen, F-EXP-04).
        exported = client.post(
            "/api/export",
            json={"format": "json", "scope": "account", "account_id": account_id, "period": "90"},
        )
        assert exported.status_code == 200, exported.text
        document = exported.content

        # Werte entfernen, damit die Wiederherstellung etwas zu tun hat.
        cleared = client.put(
            f"/api/transactions/{transaction_id}/note",
            json={"text": "", "version": checked.json()["version"]},
        )
        assert cleared.status_code == 200, cleared.text
        unchecked = client.put(
            f"/api/transactions/{transaction_id}/checked",
            json={"value": False, "version": cleared.json()["version"]},
        )
        assert unchecked.status_code == 200, unchecked.text

    # Import ueber die Oberflaeche: eigenes Format ohne Zuordnung (F-IMP-04).
    _open_import(desktop_page, e2e_server.base_url, account_id)
    _upload(desktop_page, "export.json", document, "application/json")
    expect(desktop_page.get_by_test_id("import-kind")).to_contain_text("Eigenes Format")
    desktop_page.get_by_test_id("import-next").click()
    expect(desktop_page.get_by_test_id("import-preview-summary")).to_be_visible()

    # Alle Zeilen sind bereits vorhanden; die Wiederherstellungsoption erscheint (F-IMP-07).
    expect(desktop_page.get_by_test_id("import-count-existing")).to_contain_text("1")
    expect(desktop_page.get_by_test_id("import-count-new")).to_contain_text("0")
    restore = desktop_page.get_by_test_id("import-restore-checkbox")
    expect(restore).to_be_visible()
    expect(restore).not_to_be_checked()  # Standard aus
    restore.check()

    _execute_import(desktop_page)
    expect(desktop_page.get_by_test_id("import-result-status")).to_contain_text("Erfolgreich")
    expect(desktop_page.get_by_test_id("import-result-new")).to_contain_text("0")

    # Die vorhandene Buchung traegt Notiz und Kennzeichen wieder (F-IMP-07).
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        restored = client.get(f"/api/transactions/{transaction_id}").json()
    assert restored["note"] == "Wiederherstellungsnotiz", restored
    assert restored["checked"] is True, restored


def test_csv_roundtrip_export_import_null_neu(e2e_server, demo_data, desktop_page: Page) -> None:
    """Export (Standardprofil) und Re-Import derselben CSV: 0 neu (F-EXP-06)."""

    account_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv_api(client, account_id, CSV_ROUNDTRIP)
        exported = client.post(
            "/api/export",
            json={"format": "csv", "scope": "account", "account_id": account_id, "period": "90"},
        )
        assert exported.status_code == 200, exported.text
        csv_content = exported.content
    assert b"Buchungstag" in csv_content, csv_content[:200]

    # Re-Import des Exports ueber die Oberflaeche mit allen Fingerprint-Feldern.
    _open_import(desktop_page, e2e_server.base_url, account_id)
    _upload(desktop_page, "export.csv", csv_content, "text/csv")
    expect(desktop_page.get_by_test_id("import-kind")).to_contain_text("CSV")
    desktop_page.get_by_test_id("import-next").click()
    expect(desktop_page.get_by_test_id("import-step-mapping")).to_be_visible()
    _fill_full_mapping(desktop_page)
    desktop_page.get_by_test_id("import-next").click()
    expect(desktop_page.get_by_test_id("import-preview-summary")).to_be_visible()

    expect(desktop_page.get_by_test_id("import-count-new")).to_contain_text("0")
    expect(desktop_page.get_by_test_id("import-count-existing")).to_contain_text("1")

    _execute_import(desktop_page)
    expect(desktop_page.get_by_test_id("import-result-status")).to_contain_text("Erfolgreich")
    expect(desktop_page.get_by_test_id("import-result-new")).to_contain_text("0")
