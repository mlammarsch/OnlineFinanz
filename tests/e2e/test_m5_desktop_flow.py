"""Browser-E2E des Desktop-Fachablaufs und der Spaltenhuelle (T-138, M5, D7).

Der Test faehrt das gebaute Frontend gegen einen echten Uvicorn-Prozess mit genau
einem Worker (D3, ``e2e_server``, ``FINUE_DEV_MODE=1``, D6) und belegt den
kompletten Desktop-Ablauf aus der Definition of Done:

- **vollstaendiger Fachablauf** (``test_fachablauf_desktop_vom_leeren_bestand``):
  leere Datenbank -> Startseite (F-UI-05) -> Demo-Daten laden (F-UI-05) ->
  Konto waehlen -> Kopf/Vormerkungen/Tagesgruppen (F-BUC-01..03) ->
  Auftragsbereich aufklappen (F-AUF-01/02) -> Buchung oeffnen und Notiz
  speichern (F-DET-01) -> "geprueft" in der Zeile setzen (F-BUC-04, F-ABS-01) ->
  ein zweiter Browserkontext sieht die Aenderung ueber den Ereignisstrom ohne
  Neuladen und ohne zweite Verbindung (F-UI-07) -> Gruppenansicht (F-BUC-05).
- **Layout 3/2/1 Spalten** (``test_layout_drei_zwei_eine_spalte_f_ui_03``) bei
  1440, 1024 und 700 px Breite (F-UI-01, F-UI-03).
- **Hell/Dunkel** (``test_theme_wahl_bleibt_nach_neuladen_f_ui_02``): umschalten,
  die Wahl ueberlebt das Neuladen (F-UI-02); Bildschirmfotos nach
  ``projects/finanzuebersicht/artifacts/M5-desktop-{light,dark}.png``.
- **Deutsche Formate** (``test_deutsche_formate_f_ui_04``): Datum TT.MM.JJJJ,
  Betrag mit Vorzeichen und deutschen Trennzeichen (F-UI-04).

Der Netzwerk- und Fehlerwaechter der Page-Fixtures meldet fremde Anfragen und
Konsolen-/Seitenfehler als Testfehler (Review-Checkliste AGENTS.md: keine
Anfragen an fremde Server aus dem Frontend). Es gibt keinen Bankzugriff und keine
echten Zugangsdaten (D8, N-SEC-01/02). Der Ablauf enthaelt **keine** Funktionen
aus M6/M7 (kein Suchfeld, keine Auswahlleiste, keine Dialoge, kein
Auswahlmodus); die Wisch-Gesten des Touch-Modus liegen in T-139.

Befund (nicht durch diesen Task behoben, siehe Task-Log): Die anklickbare
Kontenliste (T-127) liegt zum Zeitpunkt dieses Tasks nicht in ``m5/develop``;
der Kontenbereich zeigt fuer einen gefuellten Bestand weiter den Platzhalter.
Der Schritt "Konto waehlen" wird deshalb ueber die Kontoroute
(``/konten/{id}``) ausgefuehrt; sobald T-127 gemergt ist, kann der Schritt durch
einen Klick auf die Kontokarte ersetzt werden.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Browser, BrowserContext, Locator, Page, expect

pytestmark = pytest.mark.e2e

_REPO_ROOT = Path(__file__).resolve().parents[2]

#: Zielverzeichnis der Bildschirmfotos (T-138, F-UI-02).
ARTIFACTS_DIR = _REPO_ROOT / "projects" / "finanzuebersicht" / "artifacts"

#: Demo-Stammdaten aus ``backend/finue/demo.py`` (rein erfunden).
GIROKONTO = "Demo Girokonto"
GRUPPE = "Demo-Gruppe"

#: Viewports der Layout-Pruefung (F-UI-03): drei, zwei und eine Spalte.
THREE_COLUMN_VIEWPORT = {"width": 1440, "height": 900}
TWO_COLUMN_VIEWPORT = {"width": 1024, "height": 900}
ONE_COLUMN_VIEWPORT = {"width": 700, "height": 900}

#: Die drei Bereiche der Huelle in Anzeige-Reihenfolge (F-UI-01).
PANE_LABELS: tuple[str, ...] = ("Konten", "Buchungen", "Details")

#: Statusmarke einer vorgemerkten Buchung (F-BUC-02).
_PENDING_BADGE = "Vorgemerkt"

#: NNBSP zwischen Betrag und Waehrungszeichen (``lib/format.ts``).
_NBSP = "\u00a0"


# ------------------------------------------------------------------ Hilfsmittel


def _account_id_by_name(client: httpx.Client, name: str) -> int:
    """Konto-ID eines Demo-Kontos ueber die API (F-KTO-01)."""

    response = client.get("/api/accounts")
    response.raise_for_status()
    for account in response.json()["items"]:
        if account["name"] == name:
            return int(account["id"])
    raise AssertionError(f"Konto {name!r} fehlt im Demo-Bestand.")


def _group_id(client: httpx.Client) -> int:
    """ID der Demo-Gruppe ueber die API (F-KTO-03, F-BUC-05)."""

    response = client.get("/api/groups")
    response.raise_for_status()
    items = response.json()["items"]
    assert items, "Der Demo-Bestand enthaelt mindestens eine Gruppe."
    for group in items:
        if group["name"] == GRUPPE:
            return int(group["id"])
    return int(items[0]["id"])


def _visible_panes(page: Page) -> list[str]:
    """Die sichtbaren Bereiche der Huelle in Anzeige-Reihenfolge (F-UI-03)."""

    visible: list[str] = []
    for label in PANE_LABELS:
        section = page.locator(f"section[aria-label='{label}']").first
        if section.count() == 0:
            continue
        box = section.bounding_box()
        if box is not None and box["width"] > 0 and box["height"] > 0:
            visible.append(label)
    return visible


def _wait_for_panes(page: Page, expected: list[str], *, timeout: float = 8.0) -> list[str]:
    """Wartet, bis die sichtbaren Bereiche der Erwartung entsprechen (F-UI-03)."""

    deadline = time.monotonic() + timeout
    labels = _visible_panes(page)
    while time.monotonic() < deadline and labels != expected:
        page.wait_for_timeout(100)
        labels = _visible_panes(page)
    return labels


def _rows(page: Page) -> Locator:
    """Alle gerenderten Zeilen der Buchungsliste (F-BUC-04)."""

    return page.locator('li[data-testid="transaction-row"]')


def _open_account(page: Page, base_url: str, account_id: int) -> None:
    """Oeffnet die Buchungsliste eines Kontos und wartet auf den Kopf (F-BUC-01)."""

    page.goto(f"{base_url}/konten/{account_id}?period=all", wait_until="load")
    expect(page.get_by_test_id("transactions-head")).to_be_visible()


def _first_pending_row(page: Page) -> Locator | None:
    """Erste gerenderte vorgemerkte Zeile, sonst ``None`` (F-BUC-02).

    Vorgemerkte Zeilen stehen ausserhalb des virtuellen Bereichs (T-131) und sind
    damit stabil adressierbar.
    """

    rows = _rows(page)
    expect(rows.first).to_be_visible()
    for index in range(rows.count()):
        row = rows.nth(index)
        if _PENDING_BADGE in row.inner_text():
            return row
    return None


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


# ------------------------------------------------------------------ Fachablauf


def test_fachablauf_desktop_vom_leeren_bestand(e2e_server, desktop_page: Page, browser: Browser) -> None:
    """Der komplette Desktop-Ablauf von der leeren Datenbank (DoD T-138, M5).

    F-UI-05, F-BUC-01..05, F-AUF-01/02, F-DET-01, F-ABS-01, F-UI-07.
    """

    base_url = e2e_server.base_url

    # 1) Leere Datenbank zeigt die Startseite (F-UI-05).
    desktop_page.goto(f"{base_url}/", wait_until="load")
    expect(desktop_page.get_by_test_id("start-page")).to_be_visible()

    # 2) Demo-Daten laden (F-UI-05): die Startseite weicht dem gefuellten Bestand.
    desktop_page.get_by_test_id("demo-load").click()
    expect(desktop_page.get_by_test_id("start-page")).to_have_count(0)

    with httpx.Client(base_url=base_url, timeout=30.0) as client:
        giro = _account_id_by_name(client, GIROKONTO)
        group_id = _group_id(client)

    # Der eigene Kontext haelt genau eine Ereignisverbindung (F-UI-07); der
    # Zaehler laeuft vor dem ersten Laden der Kontoroute mit.
    events_here: list[str] = []
    desktop_page.on(
        "request",
        lambda request: (
            events_here.append(request.url) if "/api/events" in request.url and request.method == "GET" else None
        ),
    )

    # 3) Konto waehlen. Die anklickbare Kontenliste (T-127) liegt noch nicht in
    #    m5/develop; der Schritt laeuft deshalb ueber die Kontoroute (Befund im
    #    Modul-Docstring und Task-Log).
    _open_account(desktop_page, base_url, giro)

    # Kopf der Buchungsliste (F-BUC-01): Name gross, Tab "Buchungen", Saldo.
    head = desktop_page.get_by_test_id("transactions-head")
    expect(head).to_contain_text(GIROKONTO)
    expect(head).to_contain_text("Buchungen")
    balance = desktop_page.get_by_test_id("head-balance")
    expect(balance).to_be_visible()
    assert re.match(r"^[+-]\d", balance.inner_text().strip()), balance.inner_text()

    # Vorgemerkte Buchungen mit Summe und Saldo (F-BUC-02).
    pending = desktop_page.get_by_test_id("pending-section")
    expect(pending).to_be_visible()
    expect(pending).to_contain_text("Vorgemerkte Buchungen")
    expect(desktop_page.get_by_test_id("pending-sum")).to_be_visible()
    expect(desktop_page.get_by_test_id("pending-balance")).to_be_visible()

    # Tagesgruppen mit Datum, Tagessumme in Klammern und Saldo (F-BUC-03).
    first_day = desktop_page.get_by_test_id("day-group").first
    expect(first_day).to_be_visible()
    assert re.match(r"^\d{2}\.\d{2}\.\d{4}$", first_day.get_by_test_id("day-date").inner_text().strip())
    assert re.match(r"^\(.*\)$", first_day.get_by_test_id("day-sum").inner_text().strip())

    # 4) Auftragsbereich aufklappen (F-AUF-01/02).
    expect(desktop_page.get_by_test_id("orders-section")).to_be_visible()
    expect(desktop_page.get_by_test_id("orders-horizon")).to_contain_text("naechste 30 Tage")
    expect(desktop_page.get_by_test_id("orders-toggle")).to_have_attribute("aria-expanded", "false")
    desktop_page.get_by_test_id("orders-toggle").click()
    expect(desktop_page.get_by_test_id("orders-toggle")).to_have_attribute("aria-expanded", "true")
    expect(desktop_page.get_by_test_id("orders-list")).to_be_visible()
    expect(desktop_page.get_by_test_id("order-row").first).to_be_visible()

    # 5) Buchung oeffnen (F-DET-01): eine stabile vorgemerkte Zeile.
    row = _first_pending_row(desktop_page)
    assert row is not None, "Der Demo-Bestand enthaelt eine vorgemerkte Buchung (F-BUC-02)."
    transaction_id = int(row.get_attribute("data-transaction-id") or "0")
    assert transaction_id > 0, "Die Zeile traegt die Buchungs-ID (F-BUC-04)."
    row.locator("button").first.click()
    expect(desktop_page).to_have_url(re.compile(rf"/konten/{giro}/buchung/{transaction_id}$"))

    detail_region = desktop_page.get_by_role("region", name="Details")
    expect(detail_region.get_by_label("Notiz", exact=True)).to_be_visible()

    # 6) Notiz speichern (F-DET-01).
    draft = f"E2E-M5-Notiz-{transaction_id}"
    detail_region.get_by_label("Notiz", exact=True).fill(draft)
    detail_region.get_by_role("button", name="Notiz speichern").click()
    expect(detail_region.get_by_text("ungespeichert")).to_have_count(0)
    with httpx.Client(base_url=base_url, timeout=30.0) as client:
        assert client.get(f"/api/transactions/{transaction_id}").json()["note"] == draft

    # Zurueck zur Buchungsliste ueber den Verlauf (SPA, kein Neuladen). Die
    # Detailroute uebernimmt den Zeitraum der Liste nicht; der 2024er
    # Demo-Bestand waere im Standardzeitraum unsichtbar (F-SUC-04), der
    # Verlaufseintrag traegt aber sein `?period=all`.
    desktop_page.go_back()
    expect(desktop_page.get_by_test_id("pending-section")).to_be_visible()

    # 7) Ein zweiter Browserkontext oeffnet dieselbe Liste; die Aenderung aus
    #    diesem Kontext muss ihn ueber den Ereignisstrom erreichen (F-UI-07).
    context_b: BrowserContext = browser.new_context(viewport=THREE_COLUMN_VIEWPORT)
    try:
        page_b = context_b.new_page()
        events_b: list[str] = []
        page_b.on(
            "request",
            lambda request: (
                events_b.append(request.url) if "/api/events" in request.url and request.method == "GET" else None
            ),
        )
        _open_account(page_b, base_url, giro)

        marker_a = desktop_page.locator(f'li[data-transaction-id="{transaction_id}"]').get_by_role(
            "button", name="Geprueft", exact=True
        )
        marker_b = page_b.locator(f'li[data-transaction-id="{transaction_id}"]').get_by_role(
            "button", name="Geprueft", exact=True
        )
        expect(marker_a).to_have_attribute("aria-pressed", "false")
        expect(marker_b).to_have_attribute("aria-pressed", "false")

        # "geprueft" in der Zeile setzen (F-BUC-04, F-ABS-01): der Klick
        # navigiert nicht und laedt die Liste neu (F-CON-01).
        url_before = desktop_page.url
        with desktop_page.expect_response(
            lambda r: f"/api/accounts/{giro}/transactions" in r.url and r.request.method == "GET"
        ):
            marker_a.click()
        expect(marker_a).to_have_attribute("aria-pressed", "true")
        assert desktop_page.url == url_before, "Der Marker-Klick darf nicht navigieren."
        with httpx.Client(base_url=base_url, timeout=30.0) as client:
            _wait_flag(client, transaction_id, "checked", True)

        # Kontext B sieht die Aenderung ohne Neuladen (F-UI-07) und ohne zweite
        # Ereignisverbindung.
        expect(marker_b).to_have_attribute("aria-pressed", "true", timeout=15000)
        assert page_b.evaluate("performance.getEntriesByType('navigation').length") == 1
        assert len(events_b) == 1, f"Genau eine Ereignisverbindung im zweiten Kontext: {events_b}"
    finally:
        context_b.close()

    # Auch der eigene Kontext haelt genau eine Ereignisverbindung (F-UI-07).
    assert len(events_here) == 1, f"Genau eine Ereignisverbindung erwartet: {events_here}"

    # 8) Gruppenansicht mit Kontokennzeichnung je Zeile (F-BUC-05).
    desktop_page.goto(f"{base_url}/gruppen/{group_id}?period=all", wait_until="load")
    group_head = desktop_page.get_by_test_id("transactions-head")
    expect(group_head).to_contain_text(GRUPPE)
    account_tag = desktop_page.get_by_test_id("transaction-row").first.get_by_test_id("row-account")
    expect(account_tag).to_be_visible()
    assert account_tag.inner_text().strip().startswith("Demo ")


# ------------------------------------------------------------------ Layout


def test_layout_drei_zwei_eine_spalte_f_ui_03(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Die Huelle zeigt je Breite drei, zwei oder eine Spalte (F-UI-01, F-UI-03)."""

    _open_account(desktop_page, e2e_server.base_url, demo_data[0])

    # 1440 px: Konten | Buchungen | Details (drei Spalten).
    desktop_page.set_viewport_size(THREE_COLUMN_VIEWPORT)
    assert _wait_for_panes(desktop_page, ["Konten", "Buchungen", "Details"]) == [
        "Konten",
        "Buchungen",
        "Details",
    ]

    # 1024 px: Konten | Buchungen, Details als einblendbare Seitenleiste (zwei Spalten).
    desktop_page.set_viewport_size(TWO_COLUMN_VIEWPORT)
    assert _wait_for_panes(desktop_page, ["Konten", "Buchungen"]) == ["Konten", "Buchungen"]

    # 700 px: genau ein Bereich - hier die Buchungsliste der Kontoroute (eine Spalte).
    desktop_page.set_viewport_size(ONE_COLUMN_VIEWPORT)
    assert _wait_for_panes(desktop_page, ["Buchungen"]) == ["Buchungen"]


# ------------------------------------------------------------------ Hell/Dunkel


def test_theme_wahl_bleibt_nach_neuladen_f_ui_02(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Hell/Dunkel umschalten; die Wahl ueberlebt das Neuladen (F-UI-02)."""

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    desktop_page.emulate_media(color_scheme="light")
    _open_account(desktop_page, e2e_server.base_url, demo_data[0])

    switcher = desktop_page.get_by_role("group", name="Farbschema")
    html = desktop_page.locator("html")

    # Start: hell (Systemeinstellung hell).
    expect(html).not_to_have_class(re.compile(r"\bdark\b"))
    desktop_page.screenshot(path=str(ARTIFACTS_DIR / "M5-desktop-light.png"))

    # Auf Dunkel umschalten.
    switcher.get_by_role("button", name="Dunkel").click()
    expect(html).to_have_class(re.compile(r"\bdark\b"))
    expect(switcher.get_by_role("button", name="Dunkel")).to_have_attribute("aria-pressed", "true")
    desktop_page.screenshot(path=str(ARTIFACTS_DIR / "M5-desktop-dark.png"))

    # Die Wahl liegt in localStorage und ueberlebt das Neuladen.
    desktop_page.reload(wait_until="load")
    expect(html).to_have_class(re.compile(r"\bdark\b"))
    expect(desktop_page.get_by_role("group", name="Farbschema").get_by_role("button", name="Dunkel")).to_have_attribute(
        "aria-pressed", "true"
    )

    # Zurueck auf Hell.
    desktop_page.get_by_role("group", name="Farbschema").get_by_role("button", name="Hell").click()
    expect(html).not_to_have_class(re.compile(r"\bdark\b"))


# ------------------------------------------------------------------ Formate


def test_deutsche_formate_f_ui_04(e2e_server, desktop_page: Page, demo_data: list[int]) -> None:
    """Datum und Betraege erscheinen deutsch (F-UI-04, F-DES-05)."""

    _open_account(desktop_page, e2e_server.base_url, demo_data[0])

    # Datum als TT.MM.JJJJ (Tageskopf).
    day_date = desktop_page.get_by_test_id("day-date").first.inner_text().strip()
    assert re.match(r"^\d{2}\.\d{2}\.\d{4}$", day_date), day_date

    # Tagessumme in Klammern, deutsch (Komma, Waehrungszeichen).
    day_sum = desktop_page.get_by_test_id("day-sum").first.inner_text().strip()
    assert re.match(r"^\(.*,\d{2}.*\u20ac.*\)$", day_sum), day_sum

    # Betrag: immer gesetztes Vorzeichen, Punkt als Tausendertrenner, Komma als
    # Dezimaltrenner, Waehrungszeichen dahinter.
    amount_text = desktop_page.get_by_test_id("row-amount").first.inner_text().strip()
    assert re.match(rf"^[+-]\d{{1,3}}(\.\d{{3}})*,\d{{2}}{_NBSP}\u20ac$", amount_text), amount_text
