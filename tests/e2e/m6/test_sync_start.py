"""M6-E2E des Sync-Anstosses (T-151; F-SYN-01/02/05/07/08/11, N-SEC-02, D8).

Prueft den Sync-Anstoss gegen den echten ASGI-Stack mit Fake-FinTS (D8) und
gebautem Frontend (D6):

- Das Sync-Symbol im Kontenkopf startet den Batch-Sync (F-SYN-01); der Fake
  liefert Saldo und einen camt-Umsatz, danach zeigt die Kontenliste den neuen
  Saldo und die Buchungsliste den Umsatz (`sync_happy`).
- Bei ``store_pin=false`` oeffnet sich vorher der PIN-Dialog (F-SYN-08); das
  Feld ist ``type=password`` mit ``autocomplete=off``. Die PIN taucht in keiner
  Anfrage-URL und in keinem ``localStorage``-Wert auf (N-SEC-02).
- Ein Bankfehler liefert den Klartext aus dem Fehler-Mapping als Hinweis
  (F-SYN-05, `sync_error`, Code 9000).
- Ein zweiter Anstoss desselben Zugangs erhaelt denselben Job zurueck
  (F-SYN-11, `sync_tan`: der Lauf wartet auf die TAN und bleibt aktiv).

Alle Bankdaten sind erfunden (ungueltige/frei erfundene IBANs, erfundene PIN);
es gibt keinen Netzwerkzugriff auf Banken (N-SEC-01/02, D8).
"""

from __future__ import annotations

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

#: Formell gueltige, frei erfundene IBAN der Fake-Skripte ``sync_happy``/
#: ``sync_error``/``sync_tan`` (der Anlage-Assistent prueft die IBAN, F-KTO-04).
_SYNC_IBAN = "DE41500105170123456789"
#: Erfundene PIN des Fake-FinTS; nur im Speicher des Anstosses, nie in URL oder
#: ``localStorage`` (N-SEC-02).
_FAKE_PIN = "00000"
_ACCOUNT_NAME = "Erfundenes Girokonto"
#: Klartext-Bestandteil des Bankfehlers aus dem Fehler-Mapping (F-SYN-05).
_BANK_ERROR_TEXT = "9000"


def _create_fints_account(e2e_server, access_id: int) -> int:
    """Legt ueber die API ein FinTS-Konto des Zugangs an (F-KTO-05a, D8).

    Der Fake-FinTS liefert keine anlegbaren Konten (ungueltige IBANs,
    :func:`fake_accounts`); die E2E legt das Konto deshalb mit einer formal
    gueltigen IBAN direkt ueber die Konto-Anlage des Assistenten an.
    """

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post(
            f"/api/bank-accesses/{access_id}/accounts",
            json={"accounts": [{"iban": _SYNC_IBAN, "name": _ACCOUNT_NAME, "currency": "EUR"}]},
        )
        assert response.status_code == 200, response.text
        created = response.json()["created"]
        assert len(created) == 1, response.text
        return int(created[0]["id"])


def _open_batch_pin_and_submit(page: Page) -> None:
    """Startet den Batch-Sync ueber das Symbol und sendet die PIN (F-SYN-01/08)."""

    page.get_by_test_id("sync-button").click()
    expect(page.get_by_test_id("pin-dialog")).to_be_visible()
    page.get_by_test_id("pin-input").fill(_FAKE_PIN)
    page.get_by_test_id("pin-submit").click()


@pytest.mark.parametrize("e2e_server", [{"script": "sync_happy"}], indirect=True)
def test_sync_batch_happy_path_aktualisiert_saldo_und_liste(
    e2e_server,
    demo_bank_access,
    desktop_page: Page,
) -> None:
    """Batch-Sync (F-SYN-01) aktualisiert Saldo (F-SYN-03) und Buchungsliste."""

    account_id = _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = desktop_page
    page.goto(e2e_server.base_url, wait_until="load")

    expect(page.get_by_test_id("sync-button")).to_be_visible()
    _open_batch_pin_and_submit(page)

    # Ergebnis als Hinweis mit Klartext (F-SYN-07): Erfolg.
    expect(page.get_by_role("status").filter(has_text="erfolgreich")).to_be_visible(timeout=20000)
    # Saldo der Kontenliste aktualisiert (F-SYN-01; Betrag aus `sync_happy`).
    expect(page.get_by_text("1.234,56").first).to_be_visible(timeout=20000)

    # Buchungsliste aktualisiert: der camt-Umsatz des Fakes erscheint (F-SYN-03).
    page.goto(f"{e2e_server.base_url}/konten/{account_id}", wait_until="load")
    expect(page.get_by_text("Erfundene Rechnung 2026-001")).to_be_visible(timeout=20000)


@pytest.mark.parametrize("e2e_server", [{"script": "sync_happy"}], indirect=True)
def test_sync_pin_abfrage_und_kein_leck(
    e2e_server,
    demo_bank_access,
    desktop_page: Page,
) -> None:
    """PIN-Dialog bei store_pin=false; PIN in keiner URL/keinem Speicher (F-SYN-08, N-SEC-02)."""

    assert demo_bank_access.store_pin is False
    _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = desktop_page

    request_urls: list[str] = []
    page.on("request", lambda request: request_urls.append(request.url))
    page.goto(e2e_server.base_url, wait_until="load")

    page.get_by_test_id("sync-button").click()

    pin_input = page.get_by_test_id("pin-input")
    expect(pin_input).to_be_visible()
    expect(pin_input).to_have_attribute("type", "password")
    expect(pin_input).to_have_attribute("autocomplete", "off")
    pin_input.fill(_FAKE_PIN)
    page.get_by_test_id("pin-submit").click()

    expect(page.get_by_role("status").filter(has_text="erfolgreich")).to_be_visible(timeout=20000)

    assert request_urls, "Es wurden keine Anfragen aufgezeichnet."
    leaking = [url for url in request_urls if _FAKE_PIN in url]
    assert leaking == [], f"PIN in Anfrage-URL: {leaking}"
    storage = page.evaluate("() => JSON.stringify(window.localStorage)")
    assert _FAKE_PIN not in storage, "PIN im localStorage gefunden."


@pytest.mark.parametrize("e2e_server", [{"script": "sync_error"}], indirect=True)
def test_sync_batch_bankfehler_klartext(
    e2e_server,
    demo_bank_access,
    desktop_page: Page,
) -> None:
    """Ein Bankfehler erscheint als Klartext-Hinweis (F-SYN-05)."""

    _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = desktop_page
    page.goto(e2e_server.base_url, wait_until="load")

    _open_batch_pin_and_submit(page)

    alert = page.get_by_role("alert")
    expect(alert).to_be_visible(timeout=20000)
    expect(alert).to_contain_text(_BANK_ERROR_TEXT)


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_sync_doppelstart_liefert_denselben_job(e2e_server, demo_bank_access) -> None:
    """Ein zweiter Anstoss erhaelt den laufenden Job (F-SYN-11).

    ``sync_tan`` haelt den Lauf an der TAN-Abfrage fest (F-SYN-04); der Zugang
    bleibt beansprucht, sodass der zweite Anstoss denselben Job zurueckgibt.
    """

    _create_fints_account(e2e_server, demo_bank_access.access_id)
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        first = client.post(
            "/api/sync",
            json={"bank_access_id": demo_bank_access.access_id, "pin": _FAKE_PIN},
        )
        assert first.status_code == 202, first.text
        second = client.post(
            "/api/sync",
            json={"bank_access_id": demo_bank_access.access_id, "pin": _FAKE_PIN},
        )
        assert second.status_code == 202, second.text

    assert first.json()["jobs"][0]["job_id"] == second.json()["jobs"][0]["job_id"]
