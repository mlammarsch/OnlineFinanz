"""M6-Smoke der E2E-Infrastruktur (T-142, D7, D8).

Prueft die T-142-Infrastruktur ohne Fachlogik:

- der E2E-Server startet mit Fake-FinTS (D8) und liefert die Startseite (F-UI-01),
- der Fake ist ueber den Anlage-Assistenten erreichbar (Konten entdecken,
  F-KTO-05a),
- die ``dev_mode``-aus-Variante des Servers liefert keine Demo-Aktion (F-UI-05),
- der Konsolenwaechter ignoriert nur die ausdruecklich erlaubte 409-Meldung
  (Improve-Eintrag T-130).

Alle Daten sind erfunden; es gibt keinen Netzwerkzugriff auf Banken und keine
echten Zugangsdaten (N-SEC-01/02). Referenzierte Anforderungen: F-UI-01,
F-UI-05, F-KTO-05a, F-MOB-15, F-CON-02.
"""

from __future__ import annotations

import time
from typing import Any

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

_TITLE = "Finanzuebersicht"
#: Formal gueltige, frei erfundene IBAN des ``sync_tan``-Skripts (D8).
_SYNC_TAN_IBAN = "DE41500105170123456789"
#: Nachgestellte 409-Konsolenmeldung des Browsers (Improve-Eintrag T-130).
_CONFLICT_CONSOLE = "Failed to load resource: the server responded with a status of 409 (Conflict)"

_JOB_TIMEOUT = 25.0


def _wait_job(client: httpx.Client, job_id: str, *, timeout: float = _JOB_TIMEOUT) -> dict[str, Any]:
    """Poliert einen Sync-/Discovery-Job, bis er nicht mehr aktiv ist (F-SYN-04)."""

    deadline = time.monotonic() + timeout
    body: dict[str, Any] = {}
    while time.monotonic() < deadline:
        response = client.get(f"/api/sync/jobs/{job_id}")
        assert response.status_code == 200, response.text
        body = response.json()
        if body["status"] not in {"laeuft", "wartet_auf_tan"}:
            return body
        time.sleep(0.05)
    raise AssertionError(f"Job {job_id} blieb aktiv: {body!r}")


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_m6_server_mit_fake_fints_und_startseite(e2e_server, desktop_page: Page) -> None:
    """Server mit Fake-FinTS startet, die Startseite laedt (D8, F-UI-01)."""

    assert desktop_page.viewport_size == {"width": 1440, "height": 900}
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        ready = client.get("/api/health/ready")
        assert ready.status_code == 200, ready.text

    desktop_page.goto(e2e_server.base_url, wait_until="load")
    expect(desktop_page.locator("#root")).not_to_be_empty()
    expect(desktop_page.locator("body")).to_contain_text(_TITLE)
    expect(desktop_page.get_by_test_id("start-page")).to_be_visible()
    # Der Waechter prueft beim Teardown: keine fremden Anfragen, keine Konsolenfehler.


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_m6_fake_fints_nimmt_konten_an(e2e_server, demo_bank_access) -> None:
    """Der Fake-FinTS ist ueber den Assistenten erreichbar (F-KTO-05a, D8, N-SEC-01)."""

    assert demo_bank_access.store_pin is False
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        discover = client.post(
            f"/api/bank-accesses/{demo_bank_access.access_id}/discover",
            json={"pin": "00000"},
        )
        assert discover.status_code == 202, discover.text
        job = _wait_job(client, discover.json()["job_id"])

    assert job["status"] == "erfolgreich", job
    assert job["discovery"] is not None
    accounts = job["discovery"]["accounts"]
    assert len(accounts) == 1
    assert accounts[0]["iban"] == _SYNC_TAN_IBAN


@pytest.mark.parametrize("e2e_server", [{"dev_mode": False}], indirect=True)
def test_m6_dev_mode_aus_ohne_demo_aktion(e2e_server, desktop_page: Page) -> None:
    """Ohne Entwicklungsmodus zeigt die Startseite keine Demo-Aktion (F-UI-05)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        info = client.get("/api/app-info")
        assert info.status_code == 200, info.text
        assert info.json()["dev_mode"] is False
        demo = client.post("/api/dev/demo")
        assert demo.status_code == 404, demo.text

    desktop_page.goto(e2e_server.base_url, wait_until="load")
    expect(desktop_page.get_by_test_id("start-page")).to_be_visible()
    expect(desktop_page.get_by_test_id("demo-section")).to_have_count(0)
    expect(desktop_page.get_by_test_id("demo-load")).to_have_count(0)


def test_m6_erlaubte_409_konsole(
    e2e_server,
    desktop_page: Page,
    allow_conflict_console,
) -> None:
    """Der Waechter ignoriert nur die ausdruecklich erlaubte 409-Meldung (Improve T-130)."""

    desktop_page.goto(e2e_server.base_url, wait_until="load")
    desktop_page.evaluate("(msg) => console.error(msg)", _CONFLICT_CONSOLE)
    desktop_page.wait_for_timeout(100)

    guard = allow_conflict_console.guard
    assert guard is not None
    assert any("409" in message for message in guard.console_errors), guard.console_errors
    # Die Meldung wurde erfasst, gilt wegen der Freigabe aber nicht als Verstoss.
    assert guard.unexpected_console_errors() == []
