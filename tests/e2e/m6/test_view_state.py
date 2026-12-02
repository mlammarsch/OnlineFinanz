"""Browser-E2E des URL-Ansichtszustands (T-145, F-SUC-01/04/07, F-ABS-04, F-EXP-02).

Prueft im echten Browser (Uvicorn, ein Worker D3, Fake-FinTS D8, Demo-Bestand
F-UI-05), dass der Ansichtszustand aus der URL gelesen und an die Buchungsliste
durchgereicht wird (Deep-Link), dass ein Suchbegriff oder eine abweichende
Sortierung die flache Trefferliste statt der Tagesliste zeigt (Entscheidung in
``decisions.md``) und dass die Route ``/suche`` den Buchungsbereich fuer alle
Konten aktiviert (F-SUC-03).

Die Tests haengen nicht an der Zahl der Demo-Buchungen: sie pruefen die
Datenschicht (Anfrageparameter) und die Bereichswahl (gerendertes Testelement),
nicht die Trefferliste selbst. Alle Daten sind erfunden; kein Netzwerkzugriff auf
Banken (N-SEC-01/02).
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Parameter, die im Deep-Link gesetzt und an die Listen-API durchgereicht werden.
_DEEP_LINK = "?period=90&checked=true"


def _is_list_request(url: str) -> bool:
    """True fuer die Anfrage der Buchungsliste mit dem Deep-Link-Zeitraum."""

    return "/transactions" in url and "period=90" in url


def test_deep_link_reicht_filter_an_die_liste_f_export_02(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """URL-Zustand wird gelesen und an die Buchungsliste durchgereicht (F-EXP-02)."""

    account_id = demo_data[0]
    with desktop_page.expect_request(lambda request: _is_list_request(request.url)) as captured:
        desktop_page.goto(
            f"{e2e_server.base_url}/konten/{account_id}{_DEEP_LINK}",
            wait_until="load",
        )
    request = captured.value
    assert "period=90" in request.url, request.url
    assert "checked=true" in request.url, request.url

    # Der Zustand bleibt in der URL (Neuladen/Teilen).
    assert "period=90" in desktop_page.url
    assert "checked=true" in desktop_page.url
    # Der Kopf der Buchungsliste ist sichtbar (Konto aufgeloest).
    expect(desktop_page.get_by_test_id("transactions-head")).to_be_visible()


def test_suchbegriff_und_sortierung_zeigen_flache_liste_f_suc_05(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Suchbegriff oder abweichende Sortierung waehlt die flache Trefferliste (F-SUC-01/05)."""

    account_id = demo_data[0]
    base = f"{e2e_server.base_url}/konten/{account_id}"

    # Standard: Tagesliste (der Einschub der Trefferliste ist leer und rendert null).
    desktop_page.goto(base, wait_until="load")
    expect(desktop_page.get_by_test_id("transaction-list")).to_be_visible()

    # Suchbegriff gesetzt -> flache Trefferliste statt Tagesliste.
    desktop_page.goto(f"{base}?q=Rent", wait_until="load")
    expect(desktop_page.get_by_test_id("transactions-pane")).to_be_visible()
    expect(desktop_page.get_by_test_id("transaction-list")).to_have_count(0)

    # Abweichende Sortierung -> ebenfalls flach.
    desktop_page.goto(f"{base}?sort=amount", wait_until="load")
    expect(desktop_page.get_by_test_id("transaction-list")).to_have_count(0)


def test_route_suche_alle_konten_f_suc_03(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Route /suche aktiviert den Buchungsbereich fuer alle Konten (F-SUC-03)."""

    assert demo_data  # Demo-Bestand vorhanden
    desktop_page.goto(f"{e2e_server.base_url}/suche?q=Rent", wait_until="load")

    # Der Buchungsbereich ist der aktive Bereich; die Tagesliste bleibt aus.
    expect(desktop_page.get_by_test_id("app-header")).to_be_visible()
    expect(desktop_page.get_by_test_id("transactions-pane")).to_be_visible()
    expect(desktop_page.get_by_test_id("transaction-list")).to_have_count(0)
