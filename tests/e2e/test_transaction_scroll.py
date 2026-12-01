"""Browser-E2E des Cursor-Nachladens und virtuellen Scrollens der Buchungsliste.

Der Test belegt F-BUC-06 in einem echten Browser gegen einen Uvicorn-Prozess mit
**erzeugtem Bestand** (20.000 synthetische Buchungen ueber ``scripts/perf_data.py``
bzw. dessen Generator, D8: rein erfunden, keine echten Kontodaten):

- Die Liste laedt ueber den Keyset-Cursor seitenweise nach: beim Scrollen nahe
  dem Listenende folgen mindestens die Seiten 2 und 3 (Anfragen mit ``cursor=``).
- Die Zahl der **gerenderten** DOM-Zeilen bleibt trotz mehrerer geladener Seiten
  begrenzt (virtuelles Fenster, ``< 200``); sie ist kleiner als die Zahl der
  geladenen Zeilen.
- Ein Buchungstag ueber eine Seitengrenze erzeugt **keinen Doppelkopf**: die Zahl
  der Tageskoepfe der flachen Liste stimmt mit den ueber die API geladenen,
  verschiedenen Buchungstagen ueberein (und die sichtbaren Tageskoepfe sind
  paarweise verschieden).

Es gibt keinen echten Bankzugriff (N-SEC-02); der Netzwerkwaechter der
Page-Fixtures meldet fremde Anfragen und Konsolen-/Seitenfehler als Testfehler.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from perf_data import generate_perf_database  # noqa: E402  (Import erst nach sys.path-Anpassung)

#: Zahl der erzeugten Buchungen (DoD: "z. B. 20.000 fuer die Laufzeit").
PERF_COUNT = 20_000

#: Seiten der Buchungsliste, bis zu denen gescrollt wird. Seite 1 laedt ohne
#: Cursor; die DoD verlangt "Scrollen bis Seite 3", also mindestens zwei
#: Cursor-Anfragen (Seiten 2 und 3).
_MIN_CURSOR_REQUESTS = 2

#: Geladene Zeilen, die ueber der DOM-Grenze (200) liegen muessen, damit eine
#: nicht-virtuelle Liste die Grenze reissen wuerde. 250 = fuenf Seiten a 50.
_MIN_LOADED_ROWS = 250

#: Obergrenze der gerenderten DOM-Zeilen (DoD: "< 200").
_DOM_ROW_LIMIT = 200

# Die "leere" FinTS-Produkt-ID stoert den Browser-Lauf nicht (kein Sync).
_PRODUCT_ID_PLACEHOLDER = "0" * 27


@dataclass
class _PerfServer:
    """Laufender Uvicorn-Prozess mit erzeugtem Bestand."""

    base_url: str
    account_id: int


def _free_port() -> int:
    """Ermittelt einen freien TCP-Port auf der Loopback-Adresse."""

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_ready(base_url: str, proc: subprocess.Popen[bytes], *, timeout: float = 60.0) -> None:
    """Wartet, bis ``/api/health/ready`` 200 liefert oder der Prozess endet."""

    deadline = time.monotonic() + timeout
    last_error: str | None = None
    with httpx.Client(timeout=5.0) as client:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"Serverprozess endete vorzeitig mit Code {proc.returncode}.")
            try:
                response = client.get(f"{base_url}/api/health/ready")
            except httpx.HTTPError as exc:
                last_error = repr(exc)
            else:
                if response.status_code == 200:
                    return
                last_error = f"Status {response.status_code}: {response.text}"
            time.sleep(0.2)
    raise RuntimeError(f"Server wurde nicht bereit (letzter Fehler: {last_error!r}).")


def _stop_process(proc: subprocess.Popen[bytes]) -> None:
    """Beendet den Serverprozess sicher, auch wenn er nicht mehr antwortet."""

    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


@pytest.fixture
def perf_server(frontend_dist: Path, tmp_path: Path) -> Iterator[_PerfServer]:
    """Server mit erzeugtem Bestand (20.000 Buchungen) und ausgeliefertem Frontend.

    Der Bestand wird ueber ``scripts.perf_data.generate_perf_database`` in die
    temporaere ``DATA_DIR`` geschrieben, bevor der Server startet (das Schema kommt
    aus der echten Alembic-Kette). Der Server laeuft mit einem Worker (D3), im
    Entwicklungsmodus und liefert ``frontend/dist`` (D6).
    """

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    db_url = "sqlite:///" + (data_dir / "finue.db").as_posix()
    info = generate_perf_database(db_url, count=PERF_COUNT)

    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    log_path = tmp_path / "server.log"

    env = dict(os.environ)
    env["DATA_DIR"] = str(data_dir)
    env["FRONTEND_DIST"] = str(frontend_dist)
    env["FINUE_DEV_MODE"] = "1"
    env["FINTS_PRODUCT_ID"] = env.get("FINTS_PRODUCT_ID", _PRODUCT_ID_PLACEHOLDER)
    env["PYTHONPATH"] = os.pathsep.join([str(_REPO_ROOT / "backend"), env.get("PYTHONPATH", "")])
    env.setdefault("PYTHONUTF8", "1")

    with log_path.open("wb") as log_file:
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "finue.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--workers",
                "1",
                "--log-level",
                "warning",
            ],
            cwd=str(_REPO_ROOT),
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
        try:
            _wait_for_ready(base_url, proc)
            yield _PerfServer(base_url=base_url, account_id=info.first_account_id)
        finally:
            _stop_process(proc)


def _is_list_request(url: str, account_id: int) -> bool:
    """True, wenn die Anfrage die Buchungsliste des Kontos trifft."""

    return f"/api/accounts/{account_id}/transactions" in url


def _cursor_of(url: str) -> str | None:
    """Cursor-Parameter einer Listen-URL oder ``None`` (erste Seite)."""

    values = parse_qs(urlparse(url).query).get("cursor")
    return values[0] if values else None


def _collect_days(body: dict, days: set[str]) -> None:
    """Sammelt die Buchungstage einer Listenantwort (F-BUC-03)."""

    for day in body.get("days", []):
        days.add(str(day["day"]))


def _loaded_day_count(base_url: str, account_id: int, list_urls: list[str]) -> int:
    """Zahl der verschiedenen Buchungstage ueber die geladenen Seiten (API-Replay).

    Spiegelt die vom Browser angeforderten Seiten (gleiche Cursor) ueber die API
    und zaehlt die verschiedenen Buchungstage. Weicht das von der Zahl der
    Tageskoepfe der flachen Liste ab, wurde ein Tag ueber die Seitengrenze
    doppelt gezaehlt.
    """

    days: set[str] = set()
    cursors: list[str] = []
    for url in list_urls:
        cursor = _cursor_of(url)
        if cursor is not None and cursor not in cursors:
            cursors.append(cursor)

    path = f"/api/accounts/{account_id}/transactions"
    with httpx.Client(base_url=base_url, timeout=30.0) as client:
        response = client.get(path, params={"period": "all"})
        response.raise_for_status()
        _collect_days(response.json(), days)
        for cursor in cursors:
            page = client.get(path, params={"period": "all", "cursor": cursor})
            page.raise_for_status()
            _collect_days(page.json(), days)
    return len(days)


def test_virtuelles_scrollen_laedt_nach_und_begrenzt_dom(perf_server: _PerfServer, desktop_page: Page) -> None:
    """Cursor-Nachladen und virtuelles Scrollen bei erzeugtem Bestand (F-BUC-06)."""

    account_id = perf_server.account_id
    list_urls: list[str] = []
    desktop_page.on(
        "request",
        lambda request: list_urls.append(request.url) if _is_list_request(request.url, account_id) else None,
    )

    desktop_page.goto(f"{perf_server.base_url}/konten/{account_id}?period=all", wait_until="load")
    scroll = desktop_page.get_by_test_id("transaction-scroll")
    expect(scroll).to_be_visible()

    # Seite 1 (ohne Cursor) ist geladen.
    expect(desktop_page.get_by_test_id("transaction-row").first).to_be_visible()

    # Bis mindestens Seite 3 scrollen (zwei Cursor-Anfragen) und dabei mehr als die
    # DOM-Grenze laden. Jeder Sprung ans Listenende loest das Nachladen aus.
    deadline = time.monotonic() + 60.0
    while time.monotonic() < deadline:
        cursor_requests = [url for url in list_urls if "cursor=" in url]
        loaded = int(scroll.get_attribute("data-loaded-rows") or "0")
        if len(cursor_requests) >= _MIN_CURSOR_REQUESTS and loaded >= _MIN_LOADED_ROWS:
            break
        scroll.evaluate("el => { el.scrollTop = el.scrollHeight }")
        desktop_page.wait_for_timeout(250)

    cursor_requests = [url for url in list_urls if "cursor=" in url]
    assert len(cursor_requests) >= _MIN_CURSOR_REQUESTS, f"Nur {len(cursor_requests)} Cursor-Seiten: {list_urls}"

    loaded_rows = int(scroll.get_attribute("data-loaded-rows") or "0")
    loaded_days = int(scroll.get_attribute("data-loaded-days") or "0")
    assert loaded_rows >= _MIN_LOADED_ROWS, f"Nur {loaded_rows} Zeilen geladen."

    # Gerenderte DOM-Zeilen bleiben begrenzt und kleiner als die geladenen Zeilen.
    rendered = desktop_page.get_by_test_id("transaction-row").count()
    assert 0 < rendered < _DOM_ROW_LIMIT, f"{rendered} gerenderte DOM-Zeilen."
    assert rendered < loaded_rows, f"{rendered} gerendert bei {loaded_rows} geladen."

    # Keine Doppelkoepfe: die Zahl der Tageskoepfe der flachen Liste stimmt mit den
    # ueber die API geladenen, verschiedenen Buchungstagen ueberein; zusaetzlich
    # sind die sichtbaren Tageskoepfe paarweise verschieden.
    expected_days = _loaded_day_count(perf_server.base_url, account_id, list_urls)
    assert loaded_days == expected_days, f"{loaded_days} Tageskoepfe, {expected_days} verschiedene Tage geladen."

    visible_dates = desktop_page.get_by_test_id("day-date").all_inner_texts()
    assert len(visible_dates) == len(set(visible_dates)), f"Doppelter Tageskopf: {visible_dates}"
