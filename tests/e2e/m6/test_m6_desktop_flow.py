"""M6-Browser-E2E des kompletten Desktop-Fachablaufs (T-159, G-007, M6).

Der Test faehrt das **gebaute** Frontend gegen einen echten Uvicorn-Prozess mit
genau einem Worker (D3, ``e2e_server``, ``FINUE_DEV_MODE=1``, D6) und deckt die
Definition of Done von T-159 ab: den vollstaendigen M6-Fachablauf fuer den
Desktop (1440x900, D7).

Abgedeckte Schritte (DoD T-159):

- ``test_desktop_fachablauf_...`` (der komplette Ablauf in einer Sitzung):
  Konto oeffnen (F-UI-01, F-BUC-01) -> Filter "nicht abgestimmt" (F-ABS-03/04)
  -> Suche (F-SUC-01) -> "Alle auswaehlen" (F-SEL-01) -> "abgestimmt" setzen
  (F-SEL-03, F-ABS-02) -> Abstimmungskopf aktualisiert (F-ABS-03) -> Auswahl als
  Markdown kopieren (F-SEL-03, F-EXP-05) -> Export CSV (F-EXP-01/02/03) ->
  Re-Import **derselben** Datei im Import-Assistenten mit **0 neu** (F-EXP-06,
  F-DUP-02, F-IMP-01/03/04/06). Am Ende Bildschirmfotos nach
  ``artifacts/M6-desktop-{light,dark}.png`` (F-UI-02, F-DES-10).
- ``test_batch_sync_text_tan_...``: Batch-Sync mit Text-TAN; ein zweiter
  Browserkontext sieht den TAN-Dialog und schliesst ihn nach der Antwort in A
  (F-SYN-01/02/04/07, F-UI-07). Leckage-Scan: PIN und TAN liegen in keiner URL,
  keinem ``localStorage`` und keinem ``sessionStorage`` (N-SEC-01/02).
- ``test_notiz_konflikt_...``: Notizkonflikt zwischen zwei Kontexten mit dem
  Konfliktdialog (F-CON-02, F-ABS-05, F-DET-01).

Der Demo-Bestand liegt 2024 und faellt aus dem Standardzeitraum (365 Tage,
F-SUC-04); fuer deterministische Buchungen importiert die Fixture ueber die
echte Import-Schnittstelle (F-IMP-01/04) Buchungen mit Buchungstagen relativ zu
heute. Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und
keine echten Zugangsdaten (D8, N-SEC-01/02). Der Netzwerk-/Konsolenwaechter der
Page-Fixtures meldet fremde Anfragen und unerwartete Konsolen-/Seitenfehler als
Testfehler; fuer den bewussten 409 des Notizkonflikts gibt der Test die erwartete
Meldung frei (:func:`allow_conflict_console`, Improve-Eintrag T-130).
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect

pytestmark = pytest.mark.e2e

_REPO_ROOT = Path(__file__).resolve().parents[3]

#: Zielverzeichnis der Bildschirmfotos (T-159, F-UI-02/F-DES-10).
ARTIFACTS_DIR = _REPO_ROOT / "projects" / "finanzuebersicht" / "artifacts"

#: Desktop-Viewport nach D7 (1440x900).
DESKTOP_VIEWPORT = {"width": 1440, "height": 900}

#: Mapping der Test-CSV-Spalten auf Buchungsfelder fuer die API-Importe (F-IMP-03).
CSV_MAPPING: dict[str, str] = {
    "Datum": "booking_date",
    "Betrag": "amount_cents",
    "Gegenpartei": "counterparty",
    "Zweck": "purpose",
}

#: Suchbegriff, der genau die importierten Ablaufbuchungen trifft (F-SUC-01).
TERM = "M6 Ablauf"
#: Suchbegriff der Konfliktbuchung (F-CON-02).
CONFLICT_TERM = "M6 Konflikt"

#: Klartext des Konfliktdialogs (F-CON-02, ``components/ui/ConflictDialog.tsx``).
CONFLICT_TEXT = "Wurde zwischenzeitlich auf einem anderen Geraet geaendert."

#: Formell gueltige, frei erfundene IBAN des ``sync_tan``-Skripts (D8).
SYNC_IBAN = "DE41500105170123456789"
SYNC_ACCOUNT_NAME = "Erfundenes Girokonto"
#: Erfundene, gut unterscheidbare PIN/TAN der Fake-Skripte; nur im Anstoss bzw.
#: im TAN-Feld, nie in URL oder Speicher (N-SEC-01/02).
FAKE_PIN = "135790"
FAKE_TAN = "246801"


# ------------------------------------------------------------------ Hilfsmittel


def _days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als TT.MM.JJJJ (bleibt im Standardzeitraum)."""

    return (date.today() - timedelta(days=days)).strftime("%d.%m.%Y")


#: Drei Giro-Buchungen mit eindeutigen Betraegen fuer den Desktop-Fachablauf
#: (F-IMP-04); Buchungstage relativ zu heute bleiben im Standardzeitraum.
CSV_GIRO = (
    "Datum;Betrag;Gegenpartei;Zweck\n"
    f"{_days_ago(9)};-48,83;M6 Firma;{TERM} Miete\n"
    f"{_days_ago(6)};10,00;M6 Firma;{TERM} Gutschrift\n"
    f"{_days_ago(3)};-12,34;M6 Firma;{TERM} Einkauf\n"
).encode("utf-8")

#: Eine Giro-Buchung mit eindeutigem Zweck fuer den Notizkonflikt (F-CON-02).
CSV_CONFLICT = (f"Datum;Betrag;Gegenpartei;Zweck\n{_days_ago(4)};-33,10;M6 Firma;{CONFLICT_TERM} Nachweis\n").encode(
    "utf-8"
)


@dataclass(frozen=True)
class FlowData:
    """Importierte Buchungen und ihr Konto fuer den Desktop-Fachablauf."""

    giro_id: int
    ids: list[int]


def _import_csv(client: httpx.Client, account_id: int, content: bytes) -> None:
    """Importiert eine CSV ueber die echte Schnittstelle (F-IMP-01..04)."""

    detected = client.post("/api/import/detect", content=content)
    assert detected.status_code == 200, detected.text
    executed = client.post(
        "/api/import/execute",
        json={"token": detected.json()["token"], "account_id": account_id, "mapping": CSV_MAPPING},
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
def flow_data(e2e_server, demo_data: list[int]) -> FlowData:
    """Importiert drei deterministische Buchungen in das Demo-Girokonto (F-IMP-04)."""

    giro_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv(client, giro_id, CSV_GIRO)
        ids = _search_ids(client, TERM)
    assert len(ids) == 3, ids
    return FlowData(giro_id=giro_id, ids=ids)


def _unreconciled_label(count: int) -> str:
    """Deutsche Benennung der nicht abgestimmten Buchungen (wie die UI, F-ABS-03)."""

    return "1 Buchung" if count == 1 else f"{count} Buchungen"


def _open_account(page: Page, base_url: str, account_id: int, query: str = "period=all") -> None:
    """Oeffnet die Buchungsliste eines Kontos und wartet auf den Kopf (F-BUC-01)."""

    page.goto(f"{base_url}/konten/{account_id}?{query}", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()


def _expand_reconciliation(page: Page) -> None:
    """Klappt den Abstimmungskopf auf (F-ABS-03)."""

    page.get_by_test_id("reconciliation-toggle").click()
    expect(page.get_by_test_id("reconciliation-reconciled-balance")).to_be_visible()


def _clipboard(page: Page) -> str:
    """Liest den Text der Zwischenablage (Berechtigung vorher erteilen, F-EXP-05)."""

    return str(page.evaluate("() => navigator.clipboard.readText()"))


# ------------------------------------------------------------------ CSV-Export


def _open_batch_export(page: Page) -> None:
    """Oeffnet den Export-Dialog fuer die Auswahl ueber die Batch-Aktionen (F-EXP-01)."""

    page.get_by_test_id("batch-export").click()
    expect(page.get_by_test_id("export-scope")).to_contain_text("Auswahl")


def _download_csv(page: Page) -> tuple[str, bytes]:
    """Waehlt CSV, laedt die Datei herunter und liefert (Dateiname, Bytes) (F-EXP-02)."""

    page.get_by_test_id("export-format-csv").click()
    with page.expect_download() as info:
        page.get_by_test_id("export-download").click()
    download = info.value
    path = download.path()
    assert path is not None, "Der Download wurde nicht abgelegt."
    return download.suggested_filename, Path(path).read_bytes()


# ------------------------------------------------------------------ Import-Assistent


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


def _fill_full_mapping(page: Page) -> None:
    """Ordnet alle Fingerprint-Spalten des Standard-CSV-Profils zu (F-EXP-06)."""

    page.get_by_test_id("mapping-booking_date").fill("Buchungstag")
    page.get_by_test_id("mapping-value_date").fill("Wertstellung")
    page.get_by_test_id("mapping-amount_cents").fill("Betrag")
    page.get_by_test_id("mapping-currency").fill("Waehrung")
    page.get_by_test_id("mapping-counterparty").fill("Gegenpartei")
    page.get_by_test_id("mapping-counterparty_iban").fill("IBAN Gegenpartei")
    page.get_by_test_id("mapping-purpose").fill("Verwendungszweck")
    expect(page.get_by_test_id("import-next")).to_be_enabled()


# ------------------------------------------------------------------ Sync/TAN


def _is_events_request(request) -> bool:  # type: ignore[no-untyped-def]
    """True, wenn die Anfrage den Ereignisstrom ``GET /api/events`` trifft (F-UI-07)."""

    return "/api/events" in request.url and request.method == "GET"


def _count_events(page: Page, base_url: str) -> int:
    """Laedt die App und zaehlt die Ereignisverbindungen dieser Seite (F-UI-07)."""

    events: list[str] = []
    page.on("request", lambda request: events.append(request.url) if _is_events_request(request) else None)
    with page.expect_request(_is_events_request):
        page.goto(base_url, wait_until="load")
    expect(page.get_by_test_id("sync-button")).to_be_visible()
    # Kurze Beruhigung: die Ereignisverbindung serverseitig registrieren.
    page.wait_for_timeout(400)
    return len(events)


def _wait_status(e2e_server, job_id: str, statuses: set[str], *, timeout: float = 25.0) -> dict[str, Any]:
    """Wartet (beschraenkt), bis der Sync-Job einen der Zustaende erreicht (F-SYN-07)."""

    deadline = time.monotonic() + timeout
    body: dict[str, Any] = {}
    with httpx.Client(base_url=e2e_server.base_url, timeout=10.0) as client:
        while time.monotonic() < deadline:
            body = client.get(f"/api/sync/jobs/{job_id}").json()
            if body["status"] in statuses:
                return body
            time.sleep(0.05)
    raise AssertionError(f"Status {statuses} nicht erreicht, zuletzt: {body!r}")


def _secret_leaks(page: Page, *secrets: str) -> list[str]:
    """Prueft, ob ein Geheimnis in URL, ``localStorage`` oder ``sessionStorage`` steht (N-SEC-02)."""

    found: list[str] = []
    storage = {
        "localStorage": page.evaluate("() => JSON.stringify(window.localStorage)"),
        "sessionStorage": page.evaluate("() => JSON.stringify(window.sessionStorage)"),
    }
    for secret in secrets:
        if secret in page.url:
            found.append(f"{secret} in URL")
        for kind, text in storage.items():
            if secret in text:
                found.append(f"{secret} in {kind}")
    return found


# ------------------------------------------------------------------ 1) Fachablauf


def test_desktop_fachablauf_filter_suche_auswahl_abstimmung_export_reimport(
    e2e_server,
    desktop_page: Page,
    flow_data: FlowData,
) -> None:
    """Kompletter M6 Desktop-Fachablauf bis zum Re-Import mit 0 neu (DoD T-159).

    F-UI-01, F-BUC-01, F-ABS-03/04, F-SUC-01, F-SEL-01/03, F-ABS-02,
    F-EXP-01/02/03/05/06, F-DUP-02, F-IMP-01/03/04/06, F-CON-01, N-SEC-02.
    """

    page = desktop_page
    base = e2e_server.base_url
    giro = flow_data.giro_id
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])

    with httpx.Client(base_url=base, timeout=30.0) as client:
        before = client.get(f"/api/accounts/{giro}/reconciliation").json()
    unreconciled_before = int(before["unreconciled_count"])

    # 1) Konto oeffnen (F-UI-01, F-BUC-01): Kopf und Liste sind da.
    _open_account(page, base, giro)
    expect(page.get_by_test_id("transactions-head")).to_contain_text("Demo Girokonto")

    # 2) Filter "nicht abgestimmt" ueber den Abstimmungskopf (F-ABS-03/04).
    _expand_reconciliation(page)
    page.get_by_test_id("reconciliation-unreconciled").click()
    assert "reconciled=false" in page.url, page.url

    # 3) Suche (F-SUC-01): das Suchfeld schreibt entprellt q und zeigt die Treffer.
    page.get_by_test_id("toolbar-search").fill(TERM)
    page.wait_for_url(re.compile(r"q=M6"))
    expect(page.get_by_test_id("search-results")).to_be_visible()
    expect(page.get_by_test_id("search-row")).to_have_count(3)

    # 4) "Alle auswaehlen" (F-SEL-01): Zahl und Summe aus der Liste.
    page.get_by_test_id("selection-all").click()
    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (3)")

    # 5) "abgestimmt" setzen auf die Auswahl (F-SEL-03, F-ABS-02).
    page.get_by_test_id("batch-reconciled-set").click()
    expect(page.get_by_test_id("batch-result-summary")).to_contain_text("3 geaendert")

    # 6) Auswahl als Markdown kopieren (F-SEL-03, F-EXP-05).
    page.get_by_test_id("batch-copy-md").click()
    expect(page.get_by_test_id("batch-copy-message")).to_contain_text("Zwischenablage")
    clipboard = _clipboard(page)
    assert clipboard.startswith("# Export:"), clipboard[:80]
    assert TERM in clipboard, clipboard[:200]

    # 7) Export CSV der Auswahl (F-EXP-01/02/03).
    _open_batch_export(page)
    filename, csv_bytes = _download_csv(page)
    assert filename.endswith(".csv"), filename
    csv_text = csv_bytes.decode("utf-8-sig")
    first_line = csv_text.splitlines()[0]
    assert "Buchungstag" in first_line, first_line
    assert TERM in csv_text, csv_text[:200]
    page.keyboard.press("Escape")
    expect(page.get_by_test_id("export-download")).to_have_count(0)

    # 8) Re-Import **derselben** Datei ueber den Import-Assistenten: 0 neu
    #    (F-EXP-06, F-DUP-02, F-IMP-06).
    _open_import(page, base, giro)
    _upload(page, filename, csv_bytes, "text/csv")
    expect(page.get_by_test_id("import-kind")).to_contain_text("CSV")
    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-step-mapping")).to_be_visible()
    _fill_full_mapping(page)
    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-preview-summary")).to_be_visible()
    expect(page.get_by_test_id("import-count-new")).to_contain_text("0")
    expect(page.get_by_test_id("import-count-existing")).to_contain_text("3")
    page.get_by_test_id("import-next").click()
    expect(page.get_by_test_id("import-execute")).to_be_visible()
    page.get_by_test_id("import-execute").click()
    expect(page.get_by_test_id("import-result-status")).to_contain_text("Erfolgreich")
    expect(page.get_by_test_id("import-result-new")).to_contain_text("0")
    page.get_by_test_id("import-finish").click()
    expect(page.get_by_test_id("import-wizard")).to_have_count(0)

    # 9) Abstimmungskopf aktualisiert (F-ABS-03): die API-Zahl sinkt um drei und
    #    der Kopf zeigt genau diesen Stand (ohne Neuladen der App-Shell).
    with httpx.Client(base_url=base, timeout=30.0) as client:
        after = client.get(f"/api/accounts/{giro}/reconciliation").json()
    assert int(after["unreconciled_count"]) == unreconciled_before - 3, (before, after)

    _open_account(page, base, giro)
    _expand_reconciliation(page)
    expect(page.get_by_test_id("reconciliation-unreconciled-count")).to_have_text(
        _unreconciled_label(int(after["unreconciled_count"]))
    )

    # 10) Bildschirmfotos Hell/Dunkel (F-UI-02, F-DES-10).
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    page.emulate_media(color_scheme="light")
    switcher = page.get_by_role("group", name="Farbschema")
    html = page.locator("html")
    expect(html).not_to_have_class(re.compile(r"\bdark\b"))
    page.screenshot(path=str(ARTIFACTS_DIR / "M6-desktop-light.png"))
    switcher.get_by_role("button", name="Dunkel").click()
    expect(html).to_have_class(re.compile(r"\bdark\b"))
    page.screenshot(path=str(ARTIFACTS_DIR / "M6-desktop-dark.png"))


# ------------------------------------------------------------------ 2) Batch-Sync mit TAN


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_batch_sync_text_tan_zweiter_kontext_und_kein_leck(
    e2e_server,
    demo_bank_access,
    browser: Browser,
    desktop_page: Page,
) -> None:
    """Batch-Sync mit Text-TAN; zweiter Kontext schliesst nach Antwor in A (F-SYN-04).

    Deckt F-SYN-01/02/04/07, F-UI-07, N-SEC-01/02: der Batch-Sync laeuft ueber
    den Kontenkopf (PIN-Dialog bei ``store_pin=false``), der TAN-Dialog oeffnet
    sich in beiden Sitzungen und schliesst sich in B, sobald A die TAN gesendet
    hat. PIN und TAN liegen in keiner URL und in keinem Speicher.
    """

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        created = client.post(
            f"/api/bank-accesses/{demo_bank_access.access_id}/accounts",
            json={"accounts": [{"iban": SYNC_IBAN, "name": SYNC_ACCOUNT_NAME, "currency": "EUR"}]},
        )
        assert created.status_code == 200, created.text
        assert len(created.json()["created"]) == 1, created.text

    page_a = desktop_page
    assert _count_events(page_a, e2e_server.base_url) == 1, "Genau eine Ereignisverbindung in A (F-UI-07)."

    context_b: BrowserContext = browser.new_context(viewport=DESKTOP_VIEWPORT)
    try:
        page_b = context_b.new_page()
        assert _count_events(page_b, e2e_server.base_url) == 1, "Genau eine Ereignisverbindung in B (F-UI-07)."

        # Batch-Sync ueber den Kontenkopf: PIN-Dialog (F-SYN-01/02/08).
        page_a.get_by_test_id("sync-button").click()
        expect(page_a.get_by_test_id("pin-dialog")).to_be_visible()
        pin_input = page_a.get_by_test_id("pin-input")
        expect(pin_input).to_have_attribute("type", "password")
        expect(pin_input).to_have_attribute("autocomplete", "off")
        pin_input.fill(FAKE_PIN)
        with page_a.expect_response(
            lambda response: response.url.rstrip("/").endswith("/api/sync") and response.request.method == "POST"
        ) as start_info:
            page_a.get_by_test_id("pin-submit").click()
        job_id = str(start_info.value.json()["jobs"][0]["job_id"])

        # Der TAN-Dialog oeffnet sich in beiden Sitzungen (F-SYN-04).
        dialog_a = page_a.get_by_test_id("tan-dialog")
        dialog_b = page_b.get_by_test_id("tan-dialog")
        expect(dialog_a).to_be_visible(timeout=20000)
        expect(dialog_b).to_be_visible(timeout=20000)
        expect(page_a.get_by_test_id("tan-challenge")).to_contain_text("Bitte TAN eingeben")

        # A antwortet: der Dialog schliesst sich hier und in B (F-SYN-04).
        page_a.get_by_test_id("tan-input").fill(FAKE_TAN)
        page_a.get_by_test_id("tan-submit").click()
        expect(dialog_a).to_be_hidden(timeout=20000)
        expect(dialog_b).to_be_hidden(timeout=20000)

        # Genau ein Job, erfolgreich abgeschlossen (F-SYN-01/07).
        _wait_status(e2e_server, job_id, {"erfolgreich"})

        # Leckage-Scan: PIN und TAN in keiner URL und keinem Speicher (N-SEC-02).
        assert _secret_leaks(page_a, FAKE_PIN, FAKE_TAN) == []
        assert _secret_leaks(page_b, FAKE_PIN, FAKE_TAN) == []
    finally:
        context_b.close()


# ------------------------------------------------------------------ 3) Notizkonflikt


@pytest.fixture
def conflict_data(e2e_server, demo_data: list[int]) -> FlowData:
    """Importiert eine deterministische Konfliktbuchung (F-IMP-04)."""

    giro_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv(client, giro_id, CSV_CONFLICT)
        ids = _search_ids(client, CONFLICT_TERM)
    assert len(ids) == 1, ids
    return FlowData(giro_id=giro_id, ids=ids)


def _open_detail(page: Page, base_url: str, account_id: int, transaction_id: int) -> None:
    """Oeffnet die Detailroute der Buchung und wartet auf das Notizfeld (F-DET-01)."""

    page.goto(f"{base_url}/konten/{account_id}/buchung/{transaction_id}", wait_until="load")
    expect(page.get_by_role("region", name="Details").get_by_label("Notiz", exact=True)).to_be_visible()


def test_notiz_konflikt_zweiter_kontext_mit_dialog(
    e2e_server,
    browser: Browser,
    desktop_page: Page,
    allow_conflict_console,
    conflict_data: FlowData,
) -> None:
    """Notizkonflikt zwischen zwei Kontexten oeffnet den Dialog (F-CON-02, F-DET-01).

    F-ABS-05, F-CON-02, F-DET-01: A tippt eine Notiz, B speichert zuerst, A
    erhaelt beim Speichern 409 und der Konfliktdialog zeigt beide Staende mit
    "Meinen Stand uebernehmen".
    """

    page_a = desktop_page
    base = e2e_server.base_url
    transaction_id = conflict_data.ids[0]
    giro = conflict_data.giro_id

    _open_detail(page_a, base, giro, transaction_id)
    note_a = page_a.get_by_role("region", name="Details").get_by_label("Notiz", exact=True)
    mine = f"Entwurf A {transaction_id}"
    other = f"Stand B {transaction_id}"
    note_a.fill(mine)

    context_b: BrowserContext = browser.new_context(viewport=DESKTOP_VIEWPORT)
    try:
        page_b = context_b.new_page()
        _open_detail(page_b, base, giro, transaction_id)
        note_b = page_b.get_by_role("region", name="Details").get_by_label("Notiz", exact=True)
        note_b.fill(other)
        with page_b.expect_response(
            lambda response: response.request.method == "PUT" and response.url.endswith("/note")
        ) as saved_b:
            page_b.get_by_role("button", name="Notiz speichern").click()
        assert saved_b.value.ok, saved_b.value.text()
        expect(page_b.get_by_text("ungespeichert")).to_have_count(0)

        with httpx.Client(base_url=base, timeout=30.0) as client:
            assert client.get(f"/api/transactions/{transaction_id}").json()["note"] == other

        # A speichert mit veralteter Version -> 409 -> Konfliktdialog (F-CON-02).
        page_a.get_by_role("button", name="Notiz speichern").click()
        dialog = page_a.get_by_role("dialog")
        expect(dialog.get_by_text(CONFLICT_TEXT)).to_be_visible()
        expect(dialog.get_by_text("Ihr Stand")).to_be_visible()
        expect(dialog.get_by_text("Aktueller Stand")).to_be_visible()
        expect(dialog.get_by_text(mine, exact=True)).to_be_visible()
        expect(dialog.get_by_text(other, exact=True)).to_be_visible()

        with page_a.expect_response(
            lambda response: response.request.method == "PUT" and response.url.endswith("/note")
        ) as saved_a:
            page_a.get_by_role("button", name="Meinen Stand uebernehmen").click()
        assert saved_a.value.ok, saved_a.value.text()
        expect(dialog).to_be_hidden()

        with httpx.Client(base_url=base, timeout=30.0) as client:
            assert client.get(f"/api/transactions/{transaction_id}").json()["note"] == mine
    finally:
        context_b.close()
