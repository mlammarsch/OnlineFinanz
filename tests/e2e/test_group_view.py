"""Browser-E2E der Gruppenansicht der Buchungsliste (T-134, D7, F-BUC-05).

Belegt, dass die Gruppenansicht dieselbe Buchungsliste wie ein Konto nutzt
(T-129), aber mit **Gruppenkopf** und **Kontokennzeichnung je Zeile** (F-BUC-05):

- **F-BUC-05** Kopf mit gestapelten Bankkennzeichen der Mitglieder, Gruppenname,
  Kontenzahl und Gruppensumme; jede Zeile traegt ihre Kontokennzeichnung.
- **F-BUC-01** Der Kopf zeigt die Summe in der Groesse des Kontokopfs.
- **F-BUC-03** Der Tagessaldo der ersten Tagesgruppe stimmt mit dem Wert der API
  ueberein.
- **F-UI-01/F-MOB-05** Ein Klick auf eine Zeile oeffnet die Detailroute der
  Gruppe (`/gruppen/{id}/buchung/{id}`).

Damit beide Konten sicher in der Liste erscheinen, legt der Test ueber die API
eine Gruppe mit **genau zwei** Demo-Konten an (F-KTO-03) und prueft den Aufbau
gegen die API-Antwort von `GET /api/groups/{id}/transactions?period=all`. Die
Tests fahren den Produktionsbuild gegen einen echten Uvicorn-Prozess mit genau
einem Worker (D3). Der Netzwerk- und Fehlerwaechter der Page-Fixtures meldet
fremde Anfragen und Konsolen-/Seitenfehler als Testfehler (Review-Checkliste
AGENTS.md). Es gibt keinen echten Bankzugriff (D8, N-SEC-02); der Demo-Bestand
ist rein erfunden (N-OPS-01).
"""

from __future__ import annotations

import re

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

# Konten des Demo-Bestands, die die Testgruppe bilden (backend/finue/demo.py).
GIRO = "Demo Girokonto"
TAGESGELD = "Demo Tagesgeld"

# Name der im Test angelegten Gruppe (rein erfunden, D8).
GROUP_NAME = "Gruppe Zwei Konten"


def _format_amount(cents: int, currency: str) -> str:
    """Formatiert Cent deutsch mit immer gesetztem Vorzeichen (wie `formatAmount`)."""

    sign = "+" if cents >= 0 else "-"
    whole, _, fraction = f"{abs(cents) / 100:.2f}".partition(".")
    grouped = f"{int(whole):,}".replace(",", ".")
    symbol = "\u20ac" if currency == "EUR" else currency
    return f"{sign}{grouped},{fraction}\u00a0{symbol}"


def _format_date(iso_date: str) -> str:
    """Formatiert ein ISO-Datum als TT.MM.JJJJ (wie `formatDate`)."""

    year, month, day = iso_date.split("-")
    return f"{day}.{month}.{year}"


def _create_two_account_group(client: httpx.Client) -> tuple[int, int]:
    """Legt eine Gruppe mit genau zwei Demo-Konten an (F-KTO-03, F-BUC-05).

    Ordnet die Demo-Konten Girokonto und Tagesgeld der neuen Gruppe zu und
    liefert Gruppen-ID und Gruppensumme in Cent.
    """

    accounts = client.get("/api/accounts").json()["items"]
    by_name = {account["name"]: account for account in accounts}
    members = [by_name[GIRO], by_name[TAGESGELD]]

    created = client.post("/api/groups", json={"name": GROUP_NAME})
    assert created.status_code == 201, created.text
    group_id = int(created.json()["id"])

    for account in members:
        response = client.patch(
            f"/api/accounts/{account['id']}",
            json={"group_id": group_id, "version": account["version"]},
        )
        assert response.status_code == 200, response.text

    groups = client.get("/api/groups").json()["items"]
    group = next(item for item in groups if item["id"] == group_id)
    assert group["account_count"] == 2, group
    return group_id, int(group["amount_cents"])


def _account_labels(page: Page) -> set[str]:
    """Alle gerenderten Kontokennzeichnungen der Zeilen (F-BUC-05)."""

    labels = page.get_by_test_id("row-account")
    expect(labels.first).to_be_visible()
    return {labels.nth(index).inner_text().strip() for index in range(labels.count())}


def test_gruppenkopf_gestapelte_icons_name_summe_und_kontenzahl(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Der Gruppenkopf zeigt gestapelte Icons, Namen, Summe und Kontenzahl (F-BUC-05, F-BUC-01)."""

    assert demo_data
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        group_id, group_amount = _create_two_account_group(client)

    desktop_page.goto(f"{e2e_server.base_url}/gruppen/{group_id}", wait_until="load")

    head = desktop_page.get_by_test_id("transactions-head")
    expect(head).to_be_visible()
    expect(head).to_contain_text(GROUP_NAME)
    expect(desktop_page.get_by_test_id("head-count")).to_have_text("2 Konten")

    # Summe des Gruppenkopfs stammt aus der API (F-BUC-01).
    expect(desktop_page.get_by_test_id("head-balance")).to_have_text(_format_amount(group_amount, "EUR"))

    # Gestapelte Bankkennzeichen: ein Kennzeichen je Mitglied (F-BUC-05).
    avatars = desktop_page.get_by_test_id("group-avatars")
    expect(avatars).to_be_visible()
    expect(desktop_page.get_by_test_id("group-avatar")).to_have_count(2)


def test_zeilen_beider_konten_tragen_kontokennzeichnung(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Zeilen beider Konten erscheinen mit ihrer Kontokennzeichnung (F-BUC-05)."""

    assert demo_data
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        group_id, _ = _create_two_account_group(client)

    desktop_page.goto(f"{e2e_server.base_url}/gruppen/{group_id}", wait_until="load")
    expect(desktop_page.get_by_test_id("transactions-head")).to_be_visible()

    labels = _account_labels(desktop_page)
    assert GIRO in labels, labels
    assert TAGESGELD in labels, labels
    # Nur Konten der Gruppe werden gezeigt, nie das dritte Demo-Konto.
    assert "Demo Datei-Import" not in labels, labels

    # Jede Zeile traegt genau eine nicht-leere Kontokennzeichnung (F-BUC-05).
    rows = desktop_page.get_by_test_id("transaction-row")
    for index in range(rows.count()):
        row_labels = rows.nth(index).get_by_test_id("row-account")
        assert row_labels.count() == 1, f"Zeile {index} ohne eindeutige Kennzeichnung"
        assert row_labels.first.inner_text().strip() != ""


def test_tagessaldo_der_ersten_tagesgruppe_laut_api(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Der Tagessaldo der ersten Tagesgruppe stimmt mit der API ueberein (F-BUC-03)."""

    assert demo_data
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        group_id, _ = _create_two_account_group(client)
        first_day = client.get(
            f"/api/groups/{group_id}/transactions", params={"period": "all"}
        ).json()["days"][0]

    desktop_page.goto(f"{e2e_server.base_url}/gruppen/{group_id}", wait_until="load")

    day = desktop_page.get_by_test_id("day-group").first
    expect(day).to_be_visible()
    expect(day.get_by_test_id("day-date")).to_have_text(_format_date(first_day["day"]))
    expect(day.get_by_test_id("day-balance")).to_have_text(
        _format_amount(int(first_day["balance_end_cents"]), "EUR")
    )


def test_klick_auf_zeile_navigiert_zur_gruppen_detailroute(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Ein Klick auf eine Zeile oeffnet die Detailroute der Gruppe (F-UI-01, F-MOB-05)."""

    assert demo_data
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        group_id, _ = _create_two_account_group(client)

    desktop_page.goto(f"{e2e_server.base_url}/gruppen/{group_id}", wait_until="load")
    row = desktop_page.get_by_test_id("transaction-row").first
    expect(row).to_be_visible()
    row.locator("button").first.click()
    expect(desktop_page).to_have_url(re.compile(rf"/gruppen/{group_id}/buchung/\d+$"))
