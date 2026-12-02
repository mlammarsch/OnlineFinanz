"""Browser-E2E der Listen-Toolbar (T-147; F-SUC-01/04/07, F-ABS-04, F-MOB-06).

Prueft im echten Browser (Uvicorn, ein Worker D3, Demo-Bestand F-UI-05), dass
die Toolbar der Buchungsansicht wirkt:

- der Zeitraumwechsel aendert die Liste (F-SUC-04): ``all`` zeigt den
  Demo-Bestand (2024), ``30`` blendet ihn aus (ausserhalb der letzten 30 Tage);
- die Zusatzfilter "abgestimmt" und "nur mit Notiz" schreiben den Zustand in die
  URL und erscheinen als aktive Chips (F-ABS-04, F-SUC-07);
- der freie Zeitraum (von/bis, native Datumsfelder) grenzt die Liste auf 2024
  ein (F-SUC-04);
- der Zustand bleibt in der URL und nach dem Neuladen erhalten (F-EXP-02);
- der Browser-Zurueck stellt den vorigen Filter wieder her (F-MOB-05);
- das Suchfeld schreibt entprellt ``q`` in die URL (F-SUC-01);
- im Touch-Modus oeffnen die Menues als Bottom-Sheet (F-MOB-06).

Der Demo-Bestand liegt auf ``DEMO_BASE_DATE = 2024-01-01`` (ausserhalb des
Standardzeitraums ``365``, F-SUC-04); die Tests oeffnen die Liste deshalb mit
``?period=all`` bzw. waehlen den Zeitraum gezielt. Alle Daten sind erfunden; kein
Netzwerkzugriff auf Banken (N-SEC-01/02). Der Demo-Bestand wird ueber
``POST /api/dev/demo`` geladen.
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Wartebedingung: die Buchungsliste ist gerendert und traegt geladene Zeilen.
_LIST_LOADED = (
    "() => {"
    " const el = document.querySelector('[data-testid=\"transaction-scroll\"]');"
    " return el !== null && Number(el.dataset.loadedRows) > 0;"
    "}"
)

#: Wartebedingung: die Buchungsliste ist gerendert und traegt keine Zeilen.
_LIST_EMPTY = (
    "() => {"
    " const el = document.querySelector('[data-testid=\"transaction-scroll\"]');"
    " return el !== null && Number(el.dataset.loadedRows) === 0;"
    "}"
)


def _account_url(base_url: str, account_id: int, query: str = "period=all") -> str:
    """Konto-Route mit Ansichts-Query (F-EXP-02)."""

    return f"{base_url}/konten/{account_id}?{query}"


def test_zeitraumwechsel_aendert_die_liste_f_suc_04(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Zeitraum ``all`` zeigt den Bestand, ``30`` blendet ihn aus (F-SUC-04)."""

    page = desktop_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0]), wait_until="load")
    page.wait_for_function(_LIST_LOADED)

    page.get_by_test_id("toolbar-period").click()
    page.get_by_role("menuitem", name="Letzte 30 Tage").click()
    page.wait_for_url(re.compile(r"period=30"))

    assert "period=30" in page.url
    page.wait_for_function(_LIST_EMPTY)


def test_filter_abgestimmt_und_notiz_f_abs_04(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Zusatzfilter schreiben den Zustand und zeigen aktive Chips (F-ABS-04/07)."""

    page = desktop_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0]), wait_until="load")

    page.get_by_test_id("toolbar-filter").click()
    page.get_by_role("menuitem", name="Abgestimmt: Nein").click()
    page.wait_for_url(re.compile(r"reconciled=false"))
    expect(page.get_by_test_id("filter-chip-reconciled")).to_be_visible()

    page.get_by_test_id("toolbar-filter").click()
    page.get_by_role("menuitem", name="Nur mit Notiz").click()
    page.wait_for_url(re.compile(r"with_note=true"))
    expect(page.get_by_test_id("filter-chip-with_note")).to_be_visible()

    # Zaehler am Filter-Symbol und die Schaltflaeche "Filter zuruecksetzen".
    expect(page.get_by_test_id("toolbar-filter-badge")).to_have_text("2")
    page.get_by_test_id("toolbar-reset").click()
    expect(page.get_by_test_id("toolbar-active-filters")).to_have_count(0)
    assert "reconciled=" not in page.url
    assert "with_note=" not in page.url


def test_freier_zeitraum_von_bis_f_suc_04(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Der freie Zeitraum (von/bis) grenzt die Liste auf 2024 ein (F-SUC-04)."""

    page = desktop_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0]), wait_until="load")

    page.get_by_test_id("toolbar-period").click()
    page.get_by_role("menuitem", name="Frei von-bis").click()
    page.wait_for_url(re.compile(r"period=custom"))
    expect(page.get_by_test_id("toolbar-custom-range")).to_be_visible()

    page.get_by_test_id("toolbar-custom-from").fill("2024-01-01")
    page.wait_for_url(re.compile(r"from=2024-01-01"))
    page.get_by_test_id("toolbar-custom-to").fill("2024-12-31")
    page.wait_for_url(re.compile(r"to=2024-12-31"))

    assert "period=custom" in page.url
    page.wait_for_function(_LIST_LOADED)


def test_zustand_in_url_und_nach_neuladen_f_export_02(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Der Filterzustand bleibt in der URL und nach dem Neuladen (F-EXP-02)."""

    page = desktop_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0], "period=all&reconciled=false"))
    expect(page.get_by_test_id("filter-chip-reconciled")).to_be_visible()

    page.reload(wait_until="load")

    assert "period=all" in page.url
    assert "reconciled=false" in page.url
    expect(page.get_by_test_id("filter-chip-reconciled")).to_be_visible()


def test_zurueck_stellt_vorigen_filter_her_f_mob_05(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Der Browser-Zurueck stellt den vorigen Zeitraum wieder her (F-MOB-05)."""

    page = desktop_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0]), wait_until="load")

    page.get_by_test_id("toolbar-period").click()
    page.get_by_role("menuitem", name="Letzte 90 Tage").click()
    page.wait_for_url(re.compile(r"period=90"))

    page.go_back()
    page.wait_for_url(re.compile(r"period=all"))
    assert "period=90" not in page.url


def test_suche_schreibt_q_entprellt_f_suc_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Das Suchfeld schreibt entprellt ``q`` in die URL (F-SUC-01)."""

    page = desktop_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0]), wait_until="load")

    page.get_by_test_id("toolbar-search").fill("Miete")
    page.wait_for_url(re.compile(r"q=Miete"))

    assert "q=Miete" in page.url
    expect(page.get_by_test_id("filter-chip-q")).to_be_visible()


def test_filter_menue_als_bottom_sheet_im_touch_modus_f_mob_06(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Im Touch-Modus oeffnet das Filter-Menue als Bottom-Sheet (F-MOB-06)."""

    page = mobile_page
    page.goto(_account_url(e2e_server.base_url, demo_data[0]), wait_until="load")

    page.get_by_test_id("toolbar-filter").click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("Filter", exact=True)).to_be_visible()

    page.get_by_role("button", name="Abgestimmt: Nein").click()
    page.wait_for_url(re.compile(r"reconciled=false"))
    assert "reconciled=false" in page.url
