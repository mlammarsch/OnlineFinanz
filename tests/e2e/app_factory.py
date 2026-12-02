"""App-Fabrik fuer die Browser-E2E-Tests (T-142, D3/D6/D8).

Der Browser-E2E-Server laeuft als eigener Uvicorn-Prozess mit genau einem Worker
(D3) und liefert das gebaute Frontend aus (D6). Diese Fabrik ist die nahtgleiche
Entsprechung von ``tests/e2e_api/app_factory.py``: sie ersetzt ausschliesslich den
FinTS-Client durch den skriptgesteuerten ``FakeFinTS3PinTanClient`` aus
``tests/fixtures/fints_fake.py`` (D8). Alles andere ist die echte App; so laufen
die Tests gegen den echten ASGI-Stack (Routing, Middleware, SSE,
SPA-Auslieferung) statt gegen einen ``TestClient``.

Es gibt keinen Netzwerkzugriff auf Banken und keine echten Zugangsdaten
(N-SEC-01/02); alle Fake-Daten sind erfunden.

Umgebungsvariablen (vom ``tests/e2e/conftest.py`` gesetzt):

- ``FINUE_E2E_DATA_DIR``: Pflicht; temporaeres Datenverzeichnis (SQLite-Datei,
  Schluesseldatei, Logs). Fehlt der Wert, bricht der Start mit klarer Meldung ab.
- ``FINUE_E2E_SCRIPT``: Name des Fake-FinTS-Skripts (Standard ``happy_path``),
  z. B. ``sync_tan`` (Text-TAN), ``app_tan`` (App-Freigabe) oder ``bank_error``
  (Bankfehler mit Code und Klartext).
- ``FINUE_DEV_MODE``: Entwicklungsmodus an (``1``) oder aus (``0``); steuert die
  Startseiten-Aktion "Demo-Daten laden" (F-UI-05) und wird aus der Umgebung
  gelesen.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from finue.config import Settings
from finue.main import create_app as _create_app

__all__ = ["create_app"]

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "fints_fake.py"

#: Platzhalter-Produkt-ID (nur Signatur; der Fake liest sie nicht). Kein
#: Geheimnis; verhindert nur, dass eine fehlende Konfiguration den Server stoert.
_PRODUCT_ID_PLACEHOLDER = "0" * 27


def _load_fake_module() -> ModuleType:
    """Laedt den Fake-FinTS-Baustein aus der Fixture-Datei (wie die Tests)."""

    spec = importlib.util.spec_from_file_location("e2e_browser_fints_fake", _FIXTURES)
    if spec is None or spec.loader is None:  # pragma: no cover - Ladefehler der Umgebung
        raise RuntimeError(f"Fake-FinTS-Modul nicht ladbar: {_FIXTURES}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _settings() -> Settings:
    """Baut die E2E-Settings aus dem temporaeren Datenverzeichnis.

    ``data_dir`` kommt explizit aus ``FINUE_E2E_DATA_DIR``; ``dev_mode`` und
    ``fints_product_id`` liest ``Settings`` aus der Umgebung (``FINUE_DEV_MODE``,
    ``FINTS_PRODUCT_ID``), damit der Schalter ohne Aenderung an der Fabrik
    umgelegt werden kann (F-UI-05).
    """

    data_dir = os.environ.get("FINUE_E2E_DATA_DIR")
    if not data_dir:
        raise RuntimeError("FINUE_E2E_DATA_DIR ist nicht gesetzt.")
    return Settings(
        _env_file=None,
        data_dir=Path(data_dir),
        fints_product_id=os.environ.get("FINUE_E2E_PRODUCT_ID", _PRODUCT_ID_PLACEHOLDER),
        # Kurzer Heartbeat/Abrufabstand: die SSE-Zustellung wird dadurch auch
        # fuer die Browser-Tests zeitnah, ohne die Produktions-Semantik zu
        # aendern (F-CON-04).
        api_sse_heartbeat_seconds=float(os.environ.get("FINUE_E2E_SSE_HEARTBEAT", "0.5")),
    )


def create_app() -> Any:
    """Uvicorn-Fabrik: echte App, nur der FinTS-Client ist der Fake (D3, D8)."""

    fake = _load_fake_module()
    script_name = os.environ.get("FINUE_E2E_SCRIPT", "happy_path")

    # Eine Fake-Client-Instanz je Serverprozess (wie tests/e2e_api/app_factory.py):
    # der Fake haelt den TAN-Dialog (``_pending_tan``/``_paused``) in der Instanz,
    # den die Bibliothek nur auf derselben Instanz fortsetzen kann. Die
    # Browser-E2E nutzt genau einen Bankzugang, daher reicht eine Instanz je
    # Prozess (D8).
    holder: dict[str, Any] = {}

    def client_factory(**kwargs: Any) -> Any:
        client = holder.get("client")
        if client is not None:
            return client
        # Der erste Aufbau kommt ohne ``from_data``; ein etwaiges ``from_data``
        # waere nur die Fortsetzung und trifft immer die gecachte Instanz.
        kwargs.pop("from_data", None)
        script_factory = fake.SCRIPT_FACTORIES.get(script_name)
        if script_factory is None:  # pragma: no cover - Fehlkonfiguration
            raise RuntimeError(f"Unbekanntes Fake-FinTS-Skript: {script_name!r}")
        client = fake.FakeFinTS3PinTanClient(script=script_factory(), **kwargs)
        holder["client"] = client
        return client

    return _create_app(_settings(), sync_client_factory=client_factory)
