"""Browser-E2E-Designpruefungen (T-133, F-DES-11).

Die Tests fahren das gebaute Frontend gegen einen Uvicorn-Prozess mit einem
Worker (D3, ``e2e_server``, ``FINUE_DEV_MODE=1``, D6) und pruefen die Vorgaben
aus F-DES-11 in einem echten Browser, je in **Hell und Dunkel**:

- **axe-core AA**: ``axe-core`` wird aus dem lokalen npm-Paket
  (``frontend/node_modules/axe-core/axe.min.js``, D6/T-116) per
  ``add_script_tag`` eingespielt - keine Anfrage an einen fremden Server
  (N-SEC-05) - und laeuft auf ``/design`` und auf ``/`` (mit Demo-Daten) gegen
  die Regeln ``wcag2a``, ``wcag2aa``, ``wcag21aa`` und ``wcag22aa`` mit dem
  Ergebnis **0 Verstoesse**.
- **Schrift Inter lokal**: ``document.fonts`` enthaelt eine geladene
  ``Inter Variable``; die zugehoerige Antwort kommt von der eigenen Herkunft und
  ist WOFF2 (F-DES-01, self-hosted, N-SEC-05).
- **Radien**: berechneter ``border-radius`` der Karte ist ``16px`` und der
  Schaltflaeche ``12px`` (F-DES-03) - ueber ``data-testid`` auf der Designseite.
- **Fokusrahmen**: nach ``Tab`` traegt das fokussierte Element einen sichtbaren
  Fokusrahmen (``:focus-visible`` mit Schatten, F-DES-06).
- **Keine fremden Anfragen**: jede Anfrage der Seite ist same-origin
  (N-SEC-05, Review-Checkliste AGENTS.md).
- **Bildschirmfotos**: ``/design`` in Hell und Dunkel nach
  ``projects/finanzuebersicht/artifacts/M5-design-light.png`` und ``-dark.png``.

Der Netzwerkwaechter der Page-Fixtures meldet fremde Anfragen und Konsolen-/
Seitenfehler zusaetzlich als Testfehler. Es gibt keinen Bankzugriff und keine
echten Zugangsdaten (D8, N-SEC-01/02).

Interpretation der DoD-Zeile "fuer Light und Dark je auf /design und /":
Die Radien und der Fokusrahmen werden auf ``/design`` geprueft - das ist die
einzige Flaeche, die die Basiskomponenten (Karte, Schaltflaeche) mit
``data-testid`` sichtbar macht. axe-core, die Inter-Schrift und die
same-origin-Pruefung laufen auf beiden Seiten (``/design`` und ``/`` mit
Demo-Daten) in Hell und Dunkel.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Page, Request, Response

pytestmark = pytest.mark.e2e

_REPO_ROOT = Path(__file__).resolve().parents[2]

#: Lokales npm-Paket (T-116, D6); keine Fremdanfrage, Einspielen aus dem Dateisystem.
AXE_SCRIPT = _REPO_ROOT / "frontend" / "node_modules" / "axe-core" / "axe.min.js"

#: Zielverzeichnis der Bildschirmfotos (F-DES-11).
ARTIFACTS_DIR = _REPO_ROOT / "projects" / "finanzuebersicht" / "artifacts"

#: axe-core-Regeln nach F-DES-11.
AXE_RULES: tuple[str, ...] = ("wcag2a", "wcag2aa", "wcag21aa", "wcag22aa")

#: Erwartete berechnete Radien der Tokens (F-DES-03: 1rem / 0.75rem).
CARD_RADIUS = "16px"
CONTROL_RADIUS = "12px"

#: axe-core laeuft im Seitenkontext ueber das eingespielte ``window.axe``.
_AXE_RUN = """
(args) =>
  window.axe.run(document, { runOnly: { type: 'tag', values: args.rules } }).then((result) => ({
    violations: result.violations.map((violation) => ({
      id: violation.id,
      impact: violation.impact,
      help: violation.help,
      targets: violation.nodes.map((node) => node.target.join(' ')),
      nodes: violation.nodes.map((node) => ({
        target: node.target.join(' '),
        html: node.html,
        failureSummary: node.failureSummary,
      })),
    })),
  }))
"""

#: Alle geladenen Schriftfamilien samt Zustand (F-DES-01).
_FONTS = """
async () => {
  await document.fonts.ready;
  const faces = [];
  document.fonts.forEach((font) => {
    faces.push({ family: font.family, status: font.status });
  });
  return faces;
}
"""

#: Zustand des aktuell fokussierten Elements (F-DES-06).
_FOCUS_STATE = """
() => {
  const element = document.activeElement;
  if (element === null || element === document.body) {
    return null;
  }
  const style = getComputedStyle(element);
  return {
    focusVisible: element.matches(':focus-visible'),
    boxShadow: style.boxShadow,
    tag: element.tagName,
  };
}
"""

#: Anzahl der ``Tab``-Schritte bis zum ersten sichtbaren Fokusrahmen.
_MAX_TABS = 80


def _is_same_origin(url: str, base_url: str) -> bool:
    """True, wenn die URL zur eigenen Herkunft des Testservers gehoert."""

    return url == base_url or url.startswith(base_url + "/")


def _record_requests(page: Page, into: list[str]) -> None:
    """Sammelt jede Anfrage der Seite (fuer die same-origin-Pruefung, N-SEC-05)."""

    def handle(request: Request) -> None:
        into.append(request.url)

    page.on("request", handle)


def _record_font_urls(page: Page, into: list[str]) -> None:
    """Sammelt die Antwort-URLs der geladenen Schriftdateien (F-DES-01)."""

    def handle(response: Response) -> None:
        if response.request.resource_type == "font":
            into.append(response.url)

    page.on("response", handle)


def _run_axe(page: Page) -> list[dict[str, Any]]:
    """Spielt axe-core ein und liefert die Verstoesse der F-DES-11-Regeln."""

    page.add_script_tag(path=str(AXE_SCRIPT))
    result = page.evaluate(_AXE_RUN, {"rules": list(AXE_RULES)})
    return list(result["violations"])


def _assert_inter_local(page: Page, font_urls: list[str], base_url: str) -> None:
    """Inter ist geladen und wird von der eigenen Herkunft als WOFF2 ausgeliefert."""

    faces = page.evaluate(_FONTS)
    loaded = [face for face in faces if "Inter" in face["family"]]
    assert any(face["status"] == "loaded" for face in loaded), f"Inter nicht geladen: {faces!r}"

    assert font_urls, "Keine Schriftdatei geladen (Inter fehlt, F-DES-01)."
    for url in font_urls:
        assert _is_same_origin(url, base_url), f"Schrift von fremder Herkunft: {url}"
        assert url.endswith(".woff2"), f"Schrift nicht als WOFF2 ausgeliefert: {url}"


def _assert_only_same_origin(requests: list[str], base_url: str) -> None:
    """Jede Anfrage der Seite ist same-origin (N-SEC-05)."""

    http_urls = [url for url in requests if url.startswith("http")]
    foreign = [url for url in http_urls if not _is_same_origin(url, base_url)]
    assert not foreign, f"Anfragen an fremde Hosts: {foreign}"


def _tab_until_focus_ring(page: Page) -> dict[str, Any] | None:
    """Tabbt durch die Seite bis zum ersten Element mit sichtbarem Fokusrahmen."""

    for _ in range(_MAX_TABS):
        page.keyboard.press("Tab")
        state = page.evaluate(_FOCUS_STATE)
        if state is not None and state["focusVisible"] and state["boxShadow"] not in ("none", ""):
            return state
    return None


def _design_url(base_url: str) -> str:
    """Adresse der Designseite (D6, SPA-Fallback)."""

    return f"{base_url}/design"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_design_seite_designpruefungen(e2e_server, desktop_page: Page, scheme: str) -> None:
    """``/design`` erfuellt F-DES-11 in Hell und Dunkel (F-DES-01/03/06, N-SEC-05)."""

    base_url = e2e_server.base_url
    desktop_page.emulate_media(color_scheme=scheme)

    requests: list[str] = []
    font_urls: list[str] = []
    _record_requests(desktop_page, requests)
    _record_font_urls(desktop_page, font_urls)

    desktop_page.goto(_design_url(base_url), wait_until="load")
    catalog = desktop_page.get_by_test_id("design-catalog")
    catalog.wait_for()

    # axe-core AA: 0 Verstoesse (F-DES-11).
    violations = _run_axe(desktop_page)
    assert violations == [], f"axe-core-Verstoesse auf /design ({scheme}): {violations}"

    # Schrift Inter lokal (F-DES-01).
    _assert_inter_local(desktop_page, font_urls, base_url)

    # Keine fremden Anfragen (N-SEC-05).
    _assert_only_same_origin(requests, base_url)

    # Radien der Tokens ueber data-testid (F-DES-03).
    column = desktop_page.get_by_test_id("design-light" if scheme == "light" else "design-dark")
    card_radius = column.get_by_test_id("design-card").first.evaluate(
        "element => getComputedStyle(element).borderRadius"
    )
    button_radius = column.get_by_test_id("design-button").first.evaluate(
        "element => getComputedStyle(element).borderRadius"
    )
    assert card_radius == CARD_RADIUS, f"Kartenradius {card_radius!r} statt {CARD_RADIUS!r}"
    assert button_radius == CONTROL_RADIUS, f"Schaltflaechenradius {button_radius!r} statt {CONTROL_RADIUS!r}"

    # Bildschirmfoto fuer die Evidenz (F-DES-11).
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    desktop_page.screenshot(path=str(ARTIFACTS_DIR / f"M5-design-{scheme}.png"), full_page=True)

    # Fokusrahmen sichtbar nach Tab (F-DES-06).
    focused = _tab_until_focus_ring(desktop_page)
    assert focused is not None, "Kein sichtbarer Fokusrahmen nach Tab (F-DES-06)."
    assert focused["boxShadow"] not in ("none", "")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_startseite_mit_demodaten_designpruefungen(
    e2e_server, desktop_page: Page, demo_data: list[int], scheme: str
) -> None:
    """``/`` mit Demo-Daten erfuellt F-DES-11 in Hell und Dunkel (F-DES-11, N-SEC-05)."""

    assert demo_data, "Demo-Daten fehlen (F-UI-05)."
    base_url = e2e_server.base_url
    desktop_page.emulate_media(color_scheme=scheme)

    requests: list[str] = []
    font_urls: list[str] = []
    _record_requests(desktop_page, requests)
    _record_font_urls(desktop_page, font_urls)

    desktop_page.goto(f"{base_url}/", wait_until="load")
    desktop_page.get_by_role("region", name="Konten").wait_for()

    # axe-core AA: 0 Verstoesse (F-DES-11).
    violations = _run_axe(desktop_page)
    assert violations == [], f"axe-core-Verstoesse auf / ({scheme}): {violations}"

    # Schrift Inter lokal und keine fremden Anfragen (F-DES-01, N-SEC-05).
    _assert_inter_local(desktop_page, font_urls, base_url)
    _assert_only_same_origin(requests, base_url)
