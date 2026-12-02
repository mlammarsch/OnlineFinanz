"""M7-Smoke der Gesten-Helfer (T-162, D7).

Prueft die neuen Touch-Helfer aus ``tests/e2e/m7/gestures.py`` gegen eine
statische Testseite (``page.set_content``) im echten Mobil-Kontext
(390x844, ``has_touch``, ``is_mobile``; D7/F-MOB-15) - ohne Server, ohne
Fachlogik und ohne fremde Anfragen:

- der Mobil-Kontext traegt die Touch-Faehigkeit,
- :func:`gestures.long_press` haelt die parametrisierte Dauer,
- :func:`gestures.swipe_left`/``swipe_right`` bewegen horizontal auf einem
  Locator in die jeweilige Richtung,
- :func:`gestures.pull_down` zieht einen Scroll-Container nach unten.

Damit ist die Geste-Infrastruktur belegt, auf der die M7-Touch-Tests
(T-170/F-MOB-07, T-173/F-MOB-08, T-181/F-MOB-10) aufbauen. Alle Daten sind
erfunden; es gibt keinen Netzwerkzugriff auf Banken (D8, N-SEC-02).

Referenzierte Anforderungen: F-MOB-07, F-MOB-08, F-MOB-10, F-MOB-15, D7.
"""

from __future__ import annotations

from typing import Any

import pytest
from playwright.sync_api import Page, expect

import gestures

pytestmark = pytest.mark.e2e

#: Mobil-Viewport nach D7/F-MOB-15.
VIEWPORT_WIDTH = 390
VIEWPORT_HEIGHT = 844

#: Oberkante/Hoehe des Scroll-Containers in der Testseite (CSS-Pixel).
_SCROLL_TOP = 180.0
_SCROLL_HEIGHT = 320.0

_TOUCH_PAGE = """<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <title>Gesten-Smoke</title>
  <style>
    html, body { margin: 0; padding: 0; }
    #target {
      position: absolute; top: 40px; left: 20px;
      width: 240px; height: 80px; background: #ddd; touch-action: none;
    }
    #scroll {
      position: absolute; top: 180px; left: 0;
      width: 390px; height: 320px; overflow-y: auto;
      background: #eee; touch-action: none;
    }
    #filler { height: 1200px; }
  </style>
</head>
<body>
  <div id="target">Ziel</div>
  <div id="scroll"><div id="filler"></div></div>
  <script>
    window.__touchEvents = [];
    function record(type, event) {
      var point = (event.touches && event.touches[0])
        || (event.changedTouches && event.changedTouches[0]);
      window.__touchEvents.push({
        type: type,
        x: point ? point.clientX : null,
        y: point ? point.clientY : null,
        t: performance.now()
      });
    }
    ["touchstart", "touchmove", "touchend"].forEach(function (name) {
      document.addEventListener(name, function (event) { record(name, event); }, { passive: true });
    });
  </script>
</body>
</html>
"""


def _open_touch_page(page: Page) -> None:
    """Laedt die Testseite und wartet auf das Ziel-Element."""

    page.set_content(_TOUCH_PAGE)
    expect(page.locator("#target")).to_be_visible()


def _events(page: Page) -> list[dict[str, Any]]:
    """Die aufgezeichneten Touch-Ereignisse der Testseite."""

    return page.evaluate("() => window.__touchEvents")


def _moves(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [event for event in events if event["type"] == "touchmove"]


def test_mobil_kontext_390x844_mit_touch(mobile_page: Page) -> None:
    """Der Mobil-Kontext traegt 390x844 und die Touch-Faehigkeit (D7, F-MOB-15)."""

    page = mobile_page
    assert page.viewport_size == {"width": VIEWPORT_WIDTH, "height": VIEWPORT_HEIGHT}
    _open_touch_page(page)
    # ``has_touch`` schaltet die Touch-Emulation ein; der verlaessliche Nachweis ist
    # die Touch-Punktzahl (``ontouchstart`` fehlt auf ``about:blank`` teils noch).
    assert page.evaluate("() => navigator.maxTouchPoints") >= 1


def test_long_press_haelt_die_konfigurierte_dauer(mobile_page: Page) -> None:
    """Langdruck haelt die parametrisierbare Dauer und bewegt sich nicht (F-MOB-07)."""

    page = mobile_page
    _open_touch_page(page)
    gestures.long_press(page, page.locator("#target"), duration_ms=600)

    events = _events(page)
    starts = [event for event in events if event["type"] == "touchstart"]
    ends = [event for event in events if event["type"] == "touchend"]
    assert starts and ends, events
    held_ms = ends[-1]["t"] - starts[0]["t"]
    assert held_ms >= 500, f"Langdruck zu kurz gehalten: {held_ms:.0f} ms"
    # Kein Wischen: Start- und Endkoordinate sind gleich.
    assert starts[0]["x"] == ends[-1]["x"]
    assert starts[0]["y"] == ends[-1]["y"]


def test_swipe_left_bewegt_nach_links(mobile_page: Page) -> None:
    """Wischen nach links bewegt horizontal in negative Richtung (F-MOB-08)."""

    page = mobile_page
    _open_touch_page(page)
    distance = gestures.swipe_left(page, page.locator("#target"))

    assert distance < 0
    events = _events(page)
    moves = _moves(events)
    assert len(moves) >= 2, f"zu wenige Wischschritte: {events}"
    xs = [event["x"] for event in events if event["x"] is not None]
    assert xs[-1] < xs[0], xs
    assert abs((xs[-1] - xs[0]) - distance) < 1.0, (xs, distance)
    # Rein horizontal: die y-Koordinate bleibt konstant.
    ys = [event["y"] for event in events if event["y"] is not None]
    assert max(ys) - min(ys) < 1.0, ys


def test_swipe_right_bewegt_nach_rechts(mobile_page: Page) -> None:
    """Wischen nach rechts bewegt horizontal in positive Richtung (F-MOB-08)."""

    page = mobile_page
    _open_touch_page(page)
    distance = gestures.swipe_right(page, page.locator("#target"))

    assert distance > 0
    events = _events(page)
    moves = _moves(events)
    assert len(moves) >= 2, f"zu wenige Wischschritte: {events}"
    xs = [event["x"] for event in events if event["x"] is not None]
    assert xs[-1] > xs[0], xs
    assert abs((xs[-1] - xs[0]) - distance) < 1.0, (xs, distance)


def test_pull_down_zieht_den_scrollcontainer(mobile_page: Page) -> None:
    """Herunterziehen startet im Container und bewegt vertikal nach unten (F-MOB-10)."""

    page = mobile_page
    _open_touch_page(page)
    gestures.pull_down(page, page.locator("#scroll"), distance=180)

    events = _events(page)
    moves = _moves(events)
    assert moves, f"kein Wischschritt: {events}"
    ys = [event["y"] for event in events if event["y"] is not None]
    assert ys[-1] - ys[0] >= 150, ys
    # Der Startpunkt liegt im Container (Oberkante/Hoehe der Testseite).
    assert _SCROLL_TOP <= events[0]["y"] <= _SCROLL_TOP + _SCROLL_HEIGHT, events[0]
