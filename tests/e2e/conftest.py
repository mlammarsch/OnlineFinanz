"""Playwright-Infrastruktur fuer die Browser-E2E-Tests (T-122, D7, D6).

Diese Datei ist die gemeinsame Basis der Browser-E2E-Tests unter ``tests/e2e`` und
enthaelt selbst keine Fachlogik. Sie

- baut das Frontend **einmal je Sitzung** (``npm run build``, wenn ``frontend/dist``
  fehlt oder aelter als ``src`` ist),
- startet je Test einen Uvicorn-Prozess mit genau **einem Worker** (D3) auf einem
  freien Port, temporaerer Datenbank, ``dev_mode=True`` und ``frontend_dist=
  frontend/dist`` und wartet auf ``/api/health/ready``,
- liefert die Fixtures ``desktop_page`` (1440x900) und ``mobile_page`` (390x844,
  ``has_touch``, ``is_mobile``) nach D7/F-MOB-15,
- liefert die Fixture ``demo_data`` (``POST /api/dev/demo``, F-UI-05) fuer einen
  Demo-Bestand,
- bietet die Hilfsfunktion :func:`set_color_scheme` (Light/Dark ueber
  ``emulate_media``, F-DES-10) und
- installiert einen **Netzwerkwaechter**, der jede Anfrage an einen fremden Host
  sowie jeden Konsolen-/Seitenfehler als Testfehler meldet (Review-Checkliste
  AGENTS.md: keine Anfragen an fremde Server aus dem Frontend).

Es gibt keinen Netzwerkzugriff auf Banken und keine echten Zugangsdaten
(N-SEC-01/02, D8): die Tests loesen keinen Sync aus. Chromium wird lokal
installiert (``uv run playwright install chromium``), nie im Repo.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest
from playwright.sync_api import (
    Browser,
    BrowserContext,
    ConsoleMessage,
    Error,
    Page,
    Request,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_FRONTEND_DIR = _REPO_ROOT / "frontend"
_FRONTEND_DIST = _FRONTEND_DIR / "dist"

# Viewports nach D7/F-MOB-15.
DESKTOP_VIEWPORT = {"width": 1440, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}

# Nur der Testserver (Loopback) ist erlaubt; jeder andere Host ist ein Testfehler.
_ALLOWED_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

# Die "leere" FinTS-Produkt-ID stoert den reinen Browser-Lauf nicht (kein Sync).
_PRODUCT_ID_PLACEHOLDER = "0" * 27


# ------------------------------------------------------------------ Frontend-Bau


def _newest_source_mtime() -> float:
    """Neuester Aenderungszeitpunkt der Frontend-Quellen (Build-Ausloeser)."""

    candidates = [
        *(_FRONTEND_DIR / "src").rglob("*"),
        _FRONTEND_DIR / "index.html",
        _FRONTEND_DIR / "vite.config.ts",
        _FRONTEND_DIR / "package.json",
    ]
    newest = 0.0
    for path in candidates:
        if path.is_file():
            newest = max(newest, path.stat().st_mtime)
    return newest


def _run_npm(args: list[str]) -> None:
    """Fuehrt einen npm-Befehl im ``frontend/``-Verzeichnis aus (Exit-Code zaehlt)."""

    npm = shutil.which("npm")
    if npm is None:
        raise RuntimeError("npm nicht gefunden (Node.js fehlt).")
    proc = subprocess.run(
        [npm, *args],
        cwd=_FRONTEND_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"npm {' '.join(args)} fehlgeschlagen (Exit {proc.returncode}):\n{detail}")


@pytest.fixture(scope="session")
def frontend_dist() -> Path:
    """Baut ``frontend/dist`` einmal je Sitzung, wenn es fehlt oder aelter als ``src`` ist."""

    index = _FRONTEND_DIST / "index.html"
    stale = not index.is_file() or index.stat().st_mtime < _newest_source_mtime()
    if stale:
        if not (_FRONTEND_DIR / "node_modules").is_dir():
            _run_npm(["ci"])
        _run_npm(["run", "build"])
    if not index.is_file():
        raise RuntimeError(f"frontend/dist/index.html fehlt nach dem Bau: {index}")
    return _FRONTEND_DIST


# ------------------------------------------------------------------ Server


@dataclass
class E2EServer:
    """Laufender Uvicorn-Prozess mit Adresse, Datenverzeichnis und Logdatei."""

    proc: subprocess.Popen[bytes]
    base_url: str
    data_dir: Path
    log_path: Path
    log_file: object = field(repr=False)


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
def e2e_server(frontend_dist: Path, tmp_path: Path) -> Iterator[E2EServer]:
    """Startet einen Uvicorn-Prozess: ein Worker (D3), Temp-DB, dev_mode, ``frontend/dist``.

    Der Server liefert sowohl ``/api`` als auch das gebaute Frontend (D6). Die
    Einstellungen kommen ueber Umgebungsvariablen: ``DATA_DIR`` (temporaere
    Datenbank), ``FRONTEND_DIST`` (gebuantes Frontend), ``FINUE_DEV_MODE=1``
    (F-UI-05). Es werden keine echten Bankzugaenge verwendet (D8, N-SEC-02).
    """

    data_dir = tmp_path / "data"
    data_dir.mkdir()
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

    log_file = log_path.open("wb")
    cmd = [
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
    ]
    proc = subprocess.Popen(
        cmd,
        cwd=str(_REPO_ROOT),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    server = E2EServer(proc=proc, base_url=base_url, data_dir=data_dir, log_path=log_path, log_file=log_file)
    try:
        _wait_for_ready(base_url, proc)
        yield server
    finally:
        _stop_process(proc)
        log_file.close()


# ------------------------------------------------------------------ Demo-Daten


@pytest.fixture
def demo_data(e2e_server: E2EServer) -> list[int]:
    """Laedt den Demo-Bestand im Entwicklungsmodus (``POST /api/dev/demo``, F-UI-05).

    Gibt die IDs der angelegten Konten zurueck. Ausserhalb des Entwicklungsmodus
    waere die Route 404; hier ist ``FINUE_DEV_MODE=1`` gesetzt.
    """

    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        response = client.post("/api/dev/demo")
    assert response.status_code == 201, f"Demo-Laden fehlgeschlagen: {response.status_code} {response.text}"
    return [int(account_id) for account_id in response.json()["accounts"]]


# ------------------------------------------------------------------ Netzwerk-/Fehlerwaechter


def _request_host(url: str) -> str | None:
    """Host einer http(s)-Anfrage; ``None`` fuer andere Schemata (data:, blob:, ...)."""

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None
    return parsed.hostname


class PageGuard:
    """Sammelt fremde Anfragen, Konsolen- und Seitenfehler einer Browserseite.

    Wird von den Page-Fixtures an die Seite gehaengt und beim Teardown geprueft:
    jede Anfrage an einen fremden Host sowie jeder Konsolen- oder Seitenfehler
    laesst den Test fehlschlagen.
    """

    def __init__(self) -> None:
        self.foreign_requests: list[str] = []
        self.console_errors: list[str] = []
        self.page_errors: list[str] = []

    def on_request(self, request: Request) -> None:
        """Merkt Anfragen an fremde Hosts (kein Fremdserver aus dem Frontend)."""

        host = _request_host(request.url)
        if host is not None and host not in _ALLOWED_HOSTS:
            self.foreign_requests.append(request.url)

    def on_console(self, message: ConsoleMessage) -> None:
        """Merkt Konsolenfehler (``console.error``)."""

        if message.type == "error":
            self.console_errors.append(message.text)

    def on_page_error(self, error: Error) -> None:
        """Merkt unbehandelte Fehler der Seite (``pageerror``)."""

        self.page_errors.append(str(error))

    def raise_if_violations(self) -> None:
        """Meldet gesammelte Verstoesse als Testfehler."""

        problems: list[str] = []
        if self.foreign_requests:
            problems.append("Anfragen an fremde Hosts: " + ", ".join(sorted(set(self.foreign_requests))))
        if self.console_errors:
            problems.append("Konsolenfehler: " + " | ".join(self.console_errors))
        if self.page_errors:
            problems.append("Seitenfehler: " + " | ".join(self.page_errors))
        if problems:
            raise AssertionError("; ".join(problems))


def _attach_guard(context: BrowserContext) -> tuple[Page, PageGuard]:
    """Oeffnet eine Seite im Kontext und haengt den Waechter an."""

    guard = PageGuard()
    page = context.new_page()
    page.on("request", guard.on_request)
    page.on("console", guard.on_console)
    page.on("pageerror", guard.on_page_error)
    return page, guard


# ------------------------------------------------------------------ Page-Fixtures


@pytest.fixture
def desktop_page(browser: Browser) -> Iterator[Page]:
    """Desktop-Seite 1440x900 mit Netzwerk-/Fehlerwaechter (D7, F-UI-01)."""

    context = browser.new_context(viewport=DESKTOP_VIEWPORT)
    page, guard = _attach_guard(context)
    try:
        yield page
        guard.raise_if_violations()
    finally:
        context.close()


@pytest.fixture
def mobile_page(browser: Browser) -> Iterator[Page]:
    """Mobile Seite 390x844 mit Touch und Mobil-Emulation (D7, F-MOB-15).

    ``has_touch`` und ``is_mobile`` entsprechen der Vorgabe aus D7; der Waechter
    prueft auch hier fremde Anfragen und Konsolenfehler.
    """

    context = browser.new_context(viewport=MOBILE_VIEWPORT, has_touch=True, is_mobile=True)
    page, guard = _attach_guard(context)
    try:
        yield page
        guard.raise_if_violations()
    finally:
        context.close()


# ------------------------------------------------------------------ Hilfsfunktionen


def set_color_scheme(page: Page, scheme: str) -> None:
    """Setzt Light/Dark ueber die Farbschema-Emulation (F-DES-10).

    Args:
        page: Die zu schaltende Seite.
        scheme: ``"light"`` oder ``"dark"``.

    Raises:
        ValueError: bei einem anderen Wert.
    """

    if scheme not in ("light", "dark"):
        raise ValueError("scheme muss 'light' oder 'dark' sein.")
    page.emulate_media(color_scheme=scheme)
