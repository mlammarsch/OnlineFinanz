"""Browser-E2E der direkt in der Zeile umschaltbaren Marker (T-132, D7).

Belegt F-BUC-04 (geprueft/abgestimmt direkt in der Buchungszeile umschaltbar),
F-ABS-01/02 (Setzen/Zuruecksetzen, vorgemerkte Buchung nicht abstimmbar, 422),
F-CON-01 (Setz-Semantik: schneller Doppelklick sendet denselben Zielwert) und
F-UI-07 (ein zweiter Browserkontext sieht die Aenderung ueber den Ereignisstrom
ohne Neuladen).

Die Tests fahren den Produktionsbuild des Frontends gegen einen echten
Uvicorn-Prozess mit genau einem Worker (D3) und Demo-Bestand (``demo_data``,
``POST /api/dev/demo``, F-UI-05). Der Netzwerk- und Fehlerwaechter der
Page-Fixtures meldet fremde Anfragen und Konsolen-/Seitenfehler als Testfehler
(Review-Checkliste AGENTS.md). Es gibt keinen echten Bankzugriff (D8, N-SEC-02);
die Wisch-Aktionen des Touch-Modus folgen mit M7.

Die Buchungsliste ist seit T-131 virtualisiert, daher arbeitet der Test auf den
tatsaechlich gerenderten Zeilen (erste ungepruefte gebuchte Zeile der ersten
Seite) und adressiert sie ueber ``data-transaction-id``.
"""

from __future__ import annotations

import time

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Locator, Page, expect

pytestmark = pytest.mark.e2e

#: Desktop-Viewport nach D7 (1440x900).
_DESKTOP_VIEWPORT = {"width": 1440, "height": 900}

#: Mindestgroesse der Trefferflaeche im Touch-Modus (F-MOB-02).
_TAP_TARGET_MIN = 48

#: Text der Statusmarke einer vorgemerkten Buchung (F-BUC-02).
_PENDING_BADGE = "Vorgemerkt"


def _row_selector(transaction_id: int) -> str:
    """CSS-Selektor der Zeile einer bestimmten Buchung (F-BUC-04)."""

    return f'li[data-transaction-id="{transaction_id}"]'


def _rows(page: Page) -> Locator:
    """Alle gerenderten Zeilen der Buchungsliste (F-BUC-04)."""

    return page.locator('li[data-testid="transaction-row"]')


def _is_pending(row: Locator) -> bool:
    """True, wenn die Zeile eine vorgemerkte Buchung zeigt (F-BUC-02)."""

    return _PENDING_BADGE in row.inner_text()


def _first_unchecked_row(page: Page, *, pending: bool) -> Locator:
    """Erste gerenderte, ungepruefte Zeile (vorgemerkt oder gebucht).

    Vorgemerkte Zeilen stehen ausserhalb des virtuellen Bereichs und sind stabil;
    gebuchte Zeilen liegen im virtuellen Fenster (T-131). Der Test nutzt fuer das
    Umschalten eine vorgemerkte Zeile: F-ABS-01 erlaubt dort "geprueft", nur
    "abgestimmt" ist gesperrt (eigenes Testverfahren).
    """

    rows = _rows(page)
    expect(rows.first).to_be_visible()
    for index in range(rows.count()):
        row = rows.nth(index)
        if _is_pending(row) is not pending:
            continue
        marker = row.get_by_role("button", name="Geprueft", exact=True)
        if marker.get_attribute("aria-pressed") == "false":
            return row
    raise AssertionError("Keine passende ungepruefte Buchung im Demo-Bestand.")


def _first_pending_row(page: Page) -> Locator | None:
    """Erste gerenderte vorgemerkte Zeile, sonst ``None`` (F-BUC-02)."""

    rows = _rows(page)
    for index in range(rows.count()):
        row = rows.nth(index)
        if _is_pending(row):
            return row
    return None


def _open_account(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet die Buchungsliste eines Kontos und wartet auf die Zeilen (F-BUC-01)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(_rows(page).first).to_be_visible()


def _marker(page: Page, transaction_id: int, label: str) -> Locator:
    """Die Markerschaltflaeche einer Buchung (F-BUC-04)."""

    return page.locator(_row_selector(transaction_id)).get_by_role("button", name=label, exact=True)


def _wait_flag(client: httpx.Client, transaction_id: int, field: str, expected: bool, *, timeout: float = 15.0) -> None:
    """Wartet, bis das Kennzeichen am Server den Zielwert traegt (F-CON-01)."""

    deadline = time.monotonic() + timeout
    value: object = None
    while time.monotonic() < deadline:
        value = client.get(f"/api/transactions/{transaction_id}").json().get(field)
        if value is expected:
            return
        time.sleep(0.2)
    raise AssertionError(f"{field} war {value!r}, erwartet {expected!r} (F-CON-01).")


def test_marker_setzen_und_zuruecksetzen_f_buc_04(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Marker schalten geprueft direkt in der Zeile um, ohne zu navigieren (F-BUC-04).

    F-ABS-01/02: setzen und zuruecksetzen. F-CON-01: der Klick sendet den
    Zielwert; der Server schaltet nicht selbst um.
    """

    account_id = demo_data[0]
    list_url = f"/api/accounts/{account_id}/transactions"
    _open_account(desktop_page, e2e_server.base_url, account_id)

    row = _first_unchecked_row(desktop_page, pending=True)
    transaction_id = int(row.get_attribute("data-transaction-id") or "0")
    marker = _marker(desktop_page, transaction_id, "Geprueft")
    expect(marker).to_have_attribute("aria-pressed", "false")

    # Setzen: sofort sichtbar (optimistisch), dann am Server bestaetigt. Der Klick
    # navigiert nicht zur Detailroute und oeffnet keine Auswahlleiste (M6).
    url_before = desktop_page.url
    with desktop_page.expect_response(lambda r: list_url in r.url and r.request.method == "GET"):
        marker.click()
    expect(marker).to_have_attribute("aria-pressed", "true")
    assert desktop_page.url == url_before, "Klick auf den Marker darf nicht navigieren."
    assert f"/konten/{account_id}" in desktop_page.url
    # Der Marker-Klick waehlt nicht aus: die Leiste bleibt bei "Nichts ausgewaehlt".
    expect(desktop_page.get_by_test_id("selection-bar")).to_contain_text("Nichts ausgewaehlt")
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _wait_flag(client, transaction_id, "checked", True)

    # Zuruecksetzen: erst nach dem bestaetigten Stand, damit der Zielwert "falsch" ist.
    expect(marker).to_be_enabled()
    with desktop_page.expect_response(lambda r: list_url in r.url and r.request.method == "GET"):
        marker.click()
    expect(marker).to_have_attribute("aria-pressed", "false")
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _wait_flag(client, transaction_id, "checked", False)


def test_doppelklick_setzt_endzustand_f_con_01(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Ein schneller Doppelklick auf den Marker ergibt den richtigen Endzustand (F-CON-01).

    Der Zielwert stammt aus dem bestaetigten Stand, daher senden beide Klicks
    denselben Wert (Setz-Semantik). Der Endzustand ist eindeutig gesetzt.
    """

    _open_account(desktop_page, e2e_server.base_url, demo_data[0])
    row = _first_unchecked_row(desktop_page, pending=True)
    transaction_id = int(row.get_attribute("data-transaction-id") or "0")
    marker = _marker(desktop_page, transaction_id, "Geprueft")
    expect(marker).to_have_attribute("aria-pressed", "false")

    marker.dblclick()
    expect(marker).to_have_attribute("aria-pressed", "true")
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        _wait_flag(client, transaction_id, "checked", True)


def test_zweiter_kontext_sieht_aenderung_per_sse_f_ui_07(
    e2e_server, browser: Browser, desktop_page: Page, demo_data: list[int]
) -> None:
    """Ein zweiter Kontext sieht die Marker-Aenderung ueber den Strom (F-UI-07, F-CON-04).

    Der Klick in Kontext B loest ``transaction.changed`` aus; Kontext A laedt die
    betroffene Buchungsliste neu, ohne das Dokument neu zu laden und ohne eine
    zweite Ereignisverbindung aufzubauen.
    """

    account_id = demo_data[0]
    list_url = f"/api/accounts/{account_id}/transactions"

    events: list[str] = []
    desktop_page.on(
        "request",
        lambda request: (
            events.append(request.url) if "/api/events" in request.url and request.method == "GET" else None
        ),
    )

    with desktop_page.expect_request(lambda r: list_url in r.url and r.method == "GET"):
        with desktop_page.expect_request(lambda r: "/api/events" in r.url):
            desktop_page.goto(f"{e2e_server.base_url}/konten/{account_id}?period=all", wait_until="load")

    row_a = _first_unchecked_row(desktop_page, pending=True)
    transaction_id = int(row_a.get_attribute("data-transaction-id") or "0")
    marker_a = _marker(desktop_page, transaction_id, "Geprueft")
    expect(marker_a).to_have_attribute("aria-pressed", "false")
    assert len(events) == 1, f"Genau eine Ereignisverbindung erwartet: {events}"

    context_b: BrowserContext = browser.new_context(viewport=_DESKTOP_VIEWPORT)
    try:
        page_b = context_b.new_page()
        _open_account(page_b, e2e_server.base_url, account_id)
        marker_b = _marker(page_b, transaction_id, "Geprueft")
        marker_b.scroll_into_view_if_needed()
        expect(marker_b).to_be_visible()
        with desktop_page.expect_request(lambda r: list_url in r.url and r.method == "GET", timeout=15000):
            marker_b.click()
        with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
            _wait_flag(client, transaction_id, "checked", True)
    finally:
        context_b.close()

    # Kontext A zeigt die Aenderung ohne Neuladen und ohne zweite Ereignisverbindung.
    assert desktop_page.evaluate("performance.getEntriesByType('navigation').length") == 1
    assert len(events) == 1, f"Keine Neuverbindung erwartet: {events}"
    expect(marker_a).to_have_attribute("aria-pressed", "true")


def test_vorgemerkt_abgestimmt_nicht_bedienbar_und_422_f_abs_01(
    e2e_server, desktop_page: Page, demo_data: list[int]
) -> None:
    """Eine vorgemerkte Buchung laesst sich nicht abstimmen (F-ABS-01).

    Der Marker "abgestimmt" ist nicht bedienbar; ein direkter API-Aufruf wird mit
    422 und Klartext abgewiesen (Schutz auch ohne die Oberflaeche).
    """

    row = None
    for account_id in demo_data:
        _open_account(desktop_page, e2e_server.base_url, account_id)
        row = _first_pending_row(desktop_page)
        if row is not None:
            break
    assert row is not None, "Keine vorgemerkte Buchung im Demo-Bestand."
    transaction_id = int(row.get_attribute("data-transaction-id") or "0")

    expect(_marker(desktop_page, transaction_id, "Abgestimmt")).to_be_disabled()
    expect(_marker(desktop_page, transaction_id, "Geprueft")).to_be_enabled()

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.put(f"/api/transactions/{transaction_id}/reconciled", json={"value": True})
    assert response.status_code == 422, response.text
    assert "abstimmen" in response.json().get("message", "").lower()


def test_marker_im_touch_modus_mindestens_48_px_f_mob_02(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Im Touch-Modus bleiben die Marker sichtbar und mindestens 48 px bedienbar (F-MOB-02)."""

    _open_account(mobile_page, e2e_server.base_url, demo_data[0])
    row = _rows(mobile_page).first
    expect(row).to_be_visible()

    for label in ("Geprueft", "Abgestimmt"):
        marker = row.get_by_role("button", name=label, exact=True)
        expect(marker).to_be_visible()
        box = marker.bounding_box()
        assert box is not None, f"Marker {label!r} hat keine Bounding-Box."
        assert box["width"] >= _TAP_TARGET_MIN, box
        assert box["height"] >= _TAP_TARGET_MIN, box
