"""Browser-E2E der Buchungsauswahl (T-150, F-SEL-01/02, F-MOB-12, F-CON-02).

Prueft im echten Browser (Uvicorn, ein Worker D3, Fake-FinTS D8, Demo-Bestand
F-UI-05) die Auswahl der flachen Trefferliste und der Tagesliste:

- **F-SEL-01** Einzelauswahl ueber das Kontrollkaestchen: die Leiste zeigt
  "Auswahl (1)" und die Summe des ausgewaehlten Betrags.
- **F-SEL-01** "Alle" loest die aktuelle Liste ueber
  ``GET /api/search/selection`` auf (gleiche Filter); Zahl und Summe stimmen mit
  der API-Antwort (``total_count``/``total_cents``) ueberein.
- **F-SEL-01** Das Schliessen-Symbol leert die Auswahl.
- **F-SEL-01** Ein Filterwechsel (hier der Zeitraum) leert die Auswahl.
- **F-SEL-02, F-MOB-12** Im Touch-Modus ist die Leiste am unteren Rand fixiert,
  traegt die sicheren Bereiche und verdeckt keinen Listeneintrag.

Der Demo-Bestand liegt 2024 und faellt aus dem Standardzeitraum (365 Tage,
F-SUC-04); fuer deterministische Auswahlsummen importiert die Fixture ueber die
echte Import-Schnittstelle (F-IMP-01/04) wenige Buchungen mit Buchungstagen
relativ zu heute. Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf
Banken und keine echten Zugangsdaten (N-SEC-01/02). Der Netzwerk-/Konsolenwaechter
der Page-Fixtures prueft zusaetzlich fremde Anfragen und Fehler; Zeilen werden
bereichsweise gescoped (Label-Duplikate Zeile/Detail).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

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
TERM = "Auswahlprobe"


def _days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als TT.MM.JJJJ (bleibt im Standardzeitraum)."""

    return (date.today() - timedelta(days=days)).strftime("%d.%m.%Y")


#: Giro-Buchungen mit eindeutigen Betraegen fuer die Auswahlsumme (F-SEL-01).
CSV_GIRO = (
    "Datum;Betrag;Gegenpartei;Zweck\n"
    f"{_days_ago(20)};-48,83;Auswahl Firma;{TERM} Miete\n"
    f"{_days_ago(15)};10,00;Auswahl Firma;{TERM} Gutschrift\n"
    f"{_days_ago(10)};-12,34;Auswahl Firma;{TERM} Einkauf\n"
).encode("utf-8")

#: Tagesgeld-Buchung (zweites Konto) fuer "Alle Konten" (F-SUC-03, F-SEL-01).
CSV_TAGESGELD = (f"Datum;Betrag;Gegenpartei;Zweck\n{_days_ago(5)};-7,77;Auswahl Firma;{TERM} Konto zwei\n").encode(
    "utf-8"
)

#: Erwartete Summe der vier Treffer "Auswahlprobe" in Cent (F-SEL-01).
EXPECTED_ALL_CENTS = -4883 + 1000 - 1234 - 777  # -5894


@dataclass(frozen=True)
class SelectionData:
    """Importierte Buchungen und die Konten fuer die Auswahl-Tests (F-IMP-04)."""

    giro_id: int
    tagesgeld_id: int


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


@pytest.fixture
def selection_data(e2e_server, demo_data: list[int]) -> SelectionData:
    """Laedt den Demo-Bestand und importiert deterministische Auswahlbuchungen."""

    giro_id, tagesgeld_id = demo_data[0], demo_data[1]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv(client, giro_id, CSV_GIRO)
        _import_csv(client, tagesgeld_id, CSV_TAGESGELD)
    return SelectionData(giro_id=giro_id, tagesgeld_id=tagesgeld_id)


def _norm(text: str) -> str:
    """Entfernt alle Leerraumzeichen (auch schmale geschuetzte) fuer den Vergleich."""

    return "".join(text.split())


def _format_amount(cents: int) -> str:
    """Deutsche Betragsdarstellung wie `formatAmount` (+/-, zwei Stellen)."""

    sign = "+" if cents >= 0 else "-"
    value = f"{abs(cents) / 100:,.2f}".replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")
    return f"{sign}{value}\u00a0\u20ac"


def _search_rows(page: Page):
    """Trefferzeilen der flachen Liste (auf den Trefferbereich gescoped)."""

    return page.get_by_test_id("search-results").get_by_test_id("search-row")


def _select_row(page: Page, row) -> None:
    """Setzt das Kontrollkaestchen einer Zeile ueber die Beschriftung (F-SEL-01)."""

    row.locator("label").click()
    expect(row.get_by_role("checkbox")).to_be_checked()


def _open_search(page: Page, base_url: str) -> None:
    """Oeffnet die Trefferliste des Suchbegriffs und wartet auf vier Zeilen (F-SUC-01)."""

    page.goto(f"{base_url}/suche?q={TERM}", wait_until="load")
    expect(page.get_by_test_id("search-results")).to_be_visible()
    expect(_search_rows(page)).to_have_count(4)


def test_einzelauswahl_zeigt_summe_f_sel_01(e2e_server, desktop_page: Page, selection_data: SelectionData) -> None:
    """Einzelauswahl zeigt "Auswahl (1)" und den Betrag der Zeile (F-SEL-01)."""

    page = desktop_page
    _open_search(page, e2e_server.base_url)

    # Standard Datum absteigend: die juengste Buchung (Tagesgeld, -7,77) steht vorn.
    first = _search_rows(page).first
    expect(first.get_by_test_id("search-row-amount")).to_contain_text("7,77")
    _select_row(page, first)

    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (1)")
    assert _norm(page.get_by_test_id("selection-sum").inner_text()) == _norm(_format_amount(-777))


def test_alle_summe_wie_api_f_sel_01(e2e_server, desktop_page: Page, selection_data: SelectionData) -> None:
    """ "Alle" loest die Liste ueber die API auf; Zahl und Summe stimmen (F-SEL-01)."""

    page = desktop_page
    base = e2e_server.base_url
    with httpx.Client(base_url=base, timeout=30.0) as client:
        api = client.get(
            "/api/search/selection",
            params={"q": TERM, "scope": "all", "period": "365"},
        ).json()
    assert api["total_count"] == 4
    assert api["total_cents"] == EXPECTED_ALL_CENTS
    assert api["truncated"] is False

    _open_search(page, base)
    page.get_by_test_id("selection-all").click()

    expect(page.get_by_test_id("selection-count")).to_have_text(f"Auswahl ({api['total_count']})")
    assert _norm(page.get_by_test_id("selection-sum").inner_text()) == _norm(_format_amount(int(api["total_cents"])))
    # Kleine Menge: kein Hinweis auf eine Begrenzung.
    expect(page.get_by_test_id("selection-truncated")).to_have_count(0)


def test_schliessen_leert_auswahl_f_sel_01(e2e_server, desktop_page: Page, selection_data: SelectionData) -> None:
    """Das Schliessen-Symbol leert die Auswahl (F-SEL-01)."""

    page = desktop_page
    _open_search(page, e2e_server.base_url)

    page.get_by_test_id("selection-all").click()
    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (4)")

    page.get_by_test_id("selection-close").click()
    expect(page.get_by_test_id("selection-count")).to_have_count(0)
    expect(page.get_by_test_id("selection-bar")).to_contain_text("Nichts ausgewaehlt")


def test_filterwechsel_leert_auswahl_f_sel_01(e2e_server, desktop_page: Page, selection_data: SelectionData) -> None:
    """Ein Zeitraumwechsel in der Tagesliste leert die Auswahl (F-SEL-01)."""

    page = desktop_page
    page.goto(f"{e2e_server.base_url}/konten/{selection_data.giro_id}?period=all", wait_until="load")
    page.wait_for_function(
        "() => {"
        " const el = document.querySelector('[data-testid=\"transaction-scroll\"]');"
        " return el !== null && Number(el.dataset.loadedRows) > 0;"
        "}"
    )

    _select_row(page, page.get_by_test_id("transaction-row").first)
    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (1)")

    # Zeitraum wechseln: die Auswahl gilt nicht ueber die neue Liste hinweg.
    page.get_by_test_id("toolbar-period").click()
    page.get_by_role("menuitem", name="Letzte 30 Tage").click()
    expect(page.get_by_test_id("selection-count")).to_have_count(0)


def test_mobil_leiste_fixiert_ohne_ueberdeckung_f_mob_12(
    e2e_server, mobile_page: Page, selection_data: SelectionData
) -> None:
    """Im Touch-Modus ist die Leiste unten fixiert und verdeckt keinen Eintrag (F-SEL-02, F-MOB-12)."""

    page = mobile_page
    _open_search(page, e2e_server.base_url)
    _select_row(page, _search_rows(page).first)
    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (1)")

    bar = page.get_by_test_id("selection-bar")
    expect(bar).to_be_visible()
    assert "safe-area-inset-bottom" in (bar.get_attribute("class") or "")

    bar_box = bar.bounding_box()
    scroll_box = page.get_by_test_id("search-scroll").bounding_box()
    assert bar_box is not None and scroll_box is not None

    # Leiste am unteren Rand des Viewports (390x844, D7/F-MOB-15).
    assert bar_box["y"] + bar_box["height"] <= 844 + 1
    assert bar_box["y"] + bar_box["height"] >= 844 - 2
    # Die Liste endet genau ueber der Leiste: kein Eintrag wird verdeckt.
    assert abs((scroll_box["y"] + scroll_box["height"]) - bar_box["y"]) <= 2
