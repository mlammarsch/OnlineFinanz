"""Tests fuer die Auslieferung von ``frontend/dist`` mit SPA-Fallback (T-119, D6).

Geprueft wird die Produktionsauslieferung des gebauten Vite-Bundles durch
FastAPI: statische Datei unter ``/assets`` mit langem Cache, SPA-Fallback fuer
unbekannte Client-Pfade (F-MOB-05, z. B. ``/konten/3``, ``/design``), unberuehrte
``/api``- und ``/mcp``-Pfade mit JSON-Fehlerformat (F-CON-02) sowie der Schutz vor
Pfadausbruechen (Traversal, N-OPS-06). Fehlt das Verzeichnis, startet die App
ohne statische Auslieferung (nur API).

Die Tests bauen ein temporaeres dist-Verzeichnis und injizieren es ueber
``Settings(frontend_dist=...)``; das echte ``frontend/dist`` ist nicht
Voraussetzung.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from finue.api.frontend_static import (
    ASSET_CACHE_CONTROL,
    INDEX_CACHE_CONTROL,
    resolve_frontend_dist,
)
from finue.config import Settings, get_settings
from finue.main import create_app

INDEX_MARKER = "INDEX-STARTSEITE"
ASSET_BODY = "console.log('asset');"
# Offensichtlicher Testwert ausserhalb des dist-Verzeichnisses; kein Geheimnis.
SECRET_BODY = "GEHEIM-NICHT-AUSLIEFERN"


@pytest.fixture
def dist_dir(tmp_path: Path) -> Path:
    """Temporaeres dist-Verzeichnis mit ``index.html`` und ``/assets``-Datei."""

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(f"<!doctype html><div id='root'>{INDEX_MARKER}</div>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text(ASSET_BODY, encoding="utf-8")
    return dist


@pytest.fixture
def client(dist_dir: Path, tmp_path: Path) -> Iterator[TestClient]:
    """Laufender ``TestClient`` mit aktivierter Frontend-Auslieferung."""

    settings = Settings(database_url="sqlite:///:memory:", frontend_dist=dist_dir)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_statische_datei_mit_langem_cache(client: TestClient) -> None:
    """D6: eine Datei unter /assets wird mit langem Cache ausgeliefert."""

    response = client.get("/assets/app.js")

    assert response.status_code == 200
    assert response.text == ASSET_BODY
    assert response.headers["cache-control"] == ASSET_CACHE_CONTROL
    assert "javascript" in response.headers["content-type"]


def test_spa_fallback_liefert_index_ohne_cache(client: TestClient) -> None:
    """D6/F-MOB-05: ein unbekannter Client-Pfad liefert index.html ohne Cache."""

    for path in ("/konten/3", "/design", "/gruppen/1"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert INDEX_MARKER in response.text, path
        assert response.headers["cache-control"] == INDEX_CACHE_CONTROL, path


def test_index_direkt_ohne_cache(client: TestClient) -> None:
    """D6: index.html wird direkt ausgeliefert und nicht gecacht."""

    response = client.get("/index.html")

    assert response.status_code == 200
    assert INDEX_MARKER in response.text
    assert response.headers["cache-control"] == INDEX_CACHE_CONTROL


def test_unbekannter_api_pfad_bleibt_json_404(client: TestClient) -> None:
    """D6/F-CON-02: unbekannte /api-Pfade liefern 404 im JSON-Fehlerformat."""

    response = client.get("/api/gibt-es-nicht")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["code"] == "not_found"
    assert INDEX_MARKER not in response.text


def test_mcp_pfad_bleibt_json_404(client: TestClient) -> None:
    """D6: /mcp (kuenftiger MCP-Server, M9) faellt nicht ins Frontend."""

    response = client.get("/mcp")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["code"] == "not_found"


def test_nicht_lesende_methode_bleibt_json_404(client: TestClient) -> None:
    """D6: der Fallback gilt nur fuer GET/HEAD; POST liefert den JSON-Fehler."""

    response = client.post("/konten/3")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["code"] == "not_found"
    assert INDEX_MARKER not in response.text


def test_traversal_erreicht_keine_datei_ausserhalb(client: TestClient, tmp_path: Path) -> None:
    """D6/N-OPS-06: ``..``-Ausbrueche liefern index.html, nie die Zieldatei."""

    (tmp_path / "secret.txt").write_text(SECRET_BODY, encoding="utf-8")

    for path in (
        "/assets/..%2f..%2fsecret.txt",
        "/..%2fsecret.txt",
        "/assets/../../secret.txt",
        "/%2e%2e%2fsecret.txt",
    ):
        response = client.get(path)
        assert response.status_code == 200, path
        assert SECRET_BODY not in response.text, path
        assert INDEX_MARKER in response.text, path


def test_fehlendes_verzeichnis_startet_nur_api(tmp_path: Path) -> None:
    """D6: ohne dist-Verzeichnis startet die App normal, nur die API antwortet."""

    missing = tmp_path / "gibt-es-nicht"
    settings = Settings(database_url="sqlite:///:memory:", frontend_dist=missing)
    with TestClient(create_app(settings)) as test_client:
        assert test_client.get("/api/health").status_code == 200
        # Kein Fallback: unbekannter Client-Pfad bleibt ein JSON-404.
        response = test_client.get("/konten/3")
        assert response.status_code == 404
        assert response.json()["code"] == "not_found"
        assert not hasattr(test_client.app.state, "frontend_dist")


def test_verzeichnis_ohne_index_startet_nur_api(tmp_path: Path) -> None:
    """D6: ein dist-Verzeichnis ohne index.html aktiviert den Fallback nicht."""

    plain = tmp_path / "dist"
    plain.mkdir()
    settings = Settings(database_url="sqlite:///:memory:", frontend_dist=plain)
    with TestClient(create_app(settings)) as test_client:
        assert test_client.get("/konten/3").status_code == 404
        assert not hasattr(test_client.app.state, "frontend_dist")


def test_state_haelt_aufgeloestes_verzeichnis(client: TestClient, dist_dir: Path) -> None:
    """D6: die App hinterlegt das aufgeloeste dist-Verzeichnis in app.state."""

    assert client.app.state.frontend_dist == dist_dir.resolve()


def test_resolve_frontend_dist_lehnt_fehlend_ab(tmp_path: Path) -> None:
    """F-CON-02/N-OPS-06: ``resolve_frontend_dist`` liefert None ohne index.html."""

    assert resolve_frontend_dist(tmp_path / "nichts") is None
    empty = tmp_path / "leer"
    empty.mkdir()
    assert resolve_frontend_dist(empty) is None


def test_config_standard_und_env_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """D6: frontend_dist hat Standard ``frontend/dist`` und ist per FRONTEND_DIST setzbar."""

    from finue.config import Settings as Config

    assert Config.model_fields["frontend_dist"].default == Path("frontend/dist")

    monkeypatch.setenv("FRONTEND_DIST", str(tmp_path))
    get_settings.cache_clear()
    assert get_settings().frontend_dist == tmp_path
    get_settings.cache_clear()
