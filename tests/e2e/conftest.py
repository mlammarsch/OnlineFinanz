"""Playwright-Infrastruktur fuer die Browser-E2E-Tests (T-122, T-142, D7, D6).

Diese Datei ist die gemeinsame Basis der Browser-E2E-Tests unter ``tests/e2e``
(inklusive ``tests/e2e/m6``) und enthaelt selbst keine Fachlogik. Sie

- baut das Frontend **einmal je Sitzung** (``npm run build``, wenn ``frontend/dist``
  fehlt oder aelter als ``src`` ist),
- startet je Test einen Uvicorn-Prozess mit genau **einem Worker** (D3) auf einem
  freien Port, temporaerer Datenbank und ``frontend_dist=frontend/dist`` ueber die
  Test-App-Fabrik ``tests/e2e/app_factory.py``; der Prozess ersetzt nur den
  FinTS-Client durch den skriptgesteuerten Fake (D8). Wartet auf
  ``/api/health/ready``,
- macht den Server **indirekt parametrisierbar** (Improve-Eintrag T-122, T-142):
  ``{"dev_mode": False}`` startet ohne Entwicklungsmodus, ``{"script": "sync_tan"}``
  waehlt das Fake-FinTS-Skript (``happy_path``, ``sync_tan``, ``app_tan``,
  ``bank_error``, ...),
- liefert die Fixtures ``desktop_page`` (1440x900) und ``mobile_page`` (390x844,
  ``has_touch``, ``is_mobile``) nach D7/F-MOB-15,
- liefert die Fixture ``demo_data`` (``POST /api/dev/demo``, F-UI-05) fuer einen
  Demo-Bestand und die Fixture ``demo_bank_access`` fuer einen Demo-Bankzugang mit
  wahlweise ``store_pin=false`` (F-KTO-05a, N-SEC-01),
- bietet die Hilfsfunktion :func:`set_color_scheme` (Light/Dark ueber
  ``emulate_media``, F-DES-10) und
- installiert einen **Netzwerkwaechter**, der jede Anfrage an einen fremden Host
  sowie jeden Konsolen-/Seitenfehler als Testfehler meldet (Review-Checkliste
  AGENTS.md: keine Anfragen an fremde Server aus dem Frontend). Erwartete
  409-Konsolenmeldungen lassen sich je Test ueber die Fixture
  :func:`allow_conflict_console` freigeben (Improve-Eintrag T-130).

Es gibt keinen Netzwerkzugriff auf Banken und keine echten Zugangsdaten
(N-SEC-01/02, D8): die Tests bekommen alle Bankdaten aus dem Fake. Chromium wird
lokal installiert (``uv run playwright install chromium``), nie im Repo.
"""

from __future__ import annotations

import os
import re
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

#: Erfundenes Konto des Fake-FinTS mit formal gueltiger IBAN (der Anlage-Assistent
#: prueft die IBAN, F-KTO-04). Frei erfunden; keine echten Kontodaten (D8).
DEMO_ACCESS_BLZ = "37040044"
DEMO_ACCESS_FINTS_URL = "https://fints.example.invalid/fints"
DEMO_ACCESS_BANK_NAME = "Erfundene Testbank"
DEMO_ACCESS_LOGIN = "erfundener-nutzer"


@dataclass(frozen=True)
class ServerConfig:
    """Konfiguration des E2E-Servers (Improve-Eintrag T-122, T-142).

    ``dev_mode`` steuert den Entwicklungsmodus (F-UI-05), ``script`` waehlt das
    Fake-FinTS-Skript (D8).
    """

    dev_mode: bool = True
    script: str = "happy_path"


def _server_config(param: object) -> ServerConfig:
    """Uebersetzt den indirekten ``e2e_server``-Parameter in eine :class:`ServerConfig`.

    Zulaessig: ``None`` (Standard: ``dev_mode`` an, ``happy_path``), ein
    Skriptname (``str``, ``dev_mode`` an), eine :class:`ServerConfig` oder ein
    ``dict`` mit den Schluesseln ``dev_mode`` und ``script``. Beispiele:
    ``@pytest.mark.parametrize("e2e_server", [{"dev_mode": False}], indirect=True)``
    bzw. ``[{"script": "sync_tan"}]``.
    """

    if param is None:
        return ServerConfig()
    if isinstance(param, ServerConfig):
        return param
    if isinstance(param, str):
        return ServerConfig(script=param)
    if isinstance(param, dict):
        return ServerConfig(
            dev_mode=bool(param.get("dev_mode", True)),
            script=str(param.get("script", "happy_path")),
        )
    raise TypeError(f"Ungueltige e2e_server-Parametrisierung: {param!r}")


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
def e2e_server(
    frontend_dist: Path,
    tmp_path: Path,
    request: pytest.FixtureRequest,
) -> Iterator[E2EServer]:
    """Startet einen Uvicorn-Prozess: ein Worker (D3), Temp-DB, Fake-FinTS, ``frontend/dist``.

    Der Server liefert sowohl ``/api`` als auch das gebaute Frontend (D6) und
    ersetzt nur den FinTS-Client durch den Fake (D8). Der Test kann die Fixture
    indirekt parametrisieren (Improve-Eintrag T-122, T-142):
    ``{"dev_mode": False}`` startet ohne Entwicklungsmodus und damit ohne
    Demo-Aktion (F-UI-05), ``{"script": "sync_tan"}`` waehlt das Fake-Skript.
    Die Einstellungen kommen ueber Umgebungsvariablen; die App-Fabrik
    ``tests/e2e/app_factory.py`` liest sie. Es werden keine echten Bankzugaenge
    verwendet (D8, N-SEC-02).
    """

    config = _server_config(getattr(request, "param", None))
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    log_path = tmp_path / "server.log"

    env = dict(os.environ)
    env["FINUE_E2E_DATA_DIR"] = str(data_dir)
    env["FINUE_E2E_SCRIPT"] = config.script
    env["FRONTEND_DIST"] = str(frontend_dist)
    env["FINUE_DEV_MODE"] = "1" if config.dev_mode else "0"
    env["FINTS_PRODUCT_ID"] = env.get("FINTS_PRODUCT_ID", _PRODUCT_ID_PLACEHOLDER)
    # Wurzel- und Backend-Pfad: die Fabrik liegt unter ``tests.e2e.app_factory``,
    # das Paket ``finue`` unter ``backend``.
    env["PYTHONPATH"] = os.pathsep.join([str(_REPO_ROOT), str(_REPO_ROOT / "backend"), env.get("PYTHONPATH", "")])
    env.setdefault("PYTHONUTF8", "1")

    log_file = log_path.open("wb")
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "--factory",
        "tests.e2e.app_factory:create_app",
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


# ------------------------------------------------------------------ Demo-Bankzugang


@dataclass(frozen=True)
class DemoBankAccess:
    """Angelegter Demo-Bankzugang fuer die Fake-FinTS-Tests (D8, N-SEC-01)."""

    bank_id: int
    access_id: int
    store_pin: bool


def create_demo_bank_access(
    client: httpx.Client,
    *,
    store_pin: bool = False,
    blz: str = DEMO_ACCESS_BLZ,
) -> DemoBankAccess:
    """Legt ueber die API Bank und Bankzugang an (F-KTO-05a, D8).

    ``store_pin=False`` haelt die PIN ausschliesslich im Arbeitsspeicher
    (N-SEC-01); die Antwort traegt nie eine PIN. Bei ``store_pin=True``
    verschluesselt der Server die PIN (Fernet, N-SEC-01) - der Test selbst kennt
    keine PIN.
    """

    bank = client.post(
        "/api/banks",
        json={"blz": blz, "name": DEMO_ACCESS_BANK_NAME, "fints_url": DEMO_ACCESS_FINTS_URL},
    )
    assert bank.status_code == 201, f"Bank anlegen fehlgeschlagen: {bank.status_code} {bank.text}"
    access = client.post(
        "/api/bank-accesses",
        json={"blz": blz, "login_name": DEMO_ACCESS_LOGIN, "store_pin": store_pin},
    )
    assert access.status_code == 201, f"Bankzugang anlegen fehlgeschlagen: {access.status_code} {access.text}"
    body = access.json()
    assert body["store_pin"] is store_pin
    return DemoBankAccess(bank_id=int(bank.json()["id"]), access_id=int(body["id"]), store_pin=store_pin)


@pytest.fixture
def demo_bank_access(e2e_server: E2EServer, request: pytest.FixtureRequest) -> DemoBankAccess:
    """Demo-Bankzugang mit waehlbarem ``store_pin`` (Standard ``False``, D8).

    Indirekt parametrisierbar:
    ``@pytest.mark.parametrize("demo_bank_access", [True], indirect=True)`` legt
    den Zugang mit ``store_pin=True`` an. Ohne Parametrisierung ist ``store_pin``
    ``False`` (PIN nur im Arbeitsspeicher, N-SEC-01). Der Bankzugang ist die
    Grundlage der M6-Sync-Tests (T-151/T-153); Konten entdeckt und legt der Test
    ueber ``POST /api/bank-accesses/{id}/discover`` bzw. ``.../accounts`` an (D8,
    das Fake-Skript des Servers liefert die Konten).
    """

    store_pin = bool(getattr(request, "param", False))
    with httpx.Client(base_url=e2e_server.base_url, timeout=30.0) as client:
        return create_demo_bank_access(client, store_pin=store_pin)


# ------------------------------------------------------------------ Netzwerk-/Fehlerwaechter


def _request_host(url: str) -> str | None:
    """Host einer http(s)-Anfrage; ``None`` fuer andere Schemata (data:, blob:, ...)."""

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None
    return parsed.hostname


#: Erwartete 409-Ressourcenmeldung des Browsers. Fuer bewusste Konflikttests
#: (F-CON-02) darf der Waechter genau diese Meldung ignorieren, sonst bleibt sie
#: ein Testfehler (Improve-Eintrag T-130, T-142).
CONFLICT_CONSOLE_PATTERN = re.compile(r"Failed to load resource.*\b409\b")

#: Erwartete 422-Ressourcenmeldung des Browsers fuer einen bewusst ausgeloesten,
#: vom UI behandelten Anwendungsfehler. Fuer solche Tests darf der Waechter genau
#: diese Meldung ignorieren (Improve-Eintrag T-161).
UNPROCESSABLE_CONSOLE_PATTERN = re.compile(r"Failed to load resource.*\b422\b")


class ConsolePolicy:
    """Legt fest, welche erwarteten Konsolenmeldungen der Waechter toleriert.

    Standard: keine. Die Fixture :func:`allow_conflict_console` setzt
    ``allow_conflict_resource`` und erlaubt so dem Test die erwartete
    409-Ressourcenmeldung (Improve-Eintrag T-130); :func:`allow_unprocessable_console`
    erlaubt die erwartete 422-Ressourcenmeldung eines vom UI behandelten
    Anwendungsfehlers (Improve-Eintrag T-161). ``guard`` verweist auf den Waechter
    der zuletzt geoeffneten Seite, damit ein Test die gesammelten Meldungen
    pruefen kann.
    """

    def __init__(self) -> None:
        self.allow_conflict_resource = False
        self.allow_unprocessable_resource = False
        self.guard: PageGuard | None = None

    def allows(self, text: str) -> bool:
        """True, wenn ``text`` eine ausdruecklich erlaubte Meldung ist."""

        if self.allow_conflict_resource and CONFLICT_CONSOLE_PATTERN.search(text) is not None:
            return True
        return self.allow_unprocessable_resource and UNPROCESSABLE_CONSOLE_PATTERN.search(text) is not None


class PageGuard:
    """Sammelt fremde Anfragen, Konsolen- und Seitenfehler einer Browserseite.

    Wird von den Page-Fixtures an die Seite gehaengt und beim Teardown geprueft:
    jede Anfrage an einen fremden Host sowie jeder Konsolen- oder Seitenfehler
    laesst den Test fehlschlagen. Erwartete Meldungen aus :class:`ConsolePolicy`
    sind ausgenommen (Improve-Eintrag T-130).
    """

    def __init__(self, policy: ConsolePolicy) -> None:
        self._policy = policy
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

    def unexpected_console_errors(self) -> list[str]:
        """Konsolenfehler ohne die ausdruecklich erlaubten Meldungen."""

        return [error for error in self.console_errors if not self._policy.allows(error)]

    def raise_if_violations(self) -> None:
        """Meldet gesammelte Verstoesse als Testfehler."""

        problems: list[str] = []
        if self.foreign_requests:
            problems.append("Anfragen an fremde Hosts: " + ", ".join(sorted(set(self.foreign_requests))))
        console_errors = self.unexpected_console_errors()
        if console_errors:
            problems.append("Konsolenfehler: " + " | ".join(console_errors))
        if self.page_errors:
            problems.append("Seitenfehler: " + " | ".join(self.page_errors))
        if problems:
            raise AssertionError("; ".join(problems))


def _attach_guard(context: BrowserContext, policy: ConsolePolicy) -> tuple[Page, PageGuard]:
    """Oeffnet eine Seite im Kontext und haengt den Waechter an."""

    guard = PageGuard(policy)
    policy.guard = guard
    page = context.new_page()
    page.on("request", guard.on_request)
    page.on("console", guard.on_console)
    page.on("pageerror", guard.on_page_error)
    return page, guard


# ------------------------------------------------------------------ Page-Fixtures


@pytest.fixture
def console_policy() -> ConsolePolicy:
    """Standard-Richtlinie des Konsolenwaechters: keine Meldung erlaubt (T-142)."""

    return ConsolePolicy()


@pytest.fixture
def allow_conflict_console(console_policy: ConsolePolicy) -> ConsolePolicy:
    """Erlaubt dem Test die erwartete 409-Konsolenmeldung (Improve-Eintrag T-130).

    Nur wenn ein Test diese Fixture anfordert, ignoriert der Waechter die
    Browser-Meldung "Failed to load resource ... 409 (Conflict)"; alle anderen
    Konsolenfehler bleiben Testfehler. Die Page-Fixtures teilen dieselbe
    :class:`ConsolePolicy`, damit die Freigabe greift.
    """

    console_policy.allow_conflict_resource = True
    return console_policy


@pytest.fixture
def allow_unprocessable_console(console_policy: ConsolePolicy) -> ConsolePolicy:
    """Erlaubt dem Test die erwartete 422-Konsolenmeldung (Improve-Eintrag T-161).

    Nur wenn ein Test diese Fixture anfordert, ignoriert der Waechter die
    Browser-Meldung "Failed to load resource ... 422 (Unprocessable Entity)";
    alle anderen Konsolenfehler bleiben Testfehler. Gedacht fuer Tests, die
    bewusst einen vom UI behandelten Anwendungsfehler ausloesen (z. B. eine
    leere Import-Datei ohne Buchungen). Die Page-Fixtures teilen dieselbe
    :class:`ConsolePolicy`, damit die Freigabe greift.
    """

    console_policy.allow_unprocessable_resource = True
    return console_policy


@pytest.fixture
def desktop_page(browser: Browser, console_policy: ConsolePolicy) -> Iterator[Page]:
    """Desktop-Seite 1440x900 mit Netzwerk-/Fehlerwaechter (D7, F-UI-01)."""

    context = browser.new_context(viewport=DESKTOP_VIEWPORT)
    page, guard = _attach_guard(context, console_policy)
    try:
        yield page
        guard.raise_if_violations()
    finally:
        context.close()


@pytest.fixture
def mobile_page(browser: Browser, console_policy: ConsolePolicy) -> Iterator[Page]:
    """Mobile Seite 390x844 mit Touch und Mobil-Emulation (D7, F-MOB-15).

    ``has_touch`` und ``is_mobile`` entsprechen der Vorgabe aus D7; der Waechter
    prueft auch hier fremde Anfragen und Konsolenfehler.
    """

    context = browser.new_context(viewport=MOBILE_VIEWPORT, has_touch=True, is_mobile=True)
    page, guard = _attach_guard(context, console_policy)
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
