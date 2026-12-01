"""Browser-E2E-Test der SSE-Anbindung (T-126, F-UI-07, F-CON-04).

Der Test belegt in einem echten Browser gegen den echten Server, dass

1. die Anwendung ueber die Provider-Kette (``frontend/src/app/providers.tsx``)
   genau **eine dauerhafte** Verbindung zu ``GET /api/events`` aufbaut
   (``Accept: text/event-stream``), und
2. eine Aenderung, die eine zweite Sitzung ueber die API ausloest, in der ersten
   Sitzung eine **neue Abfrage der betroffenen Liste** ausloest
   (``GET /api/accounts/{id}/transactions``) und die Anzeige aktualisiert -
   **ohne** Neuladen des Dokuments und **ohne** eine zweite
   ``EventSource``-Verbindung (F-UI-07: Ereignisse invalidieren die Abfrage,
   F-CON-04).

Geprueft wird an der bestehenden Buchungsliste (T-129): In Sitzung A ist die
Abfrage ``['transactions','account',{id},...]`` aktiv; Sitzung B setzt per API
das Kennzeichen "geprueft" (``PUT /api/transactions/{id}/checked``), der Server
meldet ``transaction.changed``, und die Liste zeigt danach die Marke. Die
Zuordnung Ereignistyp -> Abfrage und die Verdrahtung sind zusaetzlich in
``frontend/src/api/events.test.ts`` und ``frontend/src/hooks/useServerEvents.test.ts``
belegt; das Umschalten der Marke in der Zeile selbst folgt mit T-132.

Es gibt keinen echten Bankzugriff (D8, N-SEC-02); der Netzwerkwaechter der
Page-Fixtures meldet fremde Anfragen und Konsolen-/Seitenfehler als Testfehler.
"""

from __future__ import annotations

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Request, expect

pytestmark = pytest.mark.e2e

_DESKTOP_VIEWPORT = {"width": 1440, "height": 900}

#: Die geprueft-Marke der Buchungszeile (F-BUC-04); _reconciled_ nutzt ein
#: anderes Symbol (lucide-check-check) und wird dadurch nicht mitgezaehlt.
_CHECKED_MARKER = 'li[data-testid="transaction-row"] svg.lucide-check.text-success'


def _is_events_request(request: Request) -> bool:
    """True, wenn die Anfrage den Ereignisstrom ``GET /api/events`` trifft."""

    return "/api/events" in request.url and request.method == "GET"


def _list_path(account_id: int) -> str:
    """API-Pfad der Buchungsliste eines Kontos (F-BUC-01)."""

    return f"/api/accounts/{account_id}/transactions"


def _list_rows(client: httpx.Client, account_id: int) -> list[dict]:
    """Liest die erste Seite der Buchungsliste (Vormerkungen und Tagesgruppen)."""

    response = client.get(_list_path(account_id), params={"period": "all"})
    assert response.status_code == 200, response.text
    body = response.json()
    rows: list[dict] = []
    pending = body.get("pending")
    if pending:
        rows.extend(pending.get("items", []))
    for day in body.get("days", []):
        rows.extend(day.get("transactions", []))
    return rows


def _pick_unchecked_transaction(client: httpx.Client, account_ids: list[int]) -> tuple[int, dict] | None:
    """Waehlt Konto und gebuchte, noch ungepruefte Buchung aus dem Demo-Bestand."""

    for account_id in account_ids:
        for row in _list_rows(client, account_id):
            if row.get("status") != "vorgemerkt" and not row.get("checked"):
                return account_id, row
    return None


def test_app_oeffnet_ereignisstrom(e2e_server, desktop_page: Page) -> None:
    """Die App baut beim Laden genau eine dauerhafte Ereignisverbindung auf (F-UI-07)."""

    events_requests: list[str] = []
    desktop_page.on(
        "request",
        lambda request: events_requests.append(request.url) if _is_events_request(request) else None,
    )

    with desktop_page.expect_request(_is_events_request) as info:
        desktop_page.goto(e2e_server.base_url, wait_until="load")

    request = info.value
    # Server-Sent Events: der Browser verlangt einen Ereignisstrom.
    accept = request.headers.get("accept", "")
    assert "text/event-stream" in accept, f"Erwartet text/event-stream, war: {accept!r}"
    # Die App blieb auf dem geladenen Dokument (kein Neuladen nur wegen SSE).
    assert desktop_page.evaluate("performance.getEntriesByType('navigation').length") == 1
    assert len(events_requests) == 1, f"Genau eine Ereignisverbindung erwartet: {events_requests}"


def test_zweiter_kontext_aktualisiert_ohne_neuladen(
    e2e_server,
    browser: Browser,
    desktop_page: Page,
    demo_data: list[int],
) -> None:
    """Aenderung aus Sitzung B loest in Sitzung A einen Refetch ohne Neuladen aus.

    F-UI-07/F-CON-04: Der Ereignisstrom invalidiert die Abfrage; die Liste laedt
    nach, das Dokument bleibt geladen und die Ereignisverbindung bleibt bestehen.
    """

    with httpx.Client(base_url=e2e_server.base_url, timeout=15.0) as client:
        picked = _pick_unchecked_transaction(client, demo_data)
    assert picked is not None, "Keine ungepruefte gebuchte Buchung im Demo-Bestand."
    account_id, transaction = picked
    list_url = _list_path(account_id)

    events_requests: list[str] = []
    desktop_page.on(
        "request",
        lambda request: events_requests.append(request.url) if _is_events_request(request) else None,
    )

    # Kontext A: Buchungsliste des Kontos oeffnen (aktive Abfrage) und
    # Ereignisstrom aufbauen.
    with desktop_page.expect_request(lambda r: list_url in r.url and r.method == "GET"):
        with desktop_page.expect_request(_is_events_request):
            desktop_page.goto(f"{e2e_server.base_url}/konten/{account_id}?period=all", wait_until="load")

    expect(desktop_page.locator('li[data-testid="transaction-row"]').first).to_be_visible()
    markers_before = desktop_page.locator(_CHECKED_MARKER).count()
    assert len(events_requests) == 1, f"Genau eine Ereignisverbindung erwartet: {events_requests}"

    # Kontext B: eigene Sitzung; Kennzeichen per API setzen (loest
    # transaction.changed aus). Der Refetch der Liste in Kontext A wird VOR dem
    # Ausloesen erwartet.
    context_b: BrowserContext = browser.new_context(viewport=_DESKTOP_VIEWPORT)
    try:
        page_b = context_b.new_page()
        page_b.goto(e2e_server.base_url, wait_until="load")
        with desktop_page.expect_request(lambda r: list_url in r.url and r.method == "GET", timeout=15000):
            status = page_b.evaluate(
                """
                (args) =>
                  fetch(`/api/transactions/${args.id}/checked`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ value: true, version: args.version }),
                  }).then((response) => response.status)
                """,
                {"id": transaction["id"], "version": transaction["version"]},
            )
        assert status == 200, f"Kennzeichen setzen fehlgeschlagen: Status {status}"
    finally:
        context_b.close()

    # Kontext A zeigt die Aenderung ohne Neuladen und ohne zweite Verbindung:
    # das Dokument blieb geladen, der Strom blieb derselbe, und die Liste zeigt
    # jetzt eine geprueft-Marke mehr.
    assert desktop_page.evaluate("performance.getEntriesByType('navigation').length") == 1
    assert len(events_requests) == 1, f"Keine Neuverbindung erwartet: {events_requests}"
    expect(desktop_page.locator(_CHECKED_MARKER)).to_have_count(markers_before + 1)
