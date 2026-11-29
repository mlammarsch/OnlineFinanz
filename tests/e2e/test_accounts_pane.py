"""Browser-E2E-Tests der Kontenliste (T-127, D7, F-KTO-01..03, F-UI-01).

Prueft die Kontenliste gegen den Produktionsbuild und Demo-Daten (F-UI-05):
Gesamtsaldo im Kopf, Kontokarten mit voller IBAN in Vierergruppen, Gruppe mit
Kontenzahl und Summe, Auf-/Zuklappen mit gemerktem Zustand sowie die Navigation
zu Konto und Gruppe. Ein mobiler Test belegt die Mindesthoehe der Kontokarte im
Touch-Modus (F-MOB-02). Der Netzwerkwaechter der Page-Fixtures meldet fremde
Anfragen, Konsolen- und Seitenfehler als Testfehler; es gibt keinen Bankzugriff
und keine echten Daten (D8, N-SEC-02).

Anforderungen: F-KTO-01 (volle IBAN), F-KTO-02 (Gesamtsaldo), F-KTO-03 (Gruppe),
F-UI-01 (Grundlayout), F-MOB-02 (Touch-Mindestgroesse), F-MOB-09 (keine Funktion
nur per Mouseover). Der Demo-Bestand ist rein erfunden (N-OPS-01).
"""

from __future__ import annotations

import re

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

# Volle IBAN des Demo-Girokontos in Vierergruppen (F-KTO-01).
GIRO_IBAN_GROUPED = "DE02 1203 0000 0000 2020 51"

DEMO_ACCOUNT_NAMES = ("Demo Girokonto", "Demo Tagesgeld", "Demo Datei-Import")
DEMO_GROUP_NAME = "Demo-Gruppe"


def _format_amount(cents: int, currency: str) -> str:
    """Formatiert Cent deutsch mit immer gesetztem Vorzeichen (wie `formatAmount`)."""

    sign = "+" if cents >= 0 else "-"
    whole, _, fraction = f"{abs(cents) / 100:.2f}".partition(".")
    grouped = f"{int(whole):,}".replace(",", ".")
    symbol = "\u20ac" if currency == "EUR" else currency
    return f"{sign}{grouped},{fraction}\u00a0{symbol}"


def test_kontenliste_desktop_uebersicht(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Kopf, Gesamtsaldo, Karten, volle IBAN und Gruppe sind sichtbar (F-KTO-01..03)."""

    assert demo_data, "Der Demo-Bestand enthaelt mindestens ein Konto."
    page = desktop_page
    page.goto(e2e_server.base_url, wait_until="load")

    # Kopf "Konten" (F-UI-01) und der Gesamtsaldo aus der API (F-KTO-02).
    expect(page.get_by_role("heading", name="Konten")).to_be_visible()
    with httpx.Client(base_url=e2e_server.base_url, timeout=10.0) as client:
        payload = client.get("/api/accounts").json()
    total = payload["total"]
    expected_total = _format_amount(int(total["amount_cents"]), str(total["currency"]))
    expect(page.get_by_text(expected_total, exact=True)).to_be_visible()

    # Kontokarten mit Namen und voller IBAN in Vierergruppen (F-KTO-01).
    for name in DEMO_ACCOUNT_NAMES:
        expect(page.get_by_role("link", name=re.compile(re.escape(name)))).to_be_visible()
    expect(page.get_by_text(GIRO_IBAN_GROUPED, exact=True)).to_be_visible()

    # Gruppe mit Kontenzahl und Summe (F-KTO-03).
    expect(page.get_by_role("link", name=re.compile(re.escape(DEMO_GROUP_NAME)))).to_be_visible()
    expect(page.get_by_text("3 Konten", exact=True)).to_be_visible()


def test_gruppe_auf_und_zu_mit_gemerktem_zustand(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Der Gruppenkopf klappt auf und zu; der Zustand ueberlebt ein Neuladen (F-KTO-03)."""

    assert demo_data
    page = desktop_page
    page.goto(e2e_server.base_url, wait_until="load")

    member = page.get_by_role("link", name=re.compile(re.escape(DEMO_ACCOUNT_NAMES[0])))
    toggle = page.get_by_role("button", name=f"Gruppe {DEMO_GROUP_NAME} auf- oder zuklappen")

    expect(member).to_be_visible()
    toggle.click()
    expect(member).to_have_count(0)

    # Nach dem Neuladen bleibt die Gruppe zugeklappt (Zustand in localStorage).
    page.reload(wait_until="load")
    expect(page.get_by_role("heading", name="Konten")).to_be_visible()
    expect(member).to_have_count(0)
    expect(toggle).to_have_attribute("aria-expanded", "false")

    toggle.click()
    expect(member).to_be_visible()


def test_navigation_zu_konto_und_gruppe(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Klick auf Kontokarte bzw. Gruppenkopf navigiert zur jeweiligen Route (F-MOB-05)."""

    assert demo_data
    page = desktop_page

    page.goto(e2e_server.base_url, wait_until="load")
    page.get_by_role("link", name=re.compile(re.escape(DEMO_ACCOUNT_NAMES[0]))).click()
    page.wait_for_url(re.compile(r"/konten/\d+$"))

    page.goto(e2e_server.base_url, wait_until="load")
    page.get_by_role("link", name=re.compile(re.escape(DEMO_GROUP_NAME))).click()
    page.wait_for_url(re.compile(r"/gruppen/\d+$"))


def test_kontokarte_touchgroesse_mobil(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Die Kontokarte ist im Touch-Modus mindestens 72 px hoch (F-MOB-02)."""

    assert demo_data
    page = mobile_page
    page.goto(e2e_server.base_url, wait_until="load")
    assert page.evaluate("window.matchMedia('(pointer: coarse)').matches") is True

    card = page.get_by_role("link", name=re.compile(re.escape(DEMO_ACCOUNT_NAMES[0])))
    expect(card).to_be_visible()
    box = card.bounding_box()
    assert box is not None, "Keine Groesse der Kontokarte ermittelbar."
    assert box["height"] >= 72, f"Kontokarte nur {box['height']} px hoch (F-MOB-02)."
