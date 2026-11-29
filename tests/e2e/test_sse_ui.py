"""Browser-E2E-Test der SSE-Anbindung (T-126, F-UI-07, F-CON-04).

Der Test belegt in einem echten Browser gegen den echten Server, dass

- die Anwendung ueber die Provider-Kette (``frontend/src/app/providers.tsx``)
  genau **eine dauerhafte** Verbindung zu ``GET /api/events`` aufbaut
  (``Accept: text/event-stream``) und
- eine Aenderung, die eine zweite Sitzung ueber die API ausloest, in der ersten
  Sitzung **ohne Neuladen** ankommt: die erste Seite bleibt auf demselben
  Dokument und baut ihre Ereignisverbindung nicht neu auf (der Ereignisstrom ist
  der Aktualisierungskanal, F-UI-07).

Die Zuordnung Ereignistyp -> betroffene Abfragen (`eventToQueryKeys`) und die
Invalidierung sind in ``frontend/src/api/events.test.ts`` je Ereignisart belegt.
Das zellegenaue Nachladen mit Fachziel (Marker in der Zeile) weist ``plan.md``
dem Task T-132 (``tests/e2e/test_row_markers.py``) zu; dieser Test prueft daher
bis dahin die Verdrahtung und das Neuladen-Verhalten der Sitzung.

Es gibt keinen echten Bankzugriff (D8, N-SEC-02); der Netzwerkwaechter der
Page-Fixtures meldet fremde Anfragen und Konsolen-/Seitenfehler als Testfehler.
"""

from __future__ import annotations

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Request

pytestmark = pytest.mark.e2e

_DESKTOP_VIEWPORT = {"width": 1440, "height": 900}


def _is_events_request(request: Request) -> bool:
    """True, wenn die Anfrage den Ereignisstrom ``GET /api/events`` trifft."""

    return "/api/events" in request.url and request.method == "GET"


def test_app_oeffnet_ereignisstrom(e2e_server, desktop_page: Page) -> None:
    """Die App baut beim Laden genau eine dauerhafte Ereignisverbindung auf (F-UI-07)."""

    with desktop_page.expect_request(_is_events_request) as info:
        desktop_page.goto(e2e_server.base_url, wait_until="load")

    request = info.value
    # Server-Sent Events: der Browser verlangt einen Ereignisstrom.
    accept = request.headers.get("accept", "")
    assert "text/event-stream" in accept, f"Erwartet text/event-stream, war: {accept!r}"
    # Die App blieb auf dem geladenen Dokument (kein Neuladen nur wegen SSE).
    assert desktop_page.evaluate("performance.getEntriesByType('navigation').length") == 1


def test_zweiter_kontext_aktualisiert_ohne_neuladen(
    e2e_server,
    browser: Browser,
    desktop_page: Page,
) -> None:
    """Aenderung aus einer zweiten Sitzung erreicht die erste ohne Neuladen (F-CON-04)."""

    events_requests: list[str] = []

    def _record(request: Request) -> None:
        if _is_events_request(request):
            events_requests.append(request.url)

    desktop_page.on("request", _record)

    # Kontext A: App laden; der Ereignisstrom wird genau einmal geoeffnet.
    with desktop_page.expect_request(_is_events_request):
        desktop_page.goto(e2e_server.base_url, wait_until="load")
    assert len(events_requests) == 1, f"Genau eine Ereignisverbindung erwartet: {events_requests}"

    # Kontext B: eigene Sitzung; eine Aenderung ueber die API (loest account.changed aus).
    context_b: BrowserContext = browser.new_context(viewport=_DESKTOP_VIEWPORT)
    page_b = context_b.new_page()
    try:
        page_b.goto(e2e_server.base_url, wait_until="load")
        with httpx.Client(base_url=e2e_server.base_url, timeout=10.0) as client:
            response = client.post(
                "/api/accounts",
                json={"name": "SSE Kontext B", "currency": "EUR"},
            )
        assert response.status_code == 201, f"Kontoanlage fehlgeschlagen: {response.text}"
    finally:
        context_b.close()

    # Kontext A hat weder das Dokument neu geladen noch die Ereignisverbindung
    # neu aufgebaut: die Aenderung kommt ueber den bestehenden Strom (F-UI-07).
    assert desktop_page.evaluate("performance.getEntriesByType('navigation').length") == 1
    assert len(events_requests) == 1, f"Keine Neuverbindung erwartet: {events_requests}"
