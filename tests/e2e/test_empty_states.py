"""Browser-E2E der Leerzustaende (T-136, F-UI-05, F-UI-06).

Die Tests fahren das gebaute Frontend gegen einen Uvicorn-Prozess mit leerer,
temporaerer Datenbank (``e2e_server``, ``FINUE_DEV_MODE=1``) und pruefen:

- **F-UI-05** Startseite ohne Konten: drei grosse Aktionen mit den Wortlauten aus
  der SPEC, und "Demo-Daten laden" nur im Entwicklungsmodus; die Demo-Aktion
  fuellt den Bestand und laesst die Startseite der Kontenliste weichen.
- **F-UI-06** Konto ohne Buchungen und Gruppe ohne Konten zeigen Erklaerung und
  den naechsten sinnvollen Schritt als Text (keine toten Schaltflaechen).

Der Netzwerkwaechter der Page-Fixtures meldet fremde Anfragen und Konsolen-/
Seitenfehler als Testfehler. Es gibt keinen Bankzugriff (D8, N-SEC-02).
"""

from __future__ import annotations

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

FINTS_ACTION = "Bankkonto per FinTS verbinden"
OFFLINE_ACTION = "Offline-Konto anlegen und Datei importieren"
RESTORE_ACTION = "Backup wiederherstellen"
DEMO_ACTION = "Demo-Daten laden"

# App-Info-Antwort ohne Entwicklungsmodus (fuer den Negativfall per page.route,
# weil der E2E-Server fest mit FINUE_DEV_MODE=1 laeuft).
_APP_INFO_WITHOUT_DEV_MODE = '{"version":"test","dev_mode":false,"has_accounts":false}'


def test_leere_datenbank_zeigt_startseite(e2e_server, desktop_page: Page) -> None:
    """Eine leere Datenbank zeigt die Startseite mit den drei Aktionen (F-UI-05)."""

    desktop_page.goto(f"{e2e_server.base_url}/", wait_until="load")
    expect(desktop_page.get_by_test_id("start-page")).to_be_visible()

    fints = desktop_page.get_by_test_id("start-action-fints")
    expect(fints).to_be_visible()
    expect(fints).to_contain_text(FINTS_ACTION)
    expect(fints).to_have_attribute("href", "/einrichten/fints")

    offline = desktop_page.get_by_test_id("start-action-offline")
    expect(offline).to_contain_text(OFFLINE_ACTION)
    expect(offline).to_have_attribute("href", "/einrichten/offline")

    restore = desktop_page.get_by_test_id("start-action-restore")
    expect(restore).to_contain_text(RESTORE_ACTION)
    expect(restore).to_have_attribute("href", "/wiederherstellen")

    # Im Entwicklungsmodus (Fixture setzt FINUE_DEV_MODE=1) zusaetzlich die
    # Demo-Aktion (F-UI-05).
    expect(desktop_page.get_by_test_id("demo-load")).to_be_visible()


def test_demo_laden_fuellt_liste(e2e_server, desktop_page: Page) -> None:
    """Die Demo-Aktion fuellt im Entwicklungsmodus den Bestand (F-UI-05)."""

    desktop_page.goto(f"{e2e_server.base_url}/", wait_until="load")
    expect(desktop_page.get_by_test_id("start-page")).to_be_visible()

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        assert client.get("/api/accounts").json()["items"] == []

    desktop_page.get_by_test_id("demo-load").click()

    # Nach dem Laden weicht die Startseite der Kontenliste (F-UI-05).
    expect(desktop_page.get_by_test_id("start-page")).to_have_count(0)

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        accounts = client.get("/api/accounts").json()["items"]
    assert accounts, "Der Demo-Bestand legt mindestens ein Konto an."


def test_ohne_entwicklungsmodus_keine_demo_aktion(e2e_server, desktop_page: Page) -> None:
    """Ohne Entwicklungsmodus fehlt die Demo-Aktion, die Startseite bleibt (F-UI-05).

    Der E2E-Server laeuft fest mit ``FINUE_DEV_MODE=1``; den "Modus aus"-Zweig
    belegt deshalb eine ersetzte ``GET /api/app-info``-Antwort (nur das Frontend
    wird geprueft, der Server bleibt unveraendert).
    """

    desktop_page.route(
        "**/api/app-info",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=_APP_INFO_WITHOUT_DEV_MODE,
        ),
    )
    desktop_page.goto(f"{e2e_server.base_url}/", wait_until="load")

    expect(desktop_page.get_by_test_id("start-page")).to_be_visible()
    expect(desktop_page.get_by_test_id("start-action-fints")).to_be_visible()
    expect(desktop_page.get_by_test_id("demo-section")).to_have_count(0)
    expect(desktop_page.get_by_test_id("demo-load")).to_have_count(0)


def test_konto_ohne_buchungen_zeigt_hinweis(e2e_server, desktop_page: Page) -> None:
    """Ein Konto ohne Buchungen zeigt Erklaerung und naechsten Schritt (F-UI-06)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post("/api/accounts", json={"name": "Leeres Testkonto", "currency": "EUR"})
    assert response.status_code == 201, response.text
    account_id = int(response.json()["id"])

    desktop_page.goto(f"{e2e_server.base_url}/konten/{account_id}", wait_until="load")

    empty = desktop_page.get_by_test_id("empty-transactions")
    expect(empty).to_be_visible()
    expect(empty).to_contain_text("Noch keine Buchungen")
    expect(desktop_page.get_by_test_id("empty-hint")).to_be_visible()
    # Der naechste Schritt ist als echte Aktion vorhanden (Datei importieren,
    # M6/F-IMP), kein toter Knopf; der Hinweistext bleibt Text.
    expect(desktop_page.get_by_test_id("empty-import")).to_be_visible()


def test_gruppe_ohne_konten_zeigt_hinweis(e2e_server, desktop_page: Page) -> None:
    """Eine Gruppe ohne Konten zeigt den passenden Hinweis (F-UI-06)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post("/api/groups", json={"name": "Leere Testgruppe"})
    assert response.status_code == 201, response.text
    group_id = int(response.json()["id"])

    desktop_page.goto(f"{e2e_server.base_url}/gruppen/{group_id}", wait_until="load")

    empty = desktop_page.get_by_test_id("empty-transactions")
    expect(empty).to_be_visible()
    expect(empty).to_contain_text("Gruppe")
    expect(desktop_page.get_by_test_id("empty-hint")).to_be_visible()
    expect(empty.locator("button")).to_have_count(0)
