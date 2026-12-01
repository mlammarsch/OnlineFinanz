"""M6-E2E der Import-Formaterkennung (T-155; F-IMP-01/02/04).

Prueft den Import-Assistenten im echten Browser (Uvicorn, ein Worker D3,
Demo-Bestand F-UI-05) ueber das "..."-Menue der Listen-Toolbar in der
Kontoansicht:

- **F-IMP-01/02** CSV mit Semikolon in Windows-1252: Die Erkennung zeigt die Art
  "CSV" und die erkannten Werte (Kodierung ``cp1252``, Trennzeichen ``;``,
  Dezimalformat ``comma``, Datumsformat ``TT.MM.JJJJ``, Kopfzeile) samt
  Rohvorschau der ersten Zeilen.
- **F-IMP-02** Korrektur des Trennzeichens loest ein erneutes ``detect`` aus; die
  Antwort traegt das korrigierte Trennzeichen.
- **F-IMP-04** Eigenes JSON-Format: Die Art wird als "Eigenes Format" erkannt und
  der Assistent springt ohne Zuordnung zur Vorschau-Stufe.

Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und keine
echten Zugangsdaten (N-SEC-01/02). Der Netzwerk-/Konsolenwaechter der
Page-Fixtures prueft zusaetzlich fremde Anfragen und Fehler.
"""

from __future__ import annotations

import json

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Erfundene CSV in Windows-1252 mit Semikolon (F-IMP-01/02); der Umlaut ``ü``
#: ist in cp1252, nicht in UTF-8 darstellbar und erzwingt die Kodierungserkennung.
CSV_CP1252 = (
    "Datum;Betrag;Gegenpartei;Zweck\n"
    "01.02.2024;-12,34;Müller GmbH;Grünkohl\n"
    "02.02.2024;50,00;Erika Musterfrau;Erstattung\n"
).encode("cp1252")

#: Erfundenes eigenes JSON-Format (F-IMP-04); der Assistent prueft nur die
#: Erkennung, die Vorschau je Zeile folgt mit T-158.
OWN_JSON = json.dumps({"format": "finanzuebersicht", "version": 1, "transactions": []}).encode("utf-8")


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


def test_csv_semikolon_cp1252_erkannt(e2e_server, demo_data, desktop_page: Page) -> None:
    """CSV mit Semikolon in Windows-1252 wird samt Werten erkannt (F-IMP-01/02)."""

    _open_import(desktop_page, e2e_server.base_url, demo_data[0])
    _upload(desktop_page, "konto.csv", CSV_CP1252, "text/csv")

    expect(desktop_page.get_by_test_id("import-kind")).to_contain_text("CSV")
    expect(desktop_page.get_by_test_id("import-encoding")).to_have_value("cp1252")
    expect(desktop_page.get_by_test_id("import-delimiter")).to_have_value(";")
    expect(desktop_page.get_by_test_id("import-decimal")).to_have_value("comma")
    expect(desktop_page.get_by_test_id("import-date-format")).to_have_value("TT.MM.JJJJ")
    expect(desktop_page.get_by_test_id("import-header")).to_be_checked()

    preview = desktop_page.get_by_test_id("import-raw-preview")
    expect(preview).to_be_visible()
    expect(preview).to_contain_text("Datum")
    expect(preview).to_contain_text("Müller GmbH")


def test_korrektur_trennzeichen_loest_erneutes_detect_aus(e2e_server, demo_data, desktop_page: Page) -> None:
    """Die Korrektur des Trennzeichens loest ein erneutes detect aus (F-IMP-02)."""

    _open_import(desktop_page, e2e_server.base_url, demo_data[0])
    _upload(desktop_page, "konto.csv", CSV_CP1252, "text/csv")
    expect(desktop_page.get_by_test_id("import-delimiter")).to_have_value(";")

    delimiter = desktop_page.get_by_test_id("import-delimiter")
    with desktop_page.expect_response(
        lambda response: "/api/import/detect" in response.url and "delimiter=%2C" in response.url
    ) as info:
        delimiter.select_option(",")

    response = info.value
    assert response.status == 200, response.text()
    assert response.json()["csv"]["delimiter"] == ","
    expect(delimiter).to_have_value(",")


def test_eigenes_json_springt_zur_vorschau(
    e2e_server, demo_data, desktop_page: Page, allow_unprocessable_console
) -> None:
    """Eigenes JSON-Format ueberspringt die Zuordnung und springt zur Vorschau (F-IMP-04).

    Die Beispieldatei traegt keine Buchungen. Der Wechsel in die Vorschau loest
    daher ``POST /api/import/preview`` aus; je nach Serverzustand liefert das die
    leere Vorschau (200) oder einen vom UI als Klartext behandelten Fehler (422).
    Beide Faelle zeigen die Vorschau-Stufe und stuerzen nicht ab (der erwartete
    422-Konsoleneintrag ist ueber ``allow_unprocessable_console`` frei,
    Improve-Eintrag T-161).
    """

    _open_import(desktop_page, e2e_server.base_url, demo_data[0])
    _upload(desktop_page, "export.json", OWN_JSON, "application/json")

    expect(desktop_page.get_by_test_id("import-kind")).to_contain_text("Eigenes Format")
    # Die Schrittleiste laesst die Zuordnung aus (F-IMP-04).
    expect(desktop_page.get_by_test_id("import-stepbar")).to_contain_text("Vorschau")
    expect(desktop_page.get_by_test_id("import-stepbar")).not_to_contain_text("Zuordnung")

    desktop_page.get_by_test_id("import-next").click()
    expect(desktop_page.get_by_test_id("import-step-preview")).to_be_visible()
    assert desktop_page.get_by_test_id("import-step-mapping").count() == 0
