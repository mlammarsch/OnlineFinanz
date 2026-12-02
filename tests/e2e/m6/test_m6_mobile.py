"""M6-E2E der neuen Mobil-Bedienelemente im Touch-Viewport (T-160).

Fuehrt das gebaute Frontend gegen einen echten Uvicorn-Prozess mit genau einem
Worker (D3, ``e2e_server``, ``FINUE_DEV_MODE=1``, D6) im Mobil-Viewport
(390 x 844, ``has_touch``, ``is_mobile``; D7/F-MOB-15) und prueft die **neuen**
M6-Oberflaechen gegen die Touch-Vorgaben:

- **F-MOB-02** Trefferflaechen mindestens 48 x 48 px je bedienbarem Element und
  mindestens 8 px Abstand zwischen benachbarten Zielen. Die Messung ist die
  Hilfsfunktion aus ``tests/e2e/test_m5_mobile_targets.py`` (eingelesen, nicht
  kopiert) und laeuft auf Toolbar, Filter-, Zeitraum-, Sortier- und
  "Weitere Aktionen"-Sheet, Auswahlleiste, Batch-Aktionen-Sheet sowie den
  Export-, Import-, PIN- und TAN-Dialog.
- **F-MOB-04** Eingabefelder haben mindestens 16 px Schrift (Toolbar-Suche und
  alle Dialogfelder).
- **F-MOB-06** Zeitraum-, Filter-, Sortier-, Export- ("Weitere Aktionen") und
  Batch-Menue sind Bottom-Sheets und schliessen per Wischen nach unten.
- **F-MOB-12** Die Auswahlleiste ist unten fixiert, traegt die sicheren Bereiche
  und verdeckt keinen Listeneintrag.
- **F-MOB-13** Dialoge (Export, Import, PIN, TAN) sind im Touch-Modus
  bildschirmfuellend mit fester Aktionsleiste unten.
- **F-MOB-11** Das TAN-Feld traegt ``inputmode=numeric`` und
  ``autocomplete=one-time-code``; die Toolbar-Suche ``enterkeyhint=search``.

Bildschirmfotos der Mobilansicht in Hell und Dunkel liegen nach dem Lauf unter
``projects/finanzuebersicht/artifacts/M6-mobile-{light,dark}.png``.

Nur Testcode; es wird keine Produktionsdatei geaendert. Verstoesse werden als
Befund gemeldet, nicht behoben. Alle Daten sind erfunden; es gibt keinen
Netzwerkzugriff auf Banken und keine echten Zugangsdaten (N-SEC-01/02, D8). Der
Netzwerk-/Konsolenwaechter der ``mobile_page``-Fixture meldet fremde Anfragen und
Fehler als Testfehler.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path
from types import ModuleType

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

# ------------------------------------------------------------------ Hilfen laden

#: Verzeichnis der gemeinsamen E2E-Module (``tests/e2e``).
_E2E_DIR = Path(__file__).resolve().parents[1]

#: Zielverzeichnis der Bildschirmfotos (F-MOB-13).
ARTIFACTS_DIR = Path(__file__).resolve().parents[3] / "projects" / "finanzuebersicht" / "artifacts"

#: Mobil-Viewport nach D7/F-MOB-15.
VIEWPORT_WIDTH = 390
VIEWPORT_HEIGHT = 844


def _load_sibling(name: str, filename: str) -> ModuleType:
    """Laedt ein Nachbarmodul ueber seinen Pfad (robust gegenueber der Importart).

    Die Trefferflaechen-Messung aus ``test_m5_mobile_targets.py`` und der
    Wisch-Helfer aus ``test_m5_mobile_navigation.py`` werden so wiederverwendet,
    ohne sie zu kopieren (DoD T-160). Der vergebene Modulname beginnt bewusst
    nicht mit ``test_``, damit pytest die geladene Kopie nicht erneut sammelt.
    """

    spec = importlib.util.spec_from_file_location(name, _E2E_DIR / filename)
    assert spec is not None and spec.loader is not None, f"Modul nicht ladbar: {filename}"
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_m5_targets = _load_sibling("_t160_m5_mobile_targets", "test_m5_mobile_targets.py")
_m5_navigation = _load_sibling("_t160_m5_mobile_navigation", "test_m5_mobile_navigation.py")

#: Hilfsfunktion der Trefferflaechen-Messung (eingelesen, nicht kopiert).
_measure = _m5_targets._measure
_assert_clean = _m5_targets._assert_clean
#: Wisch-Geste zum Schliessen eines Bottom-Sheets (F-MOB-06).
_swipe_sheet_down = _m5_navigation._swipe_sheet_down

#: Mindestmasse aus F-MOB-02/F-MOB-04 (aus dem M5-Modul uebernommen).
TAP_TARGET_MIN = _m5_targets.TAP_TARGET_MIN
SIDE_GAP_MIN = _m5_targets.SIDE_GAP_MIN
INPUT_FONT_MIN = _m5_targets.INPUT_FONT_MIN

# ------------------------------------------------------------------ Fachhilfen

#: Wartebedingung: die Tagesliste ist gerendert und traegt geladene Zeilen.
_DAY_LIST_LOADED = (
    "() => {"
    " const el = document.querySelector('[data-testid=\"transaction-scroll\"]');"
    " return el !== null && Number(el.dataset.loadedRows) > 0;"
    "}"
)

#: Formell gueltige, frei erfundene IBAN des Fake-FinTS (der Anlage-Assistent
#: prueft die IBAN, F-KTO-04); identisch mit ``SYNC_TAN_IBAN`` im Fake (D8).
_SYNC_IBAN = "DE41500105170123456789"
_ACCOUNT_NAME = "Erfundenes Girokonto"
#: Erfundene PIN des Fake-FinTS; nur im Anstoss, nie in URL/Speicher (N-SEC-02).
_FAKE_PIN = "00000"


def _open_pane(page: Page, base_url: str, path: str) -> None:
    """Oeffnet eine Listenansicht und wartet auf die Toolbar (F-MOB-02)."""

    page.goto(f"{base_url}{path}", wait_until="load")
    expect(page.get_by_test_id("list-toolbar")).to_be_visible()


def _open_account(page: Page, base_url: str, account_id: int, query: str = "period=all") -> None:
    """Oeffnet die Tagesliste eines Kontos (Demo-Bestand sichtbar, F-SUC-04)."""

    _open_pane(page, base_url, f"/konten/{account_id}?{query}")


def _measure_surface(page: Page, selector: str, surface: str) -> dict:
    """Misst eine Flaeche gegen F-MOB-02/04 und laesst den Test sauber fehlschlagen."""

    result = _measure(page, selector)
    _assert_clean(result, surface)
    fonts = result["fonts"]
    assert all(size >= INPUT_FONT_MIN for size in fonts), (
        f"{surface}: Eingabefeld-Schrift < {INPUT_FONT_MIN}px (F-MOB-04): {fonts}"
    )
    return result


def _open_sheet(page: Page, trigger_testid: str) -> None:
    """Oeffnet ein Bottom-Sheet ueber seinen Ausloeser und wartet die Animation ab."""

    page.get_by_test_id(trigger_testid).click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.wait_for_timeout(400)


def _swipe_close_sheet(page: Page) -> None:
    """Schliesst das offene Bottom-Sheet per Wischen nach unten (F-MOB-06)."""

    _swipe_sheet_down(page)
    expect(page.get_by_role("dialog")).to_have_count(0)


def _assert_fullscreen_dialog(page: Page, label: str) -> None:
    """Prueft einen Touch-Dialog auf Vollbild mit fester Aktionsleiste (F-MOB-13)."""

    dialog = page.get_by_role("dialog").first
    box = dialog.bounding_box()
    assert box is not None, f"{label}: Dialog nicht sichtbar (F-MOB-13)."
    assert box["x"] <= 1 and box["width"] >= VIEWPORT_WIDTH - 1, (label, box)
    assert box["y"] <= 1 and box["height"] >= VIEWPORT_HEIGHT - 1, (label, box)

    footer = dialog.locator("footer")
    assert footer.count() >= 1, f"{label}: keine feste Aktionsleiste unten (F-MOB-13)."
    footer_box = footer.first.bounding_box()
    assert footer_box is not None, f"{label}: Aktionsleiste nicht messbar (F-MOB-13)."
    assert footer_box["y"] + footer_box["height"] >= VIEWPORT_HEIGHT - 2, (label, footer_box)
    assert footer_box["y"] > box["y"] + box["height"] / 2, (label, footer_box)


def _select_first_transaction(page: Page) -> None:
    """Waehlt die erste Buchungszeile ueber ihr Kontrollkaestchen (F-SEL-01)."""

    row = page.get_by_test_id("transaction-row").first
    expect(row).to_be_visible()
    row.locator("label").click()
    expect(page.get_by_test_id("selection-count")).to_have_text("Auswahl (1)")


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


def _wait_status(e2e_server, job_id: str, statuses: set[str], *, timeout: float = 20.0) -> dict:
    """Wartet (beschraenkt), bis der Sync-Job einen Zielzustand erreicht (F-SYN-07)."""

    deadline = time.monotonic() + timeout
    body: dict = {}
    with httpx.Client(base_url=e2e_server.base_url, timeout=10.0) as client:
        while time.monotonic() < deadline:
            body = client.get(f"/api/sync/jobs/{job_id}").json()
            if body["status"] in statuses:
                return body
            time.sleep(0.05)
    raise AssertionError(f"Status {statuses} nicht erreicht, zuletzt: {body!r}")


def _start_batch_sync(e2e_server, access_id: int, *, wait: set[str]) -> str:
    """Startet den Batch-Sync ueber die API und wartet auf einen Zielzustand (F-SYN-01)."""

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post("/api/sync", json={"bank_access_id": access_id, "pin": _FAKE_PIN})
        assert response.status_code == 202, response.text
        job_id = str(response.json()["jobs"][0]["job_id"])
    _wait_status(e2e_server, job_id, wait)
    return job_id


# ------------------------------------------------------------------ Tests


def test_toolbar_und_suche_trefferflaechen_f_mob_02_f_mob_04(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Toolbar-Ziele/Felder halten F-MOB-02/04; die Suche traegt enterkeyhint (F-SUC-01)."""

    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])

    result = _measure_surface(page, '[data-testid="list-toolbar"]', "Toolbar")
    assert result["count"] >= 4, f"Zu wenige Ziele in der Toolbar: {result['count']}"

    # F-MOB-11/F-SUC-01: passende Bildschirmtastatur fuer die Suche.
    expect(page.get_by_test_id("toolbar-search")).to_have_attribute("enterkeyhint", "search")


def test_bottom_sheets_trefferflaechen_und_wisch_f_mob_02_f_mob_06(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Zeitraum-, Filter- und "Weitere Aktionen"-Sheet halten F-MOB-02 und wischen (F-MOB-06)."""

    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])

    # Zeitraum-Sheet (F-SUC-04): messen und per Wischen schliessen.
    _open_sheet(page, "toolbar-period")
    expect(page.get_by_role("dialog").get_by_text("Zeitraum", exact=True)).to_be_visible()
    result = _measure_surface(page, '[role="dialog"]', "Zeitraum-Sheet")
    assert result["count"] >= 5, f"Zu wenige Ziele im Zeitraum-Sheet: {result['count']}"
    _swipe_close_sheet(page)

    # Filter-Sheet (F-SUC-07): messen und per Wischen schliessen.
    _open_sheet(page, "toolbar-filter")
    expect(page.get_by_role("dialog").get_by_text("Filter", exact=True)).to_be_visible()
    _measure_surface(page, '[role="dialog"]', "Filter-Sheet")
    _swipe_close_sheet(page)

    # "Weitere Aktionen" (Export-Menue, F-EXP-01): messen und per Wischen schliessen.
    _open_sheet(page, "toolbar-menu")
    expect(page.get_by_role("dialog").get_by_text("Weitere Aktionen", exact=True)).to_be_visible()
    _measure_surface(page, '[role="dialog"]', "Weitere-Aktionen-Sheet")
    _swipe_close_sheet(page)


def test_sortier_sheet_trefferflaechen_und_wisch_f_mob_02_f_mob_06(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Das Sortier-Sheet der flachen Trefferliste haelt F-MOB-02 und wischt (F-SUC-05, F-MOB-06)."""

    page = mobile_page
    # Abweichende Sortierung erzwingt die flache Trefferliste mit dem Sortier-Menue (F-SUC-05).
    _open_account(page, e2e_server.base_url, demo_data[0], query="period=all&sort=amount&direction=desc")
    expect(page.get_by_test_id("sort-menu")).to_be_visible()

    _open_sheet(page, "sort-menu")
    expect(page.get_by_role("dialog").get_by_text("Sortierung", exact=True)).to_be_visible()
    result = _measure_surface(page, '[role="dialog"]', "Sortier-Sheet")
    assert result["count"] >= 6, f"Zu wenige Ziele im Sortier-Sheet: {result['count']}"
    _swipe_close_sheet(page)


def test_auswahlleiste_fixiert_ohne_ueberdeckung_f_mob_12(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Die Auswahlleiste ist unten fixiert und verdeckt keinen Eintrag (F-SEL-01, F-MOB-12)."""

    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])
    page.wait_for_function(_DAY_LIST_LOADED)
    _select_first_transaction(page)

    bar = page.get_by_test_id("selection-bar")
    expect(bar).to_be_visible()
    assert "safe-area-inset-bottom" in (bar.get_attribute("class") or ""), (
        "Die Auswahlleiste beachtet den sicheren Bereich nicht (F-MOB-12)."
    )

    _measure_surface(page, '[data-testid="selection-bar"]', "Auswahlleiste")

    bar_box = bar.bounding_box()
    scroll_box = page.get_by_test_id("transaction-scroll").bounding_box()
    assert bar_box is not None and scroll_box is not None
    # Leiste am unteren Rand des Viewports (390x844, D7/F-MOB-15).
    assert bar_box["y"] + bar_box["height"] <= VIEWPORT_HEIGHT + 1
    assert bar_box["y"] + bar_box["height"] >= VIEWPORT_HEIGHT - 2
    # Die Liste endet genau ueber der Leiste: kein Eintrag wird verdeckt (F-MOB-12).
    assert abs((scroll_box["y"] + scroll_box["height"]) - bar_box["y"]) <= 2, (
        f"Die Auswahlleiste verdeckt die Liste: Liste bis {scroll_box['y'] + scroll_box['height']}, "
        f"Leiste ab {bar_box['y']} (F-MOB-12)."
    )


def test_batch_aktions_sheet_trefferflaechen_und_wisch_f_mob_02_f_mob_06(
    e2e_server, mobile_page: Page, demo_data: list[int]
) -> None:
    """Das Batch-Aktionen-Sheet aus der Auswahlleiste haelt F-MOB-02 und wischt (F-SEL-03, F-MOB-06)."""

    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])
    page.wait_for_function(_DAY_LIST_LOADED)
    _select_first_transaction(page)

    _open_sheet(page, "selection-actions")
    expect(page.get_by_test_id("batch-actions")).to_be_visible()
    result = _measure_surface(page, '[role="dialog"]', "Batch-Aktionen-Sheet")
    assert result["count"] >= 6, f"Zu wenige Ziele im Batch-Sheet: {result['count']}"
    _swipe_close_sheet(page)


def test_export_dialog_bildschirmfuellend_f_mob_13(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Der Export-Dialog ist bildschirmfuellend mit Aktionsleiste unten (F-EXP-01, F-MOB-13)."""

    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])

    page.get_by_test_id("toolbar-menu").click()
    page.get_by_role("button", name="Exportieren", exact=True).click()
    expect(page.get_by_test_id("export-download")).to_be_visible()
    page.wait_for_timeout(400)

    # CSV-Spaltenliste (F-MOB-02): die Zeilen-Massnahme je Spalte am Beispiel der
    # ersten Zeile; die ganze Liste ist hoeher als der Bildschirm und wird vom
    # festen Aktionsbereich beschnitten, sodass die seitenorientierte Messhilfe
    # die beschnittenen Zeilen als Ueberlappung melden wuerde (kein Produktfehler,
    # sondern die Semantik von getBoundingClientRect unter overflow-y-auto).
    _measure_surface(page, '[data-testid="csv-column-booking_date"]', "Export-Dialog (CSV-Spalte)")

    # Schlanke Form (JSON): der Dialog liegt ohne die hohe CSV-Liste vollstaendig
    # im Bild, sodass die Messhilfe Dialogkopf, Formatschalter und Aktionsleiste
    # gegen F-MOB-02/13 pruefen kann.
    page.get_by_test_id("export-format-json").click()
    page.wait_for_timeout(400)
    _assert_fullscreen_dialog(page, "Export-Dialog")
    _measure_surface(page, '[role="dialog"]', "Export-Dialog")


def test_import_dialog_bildschirmfuellend_f_mob_13(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Der Import-Dialog ist bildschirmfuellend mit Aktionsleiste unten (F-IMP-01, F-MOB-13)."""

    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])

    page.get_by_test_id("toolbar-menu").click()
    page.get_by_role("button", name="Datei importieren", exact=True).click()
    expect(page.get_by_test_id("import-wizard")).to_be_visible()
    page.wait_for_timeout(400)

    _assert_fullscreen_dialog(page, "Import-Dialog")
    _measure_surface(page, '[role="dialog"]', "Import-Dialog")


@pytest.mark.parametrize("e2e_server", [{"script": "sync_happy"}], indirect=True)
def test_pin_dialog_bildschirmfuellend_f_mob_13(e2e_server, demo_bank_access, mobile_page: Page) -> None:
    """Der PIN-Dialog ist bildschirmfuellend mit Aktionsleiste unten (F-SYN-08, F-MOB-13)."""

    _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = mobile_page
    page.goto(e2e_server.base_url, wait_until="load")

    sync_button = page.get_by_test_id("sync-button")
    expect(sync_button).to_be_enabled()
    sync_button.click()
    expect(page.get_by_test_id("pin-dialog")).to_be_visible()
    page.wait_for_timeout(400)

    _assert_fullscreen_dialog(page, "PIN-Dialog")
    _measure_surface(page, '[role="dialog"]', "PIN-Dialog")
    expect(page.get_by_test_id("pin-input")).to_have_attribute("type", "password")


@pytest.mark.parametrize("e2e_server", [{"script": "sync_tan"}], indirect=True)
def test_tan_dialog_bildschirmfuellend_und_feldattribute_f_mob_13(
    e2e_server, demo_bank_access, mobile_page: Page
) -> None:
    """Der TAN-Dialog ist bildschirmfuellend und traegt die Feldattribute (F-SYN-04, F-MOB-13)."""

    _create_fints_account(e2e_server, demo_bank_access.access_id)
    page = mobile_page
    page.goto(e2e_server.base_url, wait_until="load")
    expect(page.get_by_test_id("sync-button")).to_be_enabled()
    # Kurze Beruhigung: die Ereignisverbindung serverseitig registrieren (F-UI-07).
    page.wait_for_timeout(400)

    _start_batch_sync(e2e_server, demo_bank_access.access_id, wait={"wartet_auf_tan"})
    expect(page.get_by_test_id("tan-dialog")).to_be_visible(timeout=15000)
    page.wait_for_timeout(400)

    # F-MOB-11: numeric-Tastatur und Einmalcode-Autovervollstaendigung.
    tan_input = page.get_by_test_id("tan-input")
    expect(tan_input).to_have_attribute("inputmode", "numeric")
    expect(tan_input).to_have_attribute("autocomplete", "one-time-code")

    _assert_fullscreen_dialog(page, "TAN-Dialog")
    _measure_surface(page, '[role="dialog"]', "TAN-Dialog")


def test_bildschirmfotos_mobile_light_dark_f_mob_13(e2e_server, mobile_page: Page, demo_data: list[int]) -> None:
    """Bildschirmfotos der neuen Mobilansicht in Hell und Dunkel (F-MOB-13)."""

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    page = mobile_page
    _open_account(page, e2e_server.base_url, demo_data[0])
    page.wait_for_timeout(300)

    for scheme in ("light", "dark"):
        page.emulate_media(color_scheme=scheme)
        page.screenshot(path=str(ARTIFACTS_DIR / f"M6-mobile-{scheme}.png"), full_page=False)

    for scheme in ("light", "dark"):
        assert (ARTIFACTS_DIR / f"M6-mobile-{scheme}.png").is_file()
