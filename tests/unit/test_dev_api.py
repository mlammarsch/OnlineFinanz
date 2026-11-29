"""Tests fuer Entwicklungsmodus, App-Info und Demo-Route (T-117).

Referenziert F-UI-05 (Demo-Daten laden und Leerzustand der Startseite) und
F-DES-10 (Design-Seite im Entwicklungsmodus) sowie N-SEC-02 (keine Geheimnisse
in Antwort oder Ereignis) und F-CON-04 (Ereignis ``account.changed``). Alle
Demo-Daten sind rein erfunden (siehe ``finue.demo``); es gibt keine echten
Zugangsdaten (D8).
"""

from __future__ import annotations

import json
import queue
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from finue import __version__
from finue import demo as demo_module
from finue.config import Settings, get_settings
from finue.main import create_app
from finue.models.account import Account
from finue.services.events import Event, EventSubscription

# Offensichtliche Testwerte; keine Geheimnisse.
EXISTING_ACCOUNT_NAME = "Vorhandenes Testkonto"


@pytest.fixture
def dev_settings(tmp_path: Path) -> Settings:
    """Settings mit aktivem Entwicklungsmodus auf temporaerer SQLite-Datei."""

    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'dev.db').as_posix()}",
        data_dir=tmp_path,
        dev_mode=True,
    )


@pytest.fixture
def dev_client(dev_settings: Settings) -> Iterator[TestClient]:
    """Laufender ``TestClient`` mit aktivem Entwicklungsmodus (Lifespan ausgefuehrt)."""

    with TestClient(create_app(dev_settings)) as test_client:
        yield test_client


def _add_existing_account(client: TestClient) -> int:
    """Legt ein einzelnes Konto direkt an (kein Demo-Bestand)."""

    session_factory = client.app.state.session_factory
    with session_factory() as session:
        account = Account(name=EXISTING_ACCOUNT_NAME)
        session.add(account)
        session.commit()
        return account.id


def _account_count(client: TestClient) -> int:
    """Zaehlt die Konten ueber die App-Session-Factory (ORM, kein rohes SQL)."""

    session_factory = client.app.state.session_factory
    with session_factory() as session:
        return len(list(session.query(Account)))


def _account_names(client: TestClient) -> set[str]:
    """Liefert die Namen aller Konten ueber die App-Session-Factory."""

    session_factory = client.app.state.session_factory
    with session_factory() as session:
        return {account.name for account in session.query(Account)}


def _drain(subscription: EventSubscription) -> list[Event]:
    """Leert ein Ereignis-Abonnement ohne Blockieren."""

    events: list[Event] = []
    while True:
        try:
            events.append(subscription.get(timeout=0))
        except queue.Empty:
            return events


# ------------------------------------------------------------------ F-UI-05


def test_app_info_felder_ohne_geheimnis(client: TestClient) -> None:
    """F-UI-05/N-SEC-02: GET /api/app-info liefert nur die drei Felder, keine Geheimnisse."""

    response = client.get("/api/app-info")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"version", "dev_mode", "has_accounts"}
    assert body["version"] == __version__
    assert body["dev_mode"] is False
    assert body["has_accounts"] is False

    serialized = json.dumps(body).lower()
    for forbidden in ("pin", "tan", "secret", "token", "password", "key"):
        assert forbidden not in serialized


def test_app_info_meldet_entwicklungsmodus(dev_client: TestClient) -> None:
    """F-UI-05: bei aktivem Modus meldet app-info dev_mode=true."""

    body = dev_client.get("/api/app-info").json()

    assert body["dev_mode"] is True
    assert body["has_accounts"] is False


def test_app_info_meldet_vorhandene_konten(client: TestClient) -> None:
    """F-UI-05: has_accounts ist wahr, sobald ein Konto existiert (Leerzustand)."""

    account_id = _add_existing_account(client)

    body = client.get("/api/app-info").json()

    assert account_id > 0
    assert body["has_accounts"] is True


def test_dev_demo_ohne_modus_liefert_404(client: TestClient) -> None:
    """F-UI-05: ohne Entwicklungsmodus antwortet POST /api/dev/demo 404."""

    response = client.post("/api/dev/demo")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
    assert _account_count(client) == 0


def test_dev_demo_legt_bestand_an_und_meldet_ereignisse(dev_client: TestClient) -> None:
    """F-UI-05/F-CON-04: im Modus laedt die Route den Demo-Bestand und meldet account.changed."""

    subscription = dev_client.app.state.event_bus.subscribe_queue(maxsize=16)
    try:
        response = dev_client.post("/api/dev/demo")
    finally:
        subscription.close()

    assert response.status_code == 201
    account_ids = response.json()["accounts"]
    assert len(account_ids) == len(demo_module.DEMO_ACCOUNT_NAMES) == 3
    assert all(isinstance(item, int) and item > 0 for item in account_ids)

    # Der Bestand ist wirklich angelegt.
    assert _account_count(dev_client) == 3
    assert _account_names(dev_client) == set(demo_module.DEMO_ACCOUNT_NAMES)
    assert dev_client.get("/api/app-info").json()["has_accounts"] is True

    # Ein Ereignis je neuem Konto, ohne Geheimnisse (N-SEC-02).
    events = _drain(subscription)
    assert [event.type for event in events] == ["account.changed"] * 3
    assert sorted(event.get("account") for event in events) == sorted(account_ids)

    # Zweiter Aufruf trifft auf vorhandene Konten.
    second = dev_client.post("/api/dev/demo")
    assert second.status_code == 409


def test_dev_demo_409_bei_vorhandenen_konten_legt_nichts_an(dev_client: TestClient) -> None:
    """F-UI-05: bei vorhandenen Konten antwortet die Route 409 und legt nichts an."""

    _add_existing_account(dev_client)

    response = dev_client.post("/api/dev/demo")

    assert response.status_code == 409
    assert response.json()["code"] == "conflict"
    assert response.json()["message"]
    assert _account_count(dev_client) == 1
    assert _account_names(dev_client) == {EXISTING_ACCOUNT_NAME}


def test_dev_mode_env_schalter(monkeypatch: pytest.MonkeyPatch) -> None:
    """F-UI-05: FINUE_DEV_MODE schaltet den Entwicklungsmodus (Standard aus)."""

    monkeypatch.delenv("FINUE_DEV_MODE", raising=False)
    get_settings.cache_clear()
    assert get_settings().dev_mode is False

    monkeypatch.setenv("FINUE_DEV_MODE", "1")
    get_settings.cache_clear()
    assert get_settings().dev_mode is True
    get_settings.cache_clear()
