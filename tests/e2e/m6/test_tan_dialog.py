"""M6-E2E des app-weiten TAN-Dialogs (T-153; F-SYN-04/10, N-SEC-02, F-MOB-02, D8).

Prueft gegen den echten ASGI-Stack mit Fake-FinTS (D8) und gebautem Frontend (D6):

- ``sync_tan`` (Text-TAN): Der Dialog oeffnet sich **in jeder** Sitzung, sobald der
  Server ``sync.tan_required`` meldet (F-SYN-04). Antwortet Sitzung A, schliesst
  sich der Dialog in Sitzung B (``sync.tan_answered`` bzw. Statuswechsel). Das
  TAN-Feld ist ``inputmode=numeric`` mit ``autocomplete=one-time-code``; die TAN
  liegt in keiner URL und in keinem ``localStorage`` (N-SEC-02).
- ``app_tan`` (App-Freigabe): Der Dialog zeigt "Freigabe in der App" mit
  Fortschritt und **ohne** TAN-Feld; der periodische ``approve-poll`` treibt den
  Lauf zum Ende (F-SYN-04).
- ``sync_tan`` + Abbrechen: "Abbrechen" beendet den Bankdialog (``/cancel``,
  F-SYN-10); der Hinweis nennt Status ``abgebrochen`` und dass kein Konto
  gespeichert wurde.

Der Dialog ist an den **einen** Ereignisstrom gebunden (F-UI-07); Sitzung A
belegt zusaetzlich, dass genau eine ``/api/events``-Verbindung entsteht. Alle
Bankdaten sind erfunden (D8); es gibt keinen Bankzugriff (N-SEC-02).
"""

from __future__ import annotations

import time

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Request, expect

pytestmark = pytest.mark.e2e

_DESKTOP_VIEWPORT = {"width": 1440, "height": 900}

#: Formell gueltige, frei erfundene IBAN der Fake-Skripte (der Anlage-Assistent
#: prueft die IBAN, F-KTO-04); identisch mit ``SYNC_TAN_IBAN`` im Fake (D8).
_SYNC_IBAN = "DE41500105170123456789"
_ACCOUNT_NAME = "Erfundenes Girokonto"
#: Erfundene PIN des Fake-FinTS; nur im Anstoss, nie in URL/Speicher (N-SEC-02).
_FAKE_PIN = "00000"
#: Erfundene TAN; der Fake prueft den Wert nicht, die UI darf ihn nirgends zeigen.
_FAKE_TAN = "123456"


def _is_events_request(request: Request) -> bool:
    """True, wenn die Anfrage den Ereignisstrom ``GET /api/events`` trifft (F-UI-07)."""

    return "/api/events" in request.url and request.method == "GET"


def _create_fints_account(e2e_server, access_id: int) -> int:
    """Legt ueber die API ein FinTS-Konto mit gueltiger IBAN an (F-KTO-05a, D8)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post(
            f"/api/bank-accesses/{access_id}/accounts",
            json={"accounts": [{"iban": _SYNC_IBAN, "name": _ACCOUNT_NAME, "currency": "EUR"}]},
        )
        assert response.status_code == 200, response.text
        created = response.json()["created"]
        assert len(created) == 1, response.text
        return int(created[0]["id"])


def _start_sync(e2e_server, access_id: int, *, wait: set[str]) -> str:
    """Startet den Batch-Sync ueber die API und wartet auf einen Zielzustand (F-SYN-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post("/api/sync", json={"bank_access_id": access_id, "pin": _FAKE_PIN})
        assert response.status_code == 202, response.text
        job_id = str(response.json()["jobs"][0]["job_id"])
    _wait_status(e2e_server, job_id, wait)
    return job_id


def _wait_status(e2e_server, job_id: str, statuses: set[str], *, timeout: float = 20.0) -> dict:
    """Wartet (beschraenkt), bis der Job einen der Zustaende erreicht (F-SYN-07)."""

    deadline = time.monotonic() + timeout
    body: dict = {}
    with httpx.Client(base_url=e2e_server.base_url, timeout=10.0) as client:
        while time.monotonic() < deadline:
            body = client.get(f"/api/sync/jobs/{job_id}").json()
            if body["status"] in statuses:
                return body
            time.sleep(0.05)
    raise AssertionError(f"Status {statuses} nicht erreicht, zuletzt: {body!r}")


def _open_session(page: Page, base_url: str) -> list[str]:
    """Laedt die App und merkt sich die Ereignisverbindungen; gibt die URLs zurueck.

    Wartet, bis die Anwendung geladen ist und die serverseitige
    Ereignis-Teilnahme steht, damit ein anschliessendes ``sync.tan_required``
    zugestellt wird (F-SYN-04, F-UI-07).
    """

    events: list[str] = []
    page.on("request", lambda request: events.append(request.url) if _is_events_request(request) else None)
    with page.expect_request(_is_events_request):
        page.goto(base_url, wait_until="load")
    expect(page.get_by_test_id("sync-button")).to_be_visible()
    # Kurze Beruhigung: die Ereignisverbindung serverseitig registrieren.
    page.wait_for_timeout(400)
    return events


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_tan_dialog_oeffnet_in_jeder_sitzung_und_b_schliesst(
    e2e_server,
    demo_bank_access,
    browser: Browser,
    desktop_page: Page,
) -> None:
    """Text-TAN: Dialog in A und B; A antwortet, B schliesst (F-SYN-04, N-SEC-02)."""

    _create_fints_account(e2e_server, demo_bank_access.access_id)

    page_a = desktop_page
    events_a = _open_session(page_a, e2e_server.base_url)
    assert len(events_a) == 1, f"Genau eine Ereignisverbindung erwartet: {events_a}"

    context_b: BrowserContext = browser.new_context(viewport=_DESKTOP_VIEWPORT)
    try:
        page_b = context_b.new_page()
        _open_session(page_b, e2e_server.base_url)

        job_id = _start_sync(e2e_server, demo_bank_access.access_id, wait={"wartet_auf_tan"})

        # Der Dialog oeffnet sich in beiden Sitzungen (F-SYN-04).
        dialog_a = page_a.get_by_test_id("tan-dialog")
        dialog_b = page_b.get_by_test_id("tan-dialog")
        expect(dialog_a).to_be_visible(timeout=15000)
        expect(dialog_b).to_be_visible(timeout=15000)

        # Challenge stammt aus GET (nicht aus dem Ereignis) - hier im Feld sichtbar.
        expect(page_a.get_by_test_id("tan-challenge")).to_contain_text("Bitte TAN eingeben")
        expect(page_b.get_by_test_id("tan-challenge")).to_contain_text("Bitte TAN eingeben")

        # Feldattribute fuer TAN-Eingaben (D7, F-MOB-02/F-DES-03).
        tan_input = page_a.get_by_test_id("tan-input")
        expect(tan_input).to_have_attribute("inputmode", "numeric")
        expect(tan_input).to_have_attribute("autocomplete", "one-time-code")

        # Sitzung A antwortet (erste Antwort gewinnt).
        tan_input.fill(_FAKE_TAN)
        page_a.get_by_test_id("tan-submit").click()

        # A schliesst (Job fertig), B schliesst (tan_answered, F-SYN-04).
        expect(dialog_a).to_be_hidden(timeout=15000)
        expect(dialog_b).to_be_hidden(timeout=15000)
        _wait_status(e2e_server, job_id, {"erfolgreich"})

        # Keine zweite Ereignisverbindung durch den TAN-Dialog (F-UI-07).
        assert len(events_a) == 1, f"Keine Neuverbindung erwartet: {events_a}"
        # Die TAN erscheint in keiner URL und in keinem Speicher (N-SEC-02).
        assert _FAKE_TAN not in page_a.url
        storage = page_a.evaluate("() => JSON.stringify(window.localStorage)")
        assert _FAKE_TAN not in storage, "TAN im localStorage gefunden."
    finally:
        context_b.close()


@pytest.mark.parametrize("e2e_server", [{"script": "app_tan"}], indirect=True)
def test_tan_dialog_app_freigabe_mit_fortschritt(
    e2e_server,
    demo_bank_access,
    desktop_page: Page,
) -> None:
    """App-Freigabe: "In der App bestaetigen", Fortschritt, kein Feld (F-SYN-04)."""

    _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = desktop_page
    _open_session(page, e2e_server.base_url)

    job_id = _start_sync(e2e_server, demo_bank_access.access_id, wait={"wartet_auf_tan"})

    dialog = page.get_by_test_id("tan-dialog")
    expect(dialog).to_be_visible(timeout=15000)
    expect(page.get_by_text("In der App bestaetigen")).to_be_visible()
    expect(page.get_by_test_id("tan-approval-progress")).to_be_visible()
    # Kein TAN-Feld bei einer App-Freigabe.
    assert page.get_by_test_id("tan-input").count() == 0

    # Der periodische approve-poll treibt den Lauf zum Ende; der Dialog schliesst.
    expect(dialog).to_be_hidden(timeout=15000)
    _wait_status(e2e_server, job_id, {"erfolgreich"})


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_tan_dialog_abbrechen_setzt_status_abgebrochen(
    e2e_server,
    demo_bank_access,
    desktop_page: Page,
) -> None:
    """Abbrechen beendet den Bankdialog mit Klartext (F-SYN-10)."""

    _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = desktop_page
    _open_session(page, e2e_server.base_url)

    job_id = _start_sync(e2e_server, demo_bank_access.access_id, wait={"wartet_auf_tan"})

    dialog = page.get_by_test_id("tan-dialog")
    expect(dialog).to_be_visible(timeout=15000)
    page.get_by_test_id("tan-cancel").click()

    # Klartext-Hinweis: Status abgebrochen und keine gespeicherten Konten (F-SYN-10).
    toast = page.get_by_role("status")
    expect(toast).to_be_visible(timeout=15000)
    expect(toast).to_contain_text("abgebrochen")
    expect(toast).to_contain_text("keine")
    expect(dialog).to_be_hidden(timeout=15000)
    _wait_status(e2e_server, job_id, {"abgebrochen"})
