"""Browser-E2E des Bereichs "Termin- und Dauerauftraege" (T-135, D7).

Belegt je FinTS-Konto:

- **F-AUF-01** den standardmaessig zugeklappten Bereich mit dem immer
  sichtbaren Zeitraum ("naechste 30 Tage"), der Summe der Ausfuehrungen in
  Klammern (negativ, weil ausgehend) und dem daraus erwarteten Saldo sowie den
  Wechsel des Zeitraums 30/60/90 als reine Anzeige-Einstellung.
- **F-AUF-02** die aufgeklappte Liste mit Empfaenger, IBAN, Verwendungszweck,
  Betrag, Art, Intervall und naechster Ausfuehrung, sortiert nach naechster
  Ausfuehrung (Reihenfolge kommt vom Server).
- **F-AUF-03** den Klick auf einen Auftrag, der die Details im Detailbereich
  zeigt, ohne Bearbeiten oder Loeschen.
- **F-AUF-05** den festen Klartext ohne Auftragsdaten und das Fehlen des
  Bereichs bei Datei-Konten.

Die Tests fahren den Produktionsbuild des Frontends gegen einen echten
Uvicorn-Prozess mit genau einem Worker und Demo-Daten (``POST /api/dev/demo``,
F-UI-05) im Desktop-Viewport (1440x900). Der Netzwerk- und Fehlerwaechter der
Page-Fixture meldet fremde Anfragen und Konsolenfehler als Testfehler. Es gibt
keinen echten Bankzugriff (D8, N-SEC-02).
"""

from __future__ import annotations

import re

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Fester Klartext ohne Auftragsdaten (F-AUF-05, Wortlaut aus dem Service).
UNAVAILABLE_TEXT = "Keine Auftragsdaten von der Bank verfuegbar"

#: Klartext des Lesehinweises im Detail (F-AUF-03).
READ_ONLY_TEXT = "Auftraege werden nur angezeigt."


def _format_amount(cents: int) -> str:
    """Deutsche Betragsdarstellung mit Vorzeichen und EUR (zu ``lib/format.ts``)."""

    sign = "+" if cents >= 0 else "-"
    whole, frac = divmod(abs(cents), 100)
    grouped = f"{whole:,}".replace(",", ".")
    return f"{sign}{grouped},{frac:02d}\u00a0\u20ac"


def _format_iban(iban: str) -> str:
    """IBAN in Vierergruppen (zu ``lib/format.ts``)."""

    compact = iban.replace(" ", "").upper()
    return " ".join(compact[i : i + 4] for i in range(0, len(compact), 4))


def _orders_state(client: httpx.Client, account_id: int, horizon: int = 30) -> dict:
    """Liest den Auftragsbereich eines Kontos (F-AUF-01/05)."""

    response = client.get(
        f"/api/accounts/{account_id}/standing-orders",
        params={"horizon_days": horizon},
    )
    response.raise_for_status()
    return response.json()


def _role_accounts(client: httpx.Client, account_ids: list[int]) -> dict[str, int]:
    """Ordnet Demo-Konten ihren Rollen zu: mit Auftraegen, ohne, Datei-Konto.

    Grundlage ist der echte API-Zustand (``available``/``unavailable``/``none``),
    damit der Test nicht an festen Konto-IDs haengt.
    """

    roles: dict[str, int] = {}
    for account_id in account_ids:
        state = _orders_state(client, account_id)
        if state["status"] == "available" and state["orders"]:
            roles.setdefault("with_orders", account_id)
        elif state["status"] == "unavailable":
            roles.setdefault("without_orders", account_id)
        elif state["status"] == "none":
            roles.setdefault("file_account", account_id)
    missing = {"with_orders", "without_orders", "file_account"} - roles.keys()
    assert not missing, f"Demo-Bestand unvollstaendig, es fehlen: {sorted(missing)}"
    return roles


def test_kopf_mit_zeitraum_summe_und_saldo_f_auf_01(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Der zugeklappte Kopf zeigt Zeitraum, negative Summe und erwarteten Saldo (F-AUF-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        roles = _role_accounts(client, demo_data)
        state = _orders_state(client, roles["with_orders"], 30)

    projection = state["projection"]
    assert projection["sum_cents"] < 0, "Die Summe ist negativ, weil ein Auftrag ausgeht."

    desktop_page.goto(f"{e2e_server.base_url}/konten/{roles['with_orders']}", wait_until="load")

    section = desktop_page.get_by_test_id("orders-section")
    expect(section).to_be_visible()
    expect(section).to_contain_text("Termin- und Dauerauftraege")

    # Zeitraum immer sichtbar im Kopf (nicht mit dem Buchungsfilter zu verwechseln).
    expect(desktop_page.get_by_test_id("orders-horizon")).to_contain_text("naechste 30 Tage")

    # Summe in Klammern und erwarteter Saldo (negativ bzw. aus dem Saldo).
    expect(desktop_page.get_by_test_id("orders-sum")).to_contain_text(_format_amount(projection["sum_cents"]))
    expect(desktop_page.get_by_test_id("orders-balance")).to_contain_text(
        _format_amount(projection["expected_balance_cents"])
    )

    # Standardmaessig zugeklappt (F-AUF-01).
    expect(desktop_page.get_by_test_id("orders-toggle")).to_have_attribute("aria-expanded", "false")
    expect(desktop_page.get_by_test_id("orders-list")).to_have_count(0)


def test_aufklappen_zeigt_auftraege_sortiert_f_auf_02(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Aufgeklappt zeigt die Liste die Auftraege in Server-Reihenfolge (F-AUF-02)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        roles = _role_accounts(client, demo_data)
        state = _orders_state(client, roles["with_orders"], 30)

    desktop_page.goto(f"{e2e_server.base_url}/konten/{roles['with_orders']}", wait_until="load")
    desktop_page.get_by_test_id("orders-toggle").click()
    expect(desktop_page.get_by_test_id("orders-toggle")).to_have_attribute("aria-expanded", "true")

    rows = desktop_page.get_by_test_id("order-row")
    expect(rows).to_have_count(len(state["orders"]))

    first = state["orders"][0]
    first_row = rows.first
    expect(first_row).to_contain_text(first["counterparty"])
    if first["counterparty_iban"] is not None:
        expect(first_row).to_contain_text(_format_iban(first["counterparty_iban"]))
    expect(first_row).to_contain_text(_format_amount(-first["amount_cents"]))

    # Reihenfolge wie vom Server (nach naechster Ausfuehrung).
    texts = rows.all_inner_texts()
    for index, order in enumerate(state["orders"]):
        assert order["counterparty"] in texts[index], f"Zeile {index} passt nicht zum Server-Auftrag."


def test_zeitraumwechsel_aendert_summe_f_auf_01(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Der Zeitraum 30/60/90 laedt neu und ist als Anzeige-Einstellung gemerkt (F-AUF-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        roles = _role_accounts(client, demo_data)
        sum30 = _orders_state(client, roles["with_orders"], 30)["projection"]["sum_cents"]
        sum90 = _orders_state(client, roles["with_orders"], 90)["projection"]["sum_cents"]

    assert sum30 != sum90, "Der Zeitraum muss die Summe aendern (Demo: monatlicher Auftrag)."

    desktop_page.goto(f"{e2e_server.base_url}/konten/{roles['with_orders']}", wait_until="load")
    desktop_page.get_by_test_id("orders-horizon").click()
    desktop_page.get_by_role("menuitem", name="naechste 90 Tage").click()

    expect(desktop_page.get_by_test_id("orders-horizon")).to_contain_text("naechste 90 Tage")
    expect(desktop_page.get_by_test_id("orders-sum")).to_contain_text(_format_amount(sum90))

    # Die Wahl liegt in localStorage und ueberlebt einen Neustart.
    desktop_page.reload(wait_until="load")
    expect(desktop_page.get_by_test_id("orders-horizon")).to_contain_text("naechste 90 Tage")
    expect(desktop_page.get_by_test_id("orders-sum")).to_contain_text(_format_amount(sum90))


def test_ohne_auftraege_fester_klartext_f_auf_05(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Ein FinTS-Konto ohne Auftraege zeigt den festen Klartext (F-AUF-05)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        roles = _role_accounts(client, demo_data)

    desktop_page.goto(f"{e2e_server.base_url}/konten/{roles['without_orders']}", wait_until="load")

    expect(desktop_page.get_by_test_id("orders-section")).to_be_visible()
    expect(desktop_page.get_by_test_id("orders-unavailable")).to_contain_text(UNAVAILABLE_TEXT)


def test_datei_konto_ohne_bereich_f_auf_05(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Ein Datei-Konto hat keinen Auftragsbereich (F-AUF-05)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        roles = _role_accounts(client, demo_data)

    desktop_page.goto(f"{e2e_server.base_url}/konten/{roles['file_account']}", wait_until="load")
    expect(desktop_page.get_by_test_id("transactions-head")).to_be_visible()

    expect(desktop_page.get_by_test_id("orders-section")).to_have_count(0)
    expect(desktop_page.get_by_test_id("orders-list")).to_have_count(0)


def test_klick_zeigt_detail_ohne_bearbeiten_f_auf_03(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Ein Klick zeigt die Details im Detailbereich, nur lesend (F-AUF-03)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        roles = _role_accounts(client, demo_data)
        state = _orders_state(client, roles["with_orders"], 30)

    first = state["orders"][0]

    desktop_page.goto(f"{e2e_server.base_url}/konten/{roles['with_orders']}", wait_until="load")
    desktop_page.get_by_test_id("orders-toggle").click()
    desktop_page.get_by_test_id("order-row").first.click()

    expect(desktop_page).to_have_url(re.compile(rf"/konten/{roles['with_orders']}/auftrag/\d+$"))

    body = desktop_page.locator("body")
    expect(body).to_contain_text(first["counterparty"])
    if first["counterparty_iban"] is not None:
        expect(body).to_contain_text(_format_iban(first["counterparty_iban"]))
    expect(body).to_contain_text(_format_amount(-first["amount_cents"]))
    expect(body).to_contain_text(READ_ONLY_TEXT)

    # Keine schreibenden Aktionen (F-AUF-03).
    expect(desktop_page.get_by_role("button", name="Bearbeiten")).to_have_count(0)
    expect(desktop_page.get_by_role("button", name="Loeschen")).to_have_count(0)
