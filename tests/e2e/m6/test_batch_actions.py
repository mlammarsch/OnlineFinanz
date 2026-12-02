"""Browser-E2E der Auswahl-Detail- und Batch-Aktionen (T-154).

Prueft die Mehrfachauswahl im echten Browser (Uvicorn, ein Worker D3,
Fake-FinTS D8, Demo-Bestand F-UI-05):

- **F-DET-02** Der Detailbereich zeigt bei nicht leerer Auswahl ohne geoeffnete
  Einzelbuchung "Auswahl (n)" mit grosser Summe und den Aktionen aus F-SEL-03.
- **F-SEL-03, F-ABS-02** "Als geprueft" setzt das Kennzeichen auf die Auswahl;
  "Notiz anhaengen" ergaenzt die Notiz jeder gewaehlten Buchung.
- **F-CON-03, F-CON-02** Eine vorab per API erhoehte Version fuehrt beim
  ``note_set`` zu einem Konflikt je Buchung; der Rest wird geaendert, der
  Konflikt erscheint mit Klartext und laesst sich mit "Erneut auf aktuellen
  Stand anwenden" nachziehen.
- **F-SEL-03** Die Auswahl laesst sich als Markdown in die Zwischenablage
  kopieren und ueber den Export-Dialog (T-152, Umfang ``selection``) exportieren.
- **F-ABS-02** Eine vorgemerkte Buchung beim Abstimmen wird als Fehler mit
  Klartext gemeldet.
- **F-MOB-06** Im Touch-Modus oeffnen sich die Aktionen als Bottom-Sheet aus der
  Auswahlleiste; **F-DET-02** bleibt dabei der einzige Aktionsbereich.

Der Demo-Bestand liegt 2024 und faellt aus dem Standardzeitraum (365 Tage,
F-SUC-04); fuer deterministische Auswahlsummen importiert die Fixture ueber die
echte Import-Schnittstelle (F-IMP-01/04) Buchungen mit Buchungstagen relativ zu
heute. Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und
keine echten Zugangsdaten (N-SEC-01/02). Der Netzwerk-/Konsolenwaechter der
Page-Fixtures prueft zusaetzlich fremde Anfragen und Fehler; Zeilen werden
bereichsweise gescoped (Label-Duplikate Zeile/Detail).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Mapping der Test-CSV-Spalten auf Buchungsfelder (F-IMP-03).
CSV_MAPPING: dict[str, str] = {
    "Datum": "booking_date",
    "Betrag": "amount_cents",
    "Gegenpartei": "counterparty",
    "Zweck": "purpose",
}

#: Suchbegriff, der genau die importierten Auswahlbuchungen trifft (F-SUC-01).
TERM = "Batchprobe"
#: Suchbegriff der vorgemerkten Buchung (F-ABS-02).
PENDING_TERM = "Vormerkprobe"


def _days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als TT.MM.JJJJ (bleibt im Standardzeitraum)."""

    return (date.today() - timedelta(days=days)).strftime("%d.%m.%Y")


def _iso_days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als JJJJ-MM-TT (eigenes JSON, F-IMP-04)."""

    return (date.today() - timedelta(days=days)).isoformat()


#: Drei Giro-Buchungen mit eindeutigen Betraegen fuer die Auswahlbatch (F-SEL-03).
CSV_GIRO = (
    "Datum;Betrag;Gegenpartei;Zweck\n"
    f"{_days_ago(9)};-48,83;Batch Firma;{TERM} Miete\n"
    f"{_days_ago(6)};10,00;Batch Firma;{TERM} Gutschrift\n"
    f"{_days_ago(3)};-12,34;Batch Firma;{TERM} Einkauf\n"
).encode("utf-8")


@dataclass(frozen=True)
class BatchData:
    """Importierte Buchungen und ihr Konto fuer die Batch-Tests (F-IMP-04)."""

    giro_id: int
    ids: list[int]


def _import_csv(client: httpx.Client, account_id: int, content: bytes) -> None:
    """Importiert eine CSV ueber die echte Schnittstelle (F-IMP-01..04)."""

    detected = client.post("/api/import/detect", content=content)
    assert detected.status_code == 200, detected.text
    token = detected.json()["token"]
    executed = client.post(
        "/api/import/execute",
        json={"token": token, "account_id": account_id, "mapping": CSV_MAPPING},
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["new_count"] >= 1, executed.text


def _search_ids(client: httpx.Client, term: str) -> list[int]:
    """Liefert die IDs der Suchtreffer zum Begriff (F-SUC-01)."""

    response = client.get(
        "/api/search",
        params={"q": term, "scope": "all", "period": "365", "sort": "date", "direction": "desc"},
    )
    assert response.status_code == 200, response.text
    return [int(item["id"]) for item in response.json()["items"]]


@pytest.fixture
def batch_data(e2e_server, demo_data: list[int]) -> BatchData:
    """Importiert deterministische Auswahlbuchungen (F-IMP-04)."""

    giro_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv(client, giro_id, CSV_GIRO)
        ids = _search_ids(client, TERM)
    assert len(ids) == 3, ids
    return BatchData(giro_id=giro_id, ids=ids)


def _pending_document(account_id: int, account_name: str) -> dict[str, object]:
    """Baut ein eigenes JSON-Dokument mit genau einer vorgemerkten Buchung (F-IMP-04).

    Die CSV-Zuordnung kennt kein Status-Zielfeld (F-IMP-03); fuer die
    Fehlermeldung "Vorgemerkte Buchung beim Abstimmen" (F-ABS-02) wird die
    Vormerkung deshalb ueber das dokumentierte eigene JSON-Format importiert.
    Der Fingerprint wird beim Import gegen das Zielkonto neu berechnet.
    """

    return {
        "format": "finanzuebersicht",
        "version": 1,
        "created_at": "2026-11-26T10:41:13Z",
        "filter": {
            "scope": "account",
            "account_ids": [account_id],
            "group_ids": None,
            "transaction_ids": None,
            "search": None,
            "checked": None,
            "reconciled": None,
            "with_note": None,
        },
        "period": {"start": "2020-01-01", "end": "2030-12-31"},
        "accounts": [
            {
                "id": account_id,
                "name": account_name,
                "iban": None,
                "currency": "EUR",
                "account_type": "giro",
            }
        ],
        "transactions": [
            {
                "id": account_id * 1000 + 1,
                "account_id": account_id,
                "status": "vorgemerkt",
                "booking_date": _iso_days_ago(2),
                "value_date": None,
                "counterparty": PENDING_TERM,
                "counterparty_iban": None,
                "purpose": PENDING_TERM,
                "note": None,
                "checked": False,
                "checked_at": None,
                "checked_origin": None,
                "reconciled": False,
                "reconciled_at": None,
                "reconciled_origin": None,
                "origin": "json",
                "external_ref": None,
                "fingerprint": "0" * 64,
                "occurrence_index": 1,
                "merged": False,
                "amount": "-50.00",
                "currency": "EUR",
            }
        ],
    }


@pytest.fixture
def pending_data(e2e_server, demo_data: list[int]) -> int:
    """Importiert eine vorgemerkte Buchung relativ zu heute (F-IMP-04)."""

    giro_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        account_name = next(
            account["name"] for account in client.get("/api/accounts").json()["items"] if int(account["id"]) == giro_id
        )
        document = _pending_document(giro_id, account_name)
        detected = client.post("/api/import/detect", content=json.dumps(document).encode("utf-8"))
        assert detected.status_code == 200, detected.text
        assert detected.json()["kind"] == "own_json", detected.text
        executed = client.post(
            "/api/import/execute",
            json={"token": detected.json()["token"], "account_id": giro_id},
        )
        assert executed.status_code == 200, executed.text
        assert executed.json()["new_count"] == 1, executed.text
    return giro_id


def _open_search(page: Page, base_url: str, term: str, count: int) -> None:
    """Oeffnet die Trefferliste des Suchbegriffs und wartet auf die Zeilen (F-SUC-01)."""

    page.goto(f"{base_url}/suche?q={term}", wait_until="load")
    expect(page.get_by_test_id("search-results")).to_be_visible()
    expect(page.get_by_test_id("search-row")).to_have_count(count)


def _select_all(page: Page, count: int) -> None:
    """Waehlt die ganze aktuelle Liste ueber "Alle" (F-SEL-01)."""

    page.get_by_test_id("selection-all").click()
    expect(page.get_by_test_id("selection-count")).to_have_text(f"Auswahl ({count})")


def _select_first_row(page: Page) -> None:
    """Waehlt die erste Trefferzeile ueber ihr Kontrollkaestchen (F-SEL-01)."""

    row = page.get_by_test_id("search-row").first
    row.locator("label").click()
    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (1)")


def _read_download(download) -> str:  # type: ignore[no-untyped-def]
    """Liest den Inhalt eines Downloads als Text (UTF-8 mit/ohne BOM)."""

    path = download.path()
    assert path is not None, "Download wurde nicht abgelegt."
    return Path(path).read_text(encoding="utf-8-sig")


def test_detailbereich_und_geprueft_notiz_f_sel_03(e2e_server, desktop_page: Page, batch_data: BatchData) -> None:
    """Auswahl 3 -> Detailbereich, "Als geprueft", "Notiz anhaengen" (F-DET-02, F-SEL-03, F-ABS-02)."""

    page = desktop_page
    base = e2e_server.base_url
    _open_search(page, base, TERM, 3)
    _select_all(page, 3)

    # Detailbereich mit Kopf und Summe (F-DET-02).
    expect(page.get_by_test_id("selection-detail")).to_be_visible()
    expect(page.get_by_test_id("selection-detail-count")).to_have_text("Auswahl (3)")
    expect(page.get_by_test_id("selection-detail-sum")).to_contain_text("51,17")

    # "Als geprueft" setzt das Kennzeichen auf die Auswahl (F-SEL-03, F-ABS-02).
    page.get_by_test_id("batch-checked-set").click()
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("3 geaendert")

    # "Notiz anhaengen" ergaenzt die Notiz jeder gewaehlten Buchung (F-SEL-03).
    page.get_by_test_id("batch-note-input").fill("Batch-Notiz")
    page.get_by_test_id("batch-note-append").click()
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("3 geaendert")

    with httpx.Client(base_url=base, timeout=30.0) as client:
        for transaction_id in batch_data.ids:
            detail = client.get(f"/api/transactions/{transaction_id}").json()
            assert detail["checked"] is True, detail
            assert "Batch-Notiz" in (detail["note"] or ""), detail


def test_konflikt_note_set_und_wiederholung_f_con_03(e2e_server, desktop_page: Page, batch_data: BatchData) -> None:
    """note_set meldet einen Konflikt je Buchung; Wiederholung zieht nach (F-CON-02/03)."""

    page = desktop_page
    base = e2e_server.base_url
    _open_search(page, base, TERM, 3)
    _select_all(page, 3)

    # Version einer Buchung per API erhoehen: die Auswahl kennt nur den alten Stand.
    stale_id = batch_data.ids[0]
    with httpx.Client(base_url=base, timeout=30.0) as client:
        bumped = client.put(f"/api/transactions/{stale_id}/checked", json={"value": True})
        assert bumped.status_code == 200, bumped.text
        current_version = int(bumped.json()["version"])

    page.get_by_test_id("batch-note-input").fill("Konfliktnotiz")
    page.get_by_test_id("batch-note-set").click()

    # Zwei Buchungen geaendert, die erhoehte meldet einen Konflikt (F-CON-03).
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("2 geaendert")
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("1 Konflikte")
    expect(page.get_by_test_id("batch-result-conflicts")).to_contain_text(str(stale_id))

    # Wiederholung auf den aktuellen Stand: nur die Konfliktzeile wird nachgezogen.
    page.get_by_test_id("batch-retry").click()
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("1 geaendert")

    with httpx.Client(base_url=base, timeout=30.0) as client:
        detail = client.get(f"/api/transactions/{stale_id}").json()
        assert detail["note"] == "Konfliktnotiz", detail
        assert int(detail["version"]) > current_version, detail


def test_auswahl_markdown_kopieren_f_sel_03(e2e_server, desktop_page: Page, batch_data: BatchData) -> None:
    """Die Auswahl als Markdown in die Zwischenablage kopieren (F-SEL-03)."""

    page = desktop_page
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    _open_search(page, e2e_server.base_url, TERM, 3)
    _select_all(page, 3)

    page.get_by_test_id("batch-copy-md").click()
    expect(page.get_by_test_id("batch-copy-message")).to_contain_text("Zwischenablage")

    clipboard = page.evaluate("() => navigator.clipboard.readText()")
    assert clipboard.startswith("# Export:"), clipboard[:80]
    assert "Batchprobe" in clipboard, clipboard


def test_auswahl_export_scope_selection_f_sel_03(e2e_server, desktop_page: Page, batch_data: BatchData) -> None:
    """Exportieren der Auswahl ueber den Export-Dialog (F-SEL-03)."""

    page = desktop_page
    _open_search(page, e2e_server.base_url, TERM, 3)
    _select_all(page, 3)

    page.get_by_test_id("batch-export").click()
    expect(page.get_by_test_id("export-scope")).to_contain_text("Auswahl (3)")
    page.get_by_test_id("export-format-json").click()

    with page.expect_download() as info:
        page.get_by_test_id("export-download").click()
    document = json.loads(_read_download(info.value))

    assert document["filter"]["scope"] == "selection"
    exported = {int(transaction["id"]) for transaction in document["transactions"]}
    assert exported == set(batch_data.ids), (exported, batch_data.ids)


def test_vorgemerkt_abstimmen_als_fehler_f_abs_02(e2e_server, desktop_page: Page, pending_data: int) -> None:
    """Eine vorgemerkte Buchung beim Abstimmen wird als Fehler mit Klartext gemeldet (F-ABS-02)."""

    page = desktop_page
    base = e2e_server.base_url
    _open_search(page, base, PENDING_TERM, 1)
    _select_first_row(page)

    page.get_by_test_id("batch-reconciled-set").click()
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("1 Fehler")
    expect(page.get_by_test_id("batch-result-errors")).to_contain_text("abstimmen")


def test_touch_aktionen_als_bottom_sheet_f_mob_06(e2e_server, mobile_page: Page, batch_data: BatchData) -> None:
    """Im Touch-Modus oeffnen die Aktionen als Bottom-Sheet aus der Leiste (F-MOB-06, F-DET-02)."""

    page = mobile_page
    _open_search(page, e2e_server.base_url, TERM, 3)
    _select_first_row(page)

    # Ohne Einzelbuchung zeigt der Detailbereich im Touch-Modus nur den Hinweis,
    # nicht die Aktionen (kein zweiter Aktionsbereich, F-DET-02).
    expect(page.get_by_test_id("batch-actions")).to_have_count(0)

    page.get_by_test_id("selection-actions").click()
    expect(page.get_by_test_id("batch-actions")).to_be_visible()
    page.get_by_test_id("batch-checked-set").click()
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("1 geaendert")
