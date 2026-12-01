"""Browser-E2E der externen Referenz und des Konfliktdialogs im Detail (T-157).

Belegt im echten Browser (Uvicorn mit genau einem Worker D3, Fake-FinTS D8,
Demo-Bestand F-UI-05, Desktop-Viewport 1440x900):

- **F-ABS-05** Die externe Referenz der Einzelbuchung laesst sich bearbeiten
  (``PUT /api/transactions/{id}/external-ref`` mit Pflicht-Version); ein leerer
  Wert loescht sie (``null``), und der gesetzte Wert ist ueber die Suche
  auffindbar.
- **F-CON-02** Zwei Kontexte bearbeiten dieselbe Notiz: Der zweite Speichervorgang
  mit veralteter Version liefert 409; der Konfliktdialog zeigt **eigenen** und
  **aktuellen** Stand. Beide Wahlmoeglichkeiten werden geprueft - "Meinen Stand
  uebernehmen" sendet mit der aktuellen Version erneut, "Aktuellen Stand behalten"
  verwirft die Eingabe.
- **F-CON-01** "Notiz anhaengen" ergaenzt die Notiz atomar und ohne Konflikt.

Der Demo-Bestand liegt 2024 und faellt aus dem Standardzeitraum (365 Tage,
F-SUC-04); fuer deterministische Buchungen importiert die Fixture ueber die echte
Import-Schnittstelle (F-IMP-01/04) eine Buchung mit Buchungstag relativ zu heute.
Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und keine
echten Zugangsdaten (N-SEC-01/02). Der Netzwerk-/Konsolenwaechter der
Page-Fixtures prueft fremde Anfragen und Fehler; fuer den bewussten 409 gibt der
Test die erwartete Konsolenmeldung frei (:func:`allow_conflict_console`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect

pytestmark = pytest.mark.e2e

#: Mapping der Test-CSV-Spalten auf Buchungsfelder (F-IMP-03).
CSV_MAPPING: dict[str, str] = {
    "Datum": "booking_date",
    "Betrag": "amount_cents",
    "Gegenpartei": "counterparty",
    "Zweck": "purpose",
}

#: Suchbegriff, der genau die importierte Buchung trifft (F-SUC-01).
TERM = "Referenzprobe"

#: Desktop-Viewport nach D7 (1440x900).
DESKTOP_VIEWPORT = {"width": 1440, "height": 900}

#: Klartext des Konfliktdialogs (F-CON-02, `components/ui/ConflictDialog.tsx`).
CONFLICT_TEXT = "Wurde zwischenzeitlich auf einem anderen Geraet geaendert."


def _days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als TT.MM.JJJJ (bleibt im Standardzeitraum)."""

    return (date.today() - timedelta(days=days)).strftime("%d.%m.%Y")


#: Eine Giro-Buchung mit eindeutigem Zweck (F-IMP-04).
CSV_ONE = (f"Datum;Betrag;Gegenpartei;Zweck\n{_days_ago(4)};-33,10;Ref Firma;{TERM} Nachweis\n").encode("utf-8")


@dataclass(frozen=True)
class RefData:
    """Importierte Buchung und ihr Konto fuer die Referenz-/Konflikttests (F-IMP-04)."""

    giro_id: int
    transaction_id: int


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


def _detail(client: httpx.Client, transaction_id: int) -> dict:
    """Liest die Einzelbuchung (F-DET-01)."""

    response = client.get(f"/api/transactions/{transaction_id}")
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def ref_data(e2e_server, demo_data: list[int]) -> RefData:
    """Importiert eine deterministische Buchung relativ zu heute (F-IMP-04)."""

    giro_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv(client, giro_id, CSV_ONE)
        ids = _search_ids(client, TERM)
    assert len(ids) == 1, ids
    return RefData(giro_id=giro_id, transaction_id=ids[0])


def _detail_url(base_url: str, account_id: int, transaction_id: int) -> str:
    """Pfad der Detailroute fuer eine Einzelbuchung (D6)."""

    return f"{base_url}/konten/{account_id}/buchung/{transaction_id}"


def test_externe_referenz_setzen_und_suchen_f_abs_05(e2e_server, desktop_page: Page, ref_data: RefData) -> None:
    """Referenz setzen und per Suche finden (F-ABS-05, F-CON-02)."""

    page = desktop_page
    ref = f"REF-T157-{ref_data.transaction_id}"
    page.goto(_detail_url(e2e_server.base_url, ref_data.giro_id, ref_data.transaction_id), wait_until="load")

    field = page.get_by_label("Externe Referenz", exact=True)
    expect(field).to_be_visible()
    field.fill(ref)
    page.get_by_role("button", name="Referenz speichern").click()
    expect(page.get_by_text("ungespeichert")).to_have_count(0)

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        assert _detail(client, ref_data.transaction_id)["external_ref"] == ref

    # Der gesetzte Wert ist durchsuchbar (F-ABS-05): die Trefferliste findet ihn.
    page.goto(f"{e2e_server.base_url}/suche?q={ref}", wait_until="load")
    expect(page.get_by_test_id("search-results")).to_be_visible()
    expect(page.get_by_test_id("search-row")).to_have_count(1)


def test_externe_referenz_leeren_setzt_null_f_abs_05(e2e_server, desktop_page: Page, ref_data: RefData) -> None:
    """Ein leerer Entwurf loescht die Referenz (``null``, F-ABS-05)."""

    page = desktop_page
    base = e2e_server.base_url
    with httpx.Client(base_url=base, timeout=30.0) as client:
        # Vorbedingung: es gibt eine Referenz zum Loeschen.
        current = _detail(client, ref_data.transaction_id)
        response = client.put(
            f"/api/transactions/{ref_data.transaction_id}/external-ref",
            json={"value": "REF-T157-LOESCHEN", "version": current["version"]},
        )
        assert response.status_code == 200, response.text

    page.goto(_detail_url(base, ref_data.giro_id, ref_data.transaction_id), wait_until="load")
    field = page.get_by_label("Externe Referenz", exact=True)
    expect(field).to_have_value("REF-T157-LOESCHEN")
    field.fill("")
    page.get_by_role("button", name="Referenz speichern").click()

    with httpx.Client(base_url=base, timeout=30.0) as client:
        assert _detail(client, ref_data.transaction_id)["external_ref"] is None


def test_notiz_anhaengen_atomar_f_con_01(e2e_server, desktop_page: Page, ref_data: RefData) -> None:
    """Das Anhaengen ergaenzt die Notiz ohne Konflikt (F-CON-01)."""

    page = desktop_page
    base = e2e_server.base_url
    with httpx.Client(base_url=base, timeout=30.0) as client:
        _detail(client, ref_data.transaction_id)  # Bestand vorhanden.

    page.goto(_detail_url(base, ref_data.giro_id, ref_data.transaction_id), wait_until="load")
    note = page.get_by_label("Notiz", exact=True)
    expect(note).to_be_visible()
    note.fill("Anhang Alpha")
    page.get_by_role("button", name="Notiz anhaengen").click()
    expect(note).to_have_value("Anhang Alpha")

    with httpx.Client(base_url=base, timeout=30.0) as client:
        assert _detail(client, ref_data.transaction_id)["note"] == "Anhang Alpha"


def _open_detail(browser: Browser, url: str) -> tuple[BrowserContext, Page]:
    """Oeffnet eine zweite, unabhaengige Sitzung (eigener Kontext) auf der Detailroute."""

    context = browser.new_context(viewport=DESKTOP_VIEWPORT)
    page = context.new_page()
    page.goto(url, wait_until="load")
    expect(page.get_by_label("Notiz", exact=True)).to_be_visible()
    return context, page


def test_notiz_konflikt_meinen_stand_uebernehmen_f_con_02(
    e2e_server,
    browser: Browser,
    desktop_page: Page,
    allow_conflict_console,
    ref_data: RefData,
) -> None:
    """409 im Detail: Dialog zeigt beide Staende; "Meinen Stand uebernehmen" (F-CON-02)."""

    page_a = desktop_page
    base = e2e_server.base_url
    url = _detail_url(base, ref_data.giro_id, ref_data.transaction_id)

    page_a.goto(url, wait_until="load")
    note_a = page_a.get_by_label("Notiz", exact=True)
    expect(note_a).to_be_visible()
    mine = f"Entwurf A {ref_data.transaction_id}"
    other = f"Stand B {ref_data.transaction_id}"
    # A tippt zuerst: die Ansicht merkt sich die aktuelle Version (F-CON-02).
    note_a.fill(mine)

    # Kontext B aendert dieselbe Notiz (anderes Geraet) und speichert erfolgreich.
    context_b, page_b = _open_detail(browser, url)
    try:
        note_b = page_b.get_by_label("Notiz", exact=True)
        note_b.fill(other)
        with page_b.expect_response(
            lambda response: response.request.method == "PUT" and response.url.endswith("/note")
        ) as saved_b:
            page_b.get_by_role("button", name="Notiz speichern").click()
        assert saved_b.value.ok, saved_b.value.text()
        expect(page_b.get_by_text("ungespeichert")).to_have_count(0)

        with httpx.Client(base_url=base, timeout=30.0) as client:
            assert _detail(client, ref_data.transaction_id)["note"] == other

        # A speichert mit der veralteten Version -> 409 -> Konfliktdialog.
        page_a.get_by_role("button", name="Notiz speichern").click()
        dialog = page_a.get_by_role("dialog")
        expect(dialog.get_by_text(CONFLICT_TEXT)).to_be_visible()
        expect(dialog.get_by_text("Ihr Stand")).to_be_visible()
        expect(dialog.get_by_text("Aktueller Stand")).to_be_visible()
        expect(dialog.get_by_text(mine, exact=True)).to_be_visible()
        expect(dialog.get_by_text(other, exact=True)).to_be_visible()

        # "Meinen Stand uebernehmen": erneut mit der aktuellen Version senden.
        with page_a.expect_response(
            lambda response: response.request.method == "PUT" and response.url.endswith("/note")
        ) as saved_a:
            page_a.get_by_role("button", name="Meinen Stand uebernehmen").click()
        assert saved_a.value.ok, saved_a.value.text()
        expect(note_a).to_have_value(mine)

        with httpx.Client(base_url=base, timeout=30.0) as client:
            assert _detail(client, ref_data.transaction_id)["note"] == mine
    finally:
        context_b.close()


def test_notiz_konflikt_aktuellen_stand_behalten_f_con_02(
    e2e_server,
    browser: Browser,
    desktop_page: Page,
    allow_conflict_console,
    ref_data: RefData,
) -> None:
    """409 im Detail: "Aktuellen Stand behalten" verwirft die Eingabe (F-CON-02)."""

    page_a = desktop_page
    base = e2e_server.base_url
    url = _detail_url(base, ref_data.giro_id, ref_data.transaction_id)

    page_a.goto(url, wait_until="load")
    note_a = page_a.get_by_label("Notiz", exact=True)
    expect(note_a).to_be_visible()
    mine = f"Entwurf C {ref_data.transaction_id}"
    other = f"Stand D {ref_data.transaction_id}"
    note_a.fill(mine)

    context_b, page_b = _open_detail(browser, url)
    try:
        note_b = page_b.get_by_label("Notiz", exact=True)
        note_b.fill(other)
        with page_b.expect_response(
            lambda response: response.request.method == "PUT" and response.url.endswith("/note")
        ) as saved_b:
            page_b.get_by_role("button", name="Notiz speichern").click()
        assert saved_b.value.ok, saved_b.value.text()
        expect(page_b.get_by_text("ungespeichert")).to_have_count(0)

        page_a.get_by_role("button", name="Notiz speichern").click()
        expect(page_a.get_by_role("dialog").get_by_text(CONFLICT_TEXT)).to_be_visible()

        # "Aktuellen Stand behalten": die Eingabe wird verworfen, der Serverstand bleibt.
        page_a.get_by_role("button", name="Aktuellen Stand behalten").click()
        expect(page_a.get_by_text(CONFLICT_TEXT)).to_have_count(0)
        expect(note_a).to_have_value(other)

        with httpx.Client(base_url=base, timeout=30.0) as client:
            assert _detail(client, ref_data.transaction_id)["note"] == other
    finally:
        context_b.close()
