"""Browser-E2E der flachen Suchtrefferliste (T-148, F-SUC-01..05, F-UI-06, F-DET-01).

Prueft im echten Browser (Uvicorn, ein Worker D3, Fake-FinTS D8, Demo-Bestand
F-UI-05) die Trefferliste von ``GET /api/search``:

- **F-SUC-01** Textsuche ueber Gegenpartei/Verwendungszweck mit UND-Verknuepfung.
- **F-SUC-02** Betragssuche (``48,83`` trifft beide Vorzeichen, ``-48,83`` nur das
  Negative).
- **F-SUC-05** Sortierwechsel (Datum/Betrag ab/auf) ueber das Sortiermenue.
- **F-SUC-03** Bereich alle Konten gegenueber "Dieses Konto".
- **F-UI-06** Leerzustand "Keine Treffer" mit Aktion "Zeitraum erweitern"
  (setzt ``period=all``).
- **F-SUC-06** Trefferzahl und Treffersumme im Kopf stimmen mit der API ueberein.
- **F-DET-01** Ein Klick auf eine Zeile oeffnet die Detailroute.

Der Demo-Bestand liegt 2024 und faellt aus dem Standardzeitraum (365 Tage,
F-SUC-04); fuer deterministische Treffer importiert die Fixture ``search_data``
ueber die echte Import-Schnittstelle (F-IMP-01/04) wenige Buchungen mit
Buchungstagen relativ zu heute. Alle Daten sind erfunden; es gibt keinen
Netzwerkzugriff auf Banken und keine echten Zugangsdaten (N-SEC-01/02). Der
Netzwerk-/Konsolenwaechter der Page-Fixtures prueft zusaetzlich fremde Anfragen
und Fehler; Suchfelder werden bereichsweise gescoped (Label-Duplikate).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import quote_plus

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Mapping der Test-CSV-Spalten auf Buchungsfelder (F-IMP-03); Datum TT.MM.JJJJ
#: und Betrag mit Komma erkennt der Import selbst (F-IMP-02).
CSV_MAPPING: dict[str, str] = {
    "Datum": "booking_date",
    "Betrag": "amount_cents",
    "Gegenpartei": "counterparty",
    "Zweck": "purpose",
}


def _days_ago(days: int) -> str:
    """Buchungstag relativ zu heute als TT.MM.JJJJ (bleibt im Standardzeitraum)."""

    return (date.today() - timedelta(days=days)).strftime("%d.%m.%Y")


#: Girokonto-Buchungen: eindeutige UND-Probe ("Miete Suchtest" trifft nur die
#: erste Zeile) und beide Vorzeichen des Betrags 48,83 (F-SUC-01/02).
CSV_GIRO = (
    "Datum;Betrag;Gegenpartei;Zweck\n"
    f"{_days_ago(20)};-48,83;Suchtest Firma;Miete Suchtest\n"
    f"{_days_ago(15)};48,83;Andere Firma;Miete Monat\n"
    f"{_days_ago(10)};-12,34;Suchtest Firma;Einkauf\n"
).encode("utf-8")

#: Tagesgeld-Buchung: derselbe Suchtext "Suchtest" auf einem zweiten Konto
#: (Bereich alle Konten, F-SUC-03).
CSV_TAGESGELD = (f"Datum;Betrag;Gegenpartei;Zweck\n{_days_ago(5)};-7,77;Suchtest Firma;Konto zwei\n").encode("utf-8")

#: Verwendungszweck der beiden Demo-Doppelbuchungen am 2024-03-15 (F-DUP-02);
#: liegt ausserhalb des Standardzeitraums (F-SUC-04) und dient dem Leerzustand.
DEMO_OLD_TERM = "Doppelbuchung"


@dataclass(frozen=True)
class SearchData:
    """Importierte Suchbuchungen und der Gruppenbezug fuer die Tests (F-IMP-04)."""

    giro_id: int
    tagesgeld_id: int
    group_id: int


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
def search_data(e2e_server, demo_data: list[int]) -> SearchData:
    """Laedt die Demo-Daten und importiert deterministische Suchbuchungen (F-IMP-04)."""

    giro_id, tagesgeld_id = demo_data[0], demo_data[1]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _import_csv(client, giro_id, CSV_GIRO)
        _import_csv(client, tagesgeld_id, CSV_TAGESGELD)
        groups = client.get("/api/groups").json()["items"]
    assert groups, "Der Demo-Bestand enthaelt mindestens eine Gruppe."
    return SearchData(giro_id=giro_id, tagesgeld_id=tagesgeld_id, group_id=int(groups[0]["id"]))


def _open(page: Page, base_url: str, path: str) -> None:
    """Oeffnet einen Such-Deep-Link und wartet auf die Trefferliste (F-SUC-01)."""

    page.goto(f"{base_url}{path}", wait_until="load")
    expect(page.get_by_test_id("search-results")).to_be_visible()


def _rows(page: Page):
    """Trefferzeilen, auf den Trefferbereich gescoped (Label-Duplikate)."""

    return page.get_by_test_id("search-results").get_by_test_id("search-row")


def _format_amount(cents: int) -> str:
    """Erwartete deutsche Betragsdarstellung wie `formatAmount` (+/-, 2 Stellen)."""

    sign = "+" if cents >= 0 else "-"
    value = f"{abs(cents) / 100:,.2f}".replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")
    return f"{sign}{value}\u00a0\u20ac"


def _norm(text: str) -> str:
    """Entfernt alle Leerraumzeichen (auch schmale geschuetzte) fuer den Vergleich."""

    return "".join(text.split())


def test_textsuche_und_verknuepft_f_suc_01(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Textsuche verknuepft mehrere Begriffe mit UND (F-SUC-01)."""

    base = e2e_server.base_url
    # UND: nur die erste Giro-Zeile traegt beide Begriffe im Text.
    _open(desktop_page, base, f"/suche?q={quote_plus('Miete Suchtest')}")
    expect(_rows(desktop_page)).to_have_count(1)

    # Ein einzelner Begriff trifft mehr Zeilen (UND schraenkt ein).
    _open(desktop_page, base, "/suche?q=Suchtest")
    expect(_rows(desktop_page)).to_have_count(3)

    # Kontrollkaestchen als Platz vorhanden (Verdrahtung folgt mit T-150).
    first = _rows(desktop_page).first
    expect(first.locator('input[type="checkbox"]')).to_have_count(1)


def test_betragssuche_beide_vorzeichen_f_suc_02(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Betragssuche trifft ohne Vorzeichen beide, mit Vorzeichen eine Seite (F-SUC-02)."""

    base = e2e_server.base_url
    _open(desktop_page, base, f"/suche?q={quote_plus('48,83')}")
    expect(_rows(desktop_page)).to_have_count(2)

    _open(desktop_page, base, f"/suche?q={quote_plus('-48,83')}")
    expect(_rows(desktop_page)).to_have_count(1)
    expect(_rows(desktop_page).first.get_by_test_id("search-row-amount")).to_contain_text("48,83")


def test_sortierwechsel_f_suc_05(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Sortierwechsel aendert Reihenfolge und URL (F-SUC-05)."""

    base = e2e_server.base_url
    _open(desktop_page, base, "/suche?q=Suchtest")

    # Standard Datum absteigend: die juengste Buchung (Tagesgeld, -7,77) steht vorn.
    expect(_rows(desktop_page).first.get_by_test_id("search-row-amount")).to_contain_text("7,77")

    desktop_page.get_by_test_id("sort-menu").click()
    desktop_page.get_by_role("menuitem", name="Betrag (kleinster zuerst)").click()

    expect(desktop_page).to_have_url(re.compile(r"sort=amount"))
    assert "direction=asc" in desktop_page.url
    # Aufsteigend nach Betrag: der kleinste Betrag (-48,83) steht vorn.
    expect(_rows(desktop_page).first.get_by_test_id("search-row-amount")).to_contain_text("48,83")

    desktop_page.get_by_test_id("sort-menu").click()
    desktop_page.get_by_role("menuitem", name="Betrag (groesster zuerst)").click()
    # Absteigend ist der Standard und faellt daher aus der URL (serializeViewState).
    expect(desktop_page.get_by_test_id("sort-menu-label")).to_have_text("Betrag (groesster zuerst)")
    expect(_rows(desktop_page).first.get_by_test_id("search-row-amount")).to_contain_text("7,77")


def test_bereich_alle_konten_gegen_konto_f_suc_03(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Bereich alle Konten sammelt Treffer beider Konten; "Dieses Konto" grenzt ein (F-SUC-03)."""

    base = e2e_server.base_url
    _open(desktop_page, base, "/suche?q=Suchtest")
    expect(desktop_page.get_by_test_id("scope-switch-label")).to_have_text("Alle Konten")
    expect(_rows(desktop_page)).to_have_count(3)
    # Beide Konten sind ueber die Kontokennzeichnung sichtbar.
    accounts = _rows(desktop_page).get_by_test_id("search-row-account")
    expect(accounts).to_have_count(3)
    labels = " ".join(accounts.all_inner_texts())
    assert "Demo Girokonto" in labels, labels
    assert "Demo Tagesgeld" in labels, labels

    # Auf einem Konto: Wechsel auf "Dieses Konto" grenzt auf die Giro-Treffer ein.
    _open(desktop_page, base, f"/konten/{search_data.giro_id}?q=Suchtest")
    desktop_page.get_by_test_id("scope-switch").click()
    desktop_page.get_by_role("menuitem", name="Dieses Konto").click()
    expect(desktop_page.get_by_test_id("scope-switch-label")).to_have_text("Dieses Konto")
    assert "scope=account" in desktop_page.url
    expect(_rows(desktop_page)).to_have_count(2)

    # Zurueck auf alle Konten: wieder beide Konten.
    desktop_page.get_by_test_id("scope-switch").click()
    desktop_page.get_by_role("menuitem", name="Alle Konten").click()
    expect(_rows(desktop_page)).to_have_count(3)


def test_leerzustand_und_zeitraum_erweitern_f_ui_06(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Leerzustand "Keine Treffer" mit "Zeitraum erweitern" (F-UI-06, F-SUC-04)."""

    base = e2e_server.base_url
    _open(desktop_page, base, f"/suche?q={DEMO_OLD_TERM}")
    # Standardzeitraum 365 Tage blendet die 2024er Demo-Doppelbuchung aus.
    expect(desktop_page.get_by_test_id("search-empty")).to_be_visible()
    expect(desktop_page.get_by_test_id("search-summary")).to_contain_text("0 Treffer")

    desktop_page.get_by_test_id("search-extend-period").click()
    expect(desktop_page).to_have_url(re.compile(r"period=all"))
    expect(desktop_page.get_by_test_id("search-empty")).to_have_count(0)
    # Die beiden Demo-Doppelbuchungen werden sichtbar.
    expect(_rows(desktop_page)).to_have_count(2)


def test_summe_und_trefferzahl_wie_api_f_suc_06(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Trefferzahl und Treffersumme im Kopf stimmen mit der API ueberein (F-SUC-06)."""

    base = e2e_server.base_url
    with httpx.Client(base_url=base, timeout=30.0) as client:
        api = client.get(
            "/api/search",
            params={"q": "Suchtest", "scope": "all", "period": "365", "sort": "date", "direction": "desc"},
        ).json()
    assert api["total_count"] == 3
    assert api["total_cents"] == -4883 - 1234 - 777  # -6894

    _open(desktop_page, base, "/suche?q=Suchtest")
    expect(desktop_page.get_by_test_id("search-count")).to_have_text(f"{api['total_count']} Treffer")
    displayed_sum = desktop_page.get_by_test_id("search-sum").inner_text()
    assert _norm(displayed_sum) == _norm(_format_amount(int(api["total_cents"]))), displayed_sum


def test_klick_oeffnet_detail_f_det_01(e2e_server, desktop_page: Page, search_data: SearchData) -> None:
    """Ein Klick auf eine Trefferzeile oeffnet die Detailroute (F-DET-01)."""

    base = e2e_server.base_url
    _open(desktop_page, base, "/suche?q=Suchtest")
    _rows(desktop_page).first.locator("button").first.click()
    expect(desktop_page).to_have_url(re.compile(r"/konten/\d+/buchung/\d+$"))
