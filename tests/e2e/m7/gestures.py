"""Touch-Gesten-Helfer ueber das CDP-Input-Protokoll (T-162, D7).

Playwrights High-Level-API (``mouse``, ``touchscreen.tap``) bildet weder Langdruck
noch praezise Wischpfade ab. Die M7-Touch-Tests brauchen aber genau diese Gesten,
damit sie im echten Mobil-Kontext (390x844, ``has_touch``, D7/F-MOB-15) laufen:
F-MOB-07 (Auswahlmodus per langem Druecken), F-MOB-08 (Wisch-Aktionen auf der
Buchungszeile) und F-MOB-10 (Ansicht aktualisieren durch Herunterziehen).

Die Helfer senden rohe Touch-Ereignisse ueber ``Input.dispatchTouchEvent`` der
Chrome-DevTools-Schnittstelle:

- :func:`long_press` drueckt einen Locator ``duration_ms`` lang
  (Dauer parametrisierbar),
- :func:`swipe_left` und :func:`swipe_right` wischen horizontal ueber einen
  Locator,
- :func:`pull_down` zieht einen Scroll-Container nach unten (F-MOB-10).

Die Helfer navigieren nicht und kennen keine Fachlogik; die Tests pruefen sie in
``tests/e2e/m7/test_m7_smoke.py`` gegen eine Testseite (``page.set_content``).
Es werden keine echten Bank- oder Kontodaten verwendet.
"""

from __future__ import annotations

from playwright.sync_api import CDPSession, Locator, Page

#: Standardanzahl der Zwischenschritte eines Wischpfades.
DEFAULT_MOVE_STEPS = 12

#: Standarddauer eines Langdrucks in Millisekunden (F-MOB-07).
DEFAULT_LONG_PRESS_MS = 700


def _new_cdp(page: Page) -> CDPSession:
    """Oeffnet eine CDP-Sitzung fuer die Seite (Input-Domain)."""

    return page.context.new_cdp_session(page)


def _touch_point(x: float, y: float) -> dict[str, float]:
    """Ein Touch-Punkt fuer ``Input.dispatchTouchEvent``."""

    return {"x": float(x), "y": float(y), "radiusX": 2.0, "radiusY": 2.0, "force": 1.0}


def _dispatch(cdp: CDPSession, event_type: str, points: list[dict[str, float]]) -> None:
    """Sendet ein Touch-Ereignis ueber CDP."""

    cdp.send("Input.dispatchTouchEvent", {"type": event_type, "touchPoints": points})


def _bounding_box(locator: Locator) -> dict[str, float]:
    """Bounding-Box eines Locators; Fehler, wenn sie nicht messbar ist."""

    box = locator.bounding_box()
    if box is None:
        raise AssertionError("Locator hat keine Bounding-Box (nicht sichtbar?).")
    return box


def _linear_drag(
    page: Page,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    duration_ms: int,
    steps: int,
) -> None:
    """Zieht einen Finger linear von ``start`` nach ``end``.

    ``duration_ms`` verteilt sich gleichmaessig auf ``steps`` Zwischenschritte,
    damit die Geste als Folge von ``touchmove``-Ereignissen ankommt.
    """

    if steps < 1:
        raise ValueError("steps muss mindestens 1 sein.")
    cdp = _new_cdp(page)
    _dispatch(cdp, "touchStart", [_touch_point(*start)])
    delay_ms = max(0.0, float(duration_ms)) / steps
    for step in range(1, steps + 1):
        fraction = step / steps
        x = start[0] + (end[0] - start[0]) * fraction
        y = start[1] + (end[1] - start[1]) * fraction
        _dispatch(cdp, "touchMove", [_touch_point(x, y)])
        if delay_ms:
            page.wait_for_timeout(int(round(delay_ms)))
    _dispatch(cdp, "touchEnd", [])
    cdp.detach()


def long_press(page: Page, locator: Locator, *, duration_ms: int = DEFAULT_LONG_PRESS_MS) -> None:
    """Drueckt die Mitte eines Locators ``duration_ms`` lang (F-MOB-07)."""

    box = _bounding_box(locator)
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    cdp = _new_cdp(page)
    _dispatch(cdp, "touchStart", [_touch_point(x, y)])
    page.wait_for_timeout(duration_ms)
    _dispatch(cdp, "touchEnd", [])
    cdp.detach()


def _swipe(
    page: Page,
    locator: Locator,
    *,
    direction: str,
    fraction: float,
    duration_ms: int,
    steps: int,
) -> float:
    """Wischt horizontal ueber einen Locator; gibt die Strecke (Vorzeichen) zurueck."""

    if direction not in ("left", "right"):
        raise ValueError("direction muss 'left' oder 'right' sein.")
    if not 0 < fraction <= 1:
        raise ValueError("fraction muss in (0, 1] liegen.")
    box = _bounding_box(locator)
    y = box["y"] + box["height"] / 2
    center_x = box["x"] + box["width"] / 2
    span = box["width"] * fraction
    low = center_x - span / 2
    high = center_x + span / 2
    start_x, end_x = (high, low) if direction == "left" else (low, high)
    _linear_drag(page, (start_x, y), (end_x, y), duration_ms=duration_ms, steps=steps)
    return end_x - start_x


def swipe_left(
    page: Page,
    locator: Locator,
    *,
    fraction: float = 0.6,
    duration_ms: int = 300,
    steps: int = DEFAULT_MOVE_STEPS,
) -> float:
    """Wischt auf einem Locator von rechts nach links (F-MOB-08).

    Gibt die horizontale Strecke in CSS-Pixeln als negativen Wert zurueck.
    """

    return _swipe(
        page,
        locator,
        direction="left",
        fraction=fraction,
        duration_ms=duration_ms,
        steps=steps,
    )


def swipe_right(
    page: Page,
    locator: Locator,
    *,
    fraction: float = 0.6,
    duration_ms: int = 300,
    steps: int = DEFAULT_MOVE_STEPS,
) -> float:
    """Wischt auf einem Locator von links nach rechts (F-MOB-08).

    Gibt die horizontale Strecke in CSS-Pixeln als positiven Wert zurueck.
    """

    return _swipe(
        page,
        locator,
        direction="right",
        fraction=fraction,
        duration_ms=duration_ms,
        steps=steps,
    )


def pull_down(
    page: Page,
    locator: Locator,
    *,
    distance: float = 200.0,
    duration_ms: int = 350,
    steps: int = DEFAULT_MOVE_STEPS,
) -> None:
    """Zieht einen Scroll-Container nach unten (F-MOB-10).

    Startet knapp unter dem oberen Rand des Containers und zieht um ``distance``
    CSS-Pixel nach unten.
    """

    if distance <= 0:
        raise ValueError("distance muss positiv sein.")
    box = _bounding_box(locator)
    x = box["x"] + box["width"] / 2
    start_y = box["y"] + min(16.0, box["height"] / 4)
    end_y = start_y + distance
    _linear_drag(page, (x, start_y), (x, end_y), duration_ms=duration_ms, steps=steps)
