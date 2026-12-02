"""Browser-E2E des Abstimmungskopfs je Konto und Gruppe (T-149, D7, F-ABS-03/04).

Belegt im echten Browser (Produktionsbuild, Uvicorn mit genau einem Worker D3,
Demo-Bestand F-UI-05), dass der Kopf der Buchungsliste die Kennzahlen der
Abstimmung aus der API zeigt:

- **F-ABS-03** Abgestimmter Saldo, Anzahl und Summe nicht abgestimmter
  Buchungen und die Differenz zwischen Banksaldo und abgestimmtem Saldo stimmen
  mit ``GET /api/accounts/{id}/reconciliation`` ueberein.
- **F-ABS-03/F-DUP-04** Wird eine Buchung abgestimmt, aendert sich der Kopf ohne
  Neuladen (Aktualisierung ueber den Ereignisstrom, F-UI-07).
- **F-ABS-04** Ein Klick auf "nicht abgestimmt" setzt den Filter
  ``reconciled=false`` in der URL und die Buchungsliste laedt mit diesem Filter.
- **F-ABS-03/F-KTO-02** Eine Gruppe weist eine Fremdwaehrung getrennt aus und
  addiert sie nicht in die Buchwaehrung.

Alle Daten sind erfunden (D8); der Demo-Bestand stammt aus ``POST /api/dev/demo``
(N-OPS-01). Kein echter Bankzugriff (N-SEC-02), keine Anfragen an fremde Server
(der Waechter der Page-Fixtures prueft das).
"""

from __future__ import annotations

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Deutsche Formatierung wie ``frontend/src/lib/format.ts`` (F-UI-04).
_EUR_SYMBOL = "\u20ac"
_NBSP = "\u00a0"


def _format_amount(cents: int, currency: str = "EUR") -> str:
    """Formatiert Cent deutsch mit immer gesetztem Vorzeichen (wie `formatAmount`)."""

    sign = "+" if cents >= 0 else "-"
    whole, _, fraction = f"{abs(cents) / 100:.2f}".partition(".")
    grouped = f"{int(whole):,}".replace(",", ".")
    symbol = _EUR_SYMBOL if currency == "EUR" else currency
    return f"{sign}{grouped},{fraction}{_NBSP}{symbol}"


def _format_number(cents: int) -> str:
    """Formatiert Cent ohne Waehrungssymbol (fuer die Fremdwaehrungszeile)."""

    sign = "+" if cents >= 0 else "-"
    whole, _, fraction = f"{abs(cents) / 100:.2f}".partition(".")
    grouped = f"{int(whole):,}".replace(",", ".")
    return f"{sign}{grouped},{fraction}"


def _unreconciled_label(count: int) -> str:
    """Deutsche Benennung der nicht abgestimmten Buchungen (wie die UI)."""

    return "1 Buchung" if count == 1 else f"{count} Buchungen"


def _open(page: Page, base_url: str, path: str) -> None:
    """Oeffnet einen Bereich und wartet auf Kopf und Ereignisverbindung (D3, F-UI-07)."""

    with page.expect_request(lambda request: "/api/events" in request.url and request.method == "GET"):
        page.goto(f"{base_url}{path}", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()


def _expand(page: Page) -> None:
    """Klappt den Abstimmungskopf auf (F-ABS-03)."""

    page.get_by_test_id("reconciliation-toggle").click()
    expect(page.get_by_test_id("reconciliation-reconciled-balance")).to_be_visible()


def _first_booked_unreconciled(client: httpx.Client, account_id: int) -> int:
    """Erste gebuchte, nicht abgestimmte Buchung des Kontos (F-ABS-03, F-DUP-04)."""

    payload = client.get(f"/api/accounts/{account_id}/transactions", params={"period": "all"}).json()
    for day in payload["days"]:
        for row in day["transactions"]:
            if row["status"] == "gebucht" and not row["reconciled"]:
                return int(row["id"])
    raise AssertionError("Keine gebuchte, nicht abgestimmte Buchung im Demo-Bestand.")


def test_kopf_werte_entsprechen_der_api_f_abs_03(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Der Abstimmungskopf zeigt die Kennzahlen der API (F-ABS-03)."""

    account_id = demo_data[0]
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        recon = client.get(f"/api/accounts/{account_id}/reconciliation").json()

    _open(desktop_page, e2e_server.base_url, f"/konten/{account_id}?period=all")
    expect(desktop_page.get_by_test_id("reconciliation")).to_be_visible()
    _expand(desktop_page)

    expect(desktop_page.get_by_test_id("reconciliation-reconciled-balance")).to_have_text(
        _format_amount(int(recon["reconciled_balance_cents"]), recon["currency"])
    )
    expect(desktop_page.get_by_test_id("reconciliation-unreconciled-count")).to_have_text(
        _unreconciled_label(int(recon["unreconciled_count"]))
    )
    expect(desktop_page.get_by_test_id("reconciliation-unreconciled-sum")).to_have_text(
        _format_amount(int(recon["unreconciled_sum_cents"]), recon["currency"])
    )
    difference = recon["difference_cents"]
    if difference is None:
        expect(desktop_page.get_by_test_id("reconciliation-difference")).to_have_text("kein Banksaldo")
    else:
        expect(desktop_page.get_by_test_id("reconciliation-difference")).to_have_text(
            _format_amount(int(difference), recon["currency"])
        )


def test_abstimmen_aendert_kopf_ohne_neuladen_f_abs_03(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Abstimmen einer Buchung aendert den Kopf ueber den Strom, ohne Neuladen (F-ABS-03, F-UI-07)."""

    account_id = demo_data[0]
    _open(desktop_page, e2e_server.base_url, f"/konten/{account_id}?period=all")

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        before = client.get(f"/api/accounts/{account_id}/reconciliation").json()
        transaction_id = _first_booked_unreconciled(client, account_id)

        _expand(desktop_page)
        expect(desktop_page.get_by_test_id("reconciliation-unreconciled-count")).to_have_text(
            _unreconciled_label(int(before["unreconciled_count"]))
        )

        response = client.put(f"/api/transactions/{transaction_id}/reconciled", json={"value": True})
        assert response.status_code == 200, response.text

    # Der Kopf aktualisiert sich ohne Neuladen; die Anzahl sinkt um eins.
    expected = _unreconciled_label(int(before["unreconciled_count"]) - 1)
    expect(desktop_page.get_by_test_id("reconciliation-unreconciled-count")).to_have_text(expected)
    assert desktop_page.evaluate("performance.getEntriesByType('navigation').length") == 1


def test_klick_nicht_abgestimmt_setzt_filter_f_abs_04(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Ein Klick auf "nicht abgestimmt" setzt den Filter reconciled=false (F-ABS-04)."""

    account_id = demo_data[0]
    _open(desktop_page, e2e_server.base_url, f"/konten/{account_id}")
    _expand(desktop_page)

    button = desktop_page.get_by_test_id("reconciliation-unreconciled")
    assert "reconciled=false" not in desktop_page.url

    with desktop_page.expect_request(
        lambda request: "/transactions" in request.url and "reconciled=false" in request.url
    ):
        button.click()

    assert "reconciled=false" in desktop_page.url

    # Nach dem Filterwechsel rendert die Liste neu (kurzer Ladeplatzhalter); den
    # Kopf erneut aufklappen und den aktiven Filter ablesen (F-ABS-04).
    _expand(desktop_page)
    expect(desktop_page.get_by_test_id("reconciliation-unreconciled")).to_have_attribute("aria-pressed", "true")


def test_gruppe_zeigt_fremdwaehrung_getrennt_f_abs_03(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Eine Gruppe weist eine Fremdwaehrung getrennt aus, nicht addiert (F-ABS-03, F-KTO-02)."""

    assert demo_data
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        group_id = int(client.post("/api/groups", json={"name": "Gruppe Fremdwaehrung"}).json()["id"])
        usd = client.post(
            "/api/accounts",
            json={
                "name": "Demo Konto USD",
                "currency": "USD",
                "opening_balance_cents": 123_456,
                "opening_balance_date": "2024-01-01",
                "group_id": group_id,
            },
        )
        assert usd.status_code == 201, usd.text
        recon = client.get(f"/api/groups/{group_id}/reconciliation").json()

    assert recon["currency"] == "EUR", recon
    assert [bucket["currency"] for bucket in recon["foreign"]] == ["USD"], recon

    _open(desktop_page, e2e_server.base_url, f"/gruppen/{group_id}")
    _expand(desktop_page)

    # Die Buchwaehrung fuehrt die Fremdwaehrung nicht mit.
    expect(desktop_page.get_by_test_id("reconciliation-reconciled-balance")).to_have_text(
        _format_amount(int(recon["reconciled_balance_cents"]), recon["currency"])
    )

    foreign = desktop_page.get_by_test_id("reconciliation-foreign")
    expect(foreign).to_be_visible()
    row = desktop_page.locator('[data-testid="reconciliation-foreign-row"][data-currency="USD"]')
    expect(row).to_have_count(1)
    expect(row).to_contain_text("USD")
    expect(row).to_contain_text(_format_number(int(recon["foreign"][0]["reconciled_balance_cents"])))
