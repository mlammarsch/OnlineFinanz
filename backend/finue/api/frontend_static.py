"""Auslieferung des gebauten Frontends (``frontend/dist``) durch FastAPI (D6).

Im Produktionsbetrieb liefert FastAPI das gebaute Vite-Bundle aus
(``frontend/dist``, Standard aus ``Settings.frontend_dist``). Das ist die
Grundlage der Browser-E2E-Tests (M5) und des Ein-Container-Betriebs (M10).

Verhalten:

- Existiert ``frontend_dist`` mit ``index.html``, liefert ein Nicht-``/api``-,
  Nicht-``/mcp``-Pfad ohne passende Route eine vorhandene Datei; sonst faellt die
  Antwort auf ``index.html`` zurueck (Client-Routing, z. B. ``/konten/3``,
  ``/design``, F-MOB-05).
- ``/api/*`` und ``/mcp/*`` bleiben unberuehrt: unbekannte Pfade erhalten weiter
  den 404 im JSON-Fehlerformat (F-CON-02), damit API- und Frontend-Laufbahn nicht
  vermischt werden.
- Dateien unter ``/assets`` tragen einen langen Cache (Inhalts-Hash im Namen),
  ``index.html`` und uebrige Dateien keinen Cache.
- Kein Pfad ausserhalb von ``frontend_dist`` ist erreichbar (N-OPS-06): der
  angeforderte Pfad wird aufgeloest und gegen das Verzeichnis geprueft.

Die Auslieferung haengt nicht an einer eigenen Route, sondern am 404-Zweig der
Fehlerbehandlung. Sonst wuerde eine Catch-all-Route spaeter an der App
registrierte Routen verdecken (z. B. Test-Routen aus ``create_app``); die 404-
Behandlung greift dagegen nur, wenn keine Route gepasst hat.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, Response

__all__ = ["ASSET_CACHE_CONTROL", "INDEX_CACHE_CONTROL", "resolve_frontend_dist", "spa_response"]

# Lange Cache-Dauer fuer inhaltsgehashte Dateien unter ``/assets`` (ein Jahr).
ASSET_CACHE_CONTROL = "public, max-age=31536000, immutable"

# ``index.html`` und sonstige Dateien nie cachen (schneller Wechsel nach Deploy).
INDEX_CACHE_CONTROL = "no-cache"

# Praefixe, die nie an das Frontend-Fallback gehen (API und kuenftiger MCP-Server).
RESERVED_PREFIXES = frozenset({"api", "mcp"})

# Nur lesende Methoden erhalten das Frontend-Fallback.
READ_METHODS = frozenset({"GET", "HEAD"})

INDEX_FILE = "index.html"
ASSETS_DIR = "assets"


def resolve_frontend_dist(raw: Path) -> Path | None:
    """Loest das dist-Verzeichnis auf, wenn es mit ``index.html`` vorliegt.

    Args:
        raw: Konfiguriertes Verzeichnis (relativ zur Projektwurzel oder absolut).

    Returns:
        Absoluter Pfad zum dist-Verzeichnis, wenn es existiert und ``index.html``
        enthaelt; sonst ``None`` (App startet dann ohne statische Auslieferung).
    """

    resolved = raw.resolve()
    if resolved.is_dir() and (resolved / INDEX_FILE).is_file():
        return resolved
    return None


def _is_reserved(path: str) -> bool:
    """True, wenn der Pfad unter ``/api`` oder ``/mcp`` liegt (nie Fallback)."""

    first = path.lstrip("/").split("/", 1)[0]
    return first in RESERVED_PREFIXES


def _safe_file(root: Path, path: str) -> Path | None:
    """Liefert die angeforderte Datei innerhalb von ``root`` oder ``None``.

    Der Pfad wird aufgeloest und gegen ``root`` geprueft; Pfade ausserhalb
    (``..``, absolute Pfade, Symlink-Ausbrueche) ergeben ``None`` (N-OPS-06).
    """

    relative = path.lstrip("/")
    if not relative or relative.endswith("/"):
        return None
    candidate = (root / relative).resolve()
    if candidate == root or not candidate.is_relative_to(root):
        return None
    return candidate


def _file_response(target: Path, path: str) -> FileResponse:
    """Baut die Antwort fuer eine vorhandene Datei mit passendem Cache-Verhalten."""

    first = path.lstrip("/").split("/", 1)[0]
    cache = ASSET_CACHE_CONTROL if first == ASSETS_DIR else INDEX_CACHE_CONTROL
    return FileResponse(target, headers={"Cache-Control": cache})


def spa_response(request: Request, dist_dir: Path | None) -> Response | None:
    """Liefert die Frontend-Antwort fuer einen nicht gerouteten Pfad oder ``None``.

    Wird aus dem 404-Zweig der Fehlerbehandlung aufgerufen. ``None`` bedeutet, die
    Behandlung faellt auf den JSON-Fehler zurueck (API-Pfade, andere Methoden,
    fehlendes Verzeichnis).

    Args:
        request: Aktueller Request (Methode und Pfad werden ausgewertet).
        dist_dir: Aufgeloestes dist-Verzeichnis aus ``resolve_frontend_dist`` oder
            ``None``, wenn nicht vorhanden.

    Returns:
        Antwort mit der gewuenschten Datei bzw. ``index.html``, oder ``None``.
    """

    if dist_dir is None or request.method not in READ_METHODS:
        return None
    path = request.url.path
    if _is_reserved(path):
        return None
    target = _safe_file(dist_dir, path)
    if target is not None and target.is_file():
        return _file_response(target, path)
    # Client-Routing: unbekannter Nicht-API-Pfad liefert die SPA-Einstiegsseite.
    return FileResponse(dist_dir / INDEX_FILE, headers={"Cache-Control": INDEX_CACHE_CONTROL})
