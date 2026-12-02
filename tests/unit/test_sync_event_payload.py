"""Tests der Sync-Ereignis-Nutzlast ``sync.status``/``tan_required``/``tan_answered`` (T-144).

Referenzierte Anforderungen:

- F-SYN-04: Jede Sitzung kann eine offene TAN-Abfrage einem Job zuordnen. Die
  Ereignisse tragen daher ``job_id`` und ``bank_access_id``; die Challenge holt
  die UI ueber ``GET /api/sync/jobs/{job_id}``.
- F-CON-04: Der Ereignisbus meldet Statuswechsel mit Typ und IDs.
- N-SEC-02/03: Ein Ereignis traegt **keine** Challenge, **keine** TAN und
  **keine** PIN.

Es gibt keine echten Bankzugriffe (D8): Der Fake-Client antwortet aus einem
Skript, alle Konten, Betraege, PIN und TAN sind frei erfunden.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from finue.config import Settings
from finue.main import create_app
from finue.models.account import Account
from finue.services.bank_access import create_access
from finue.services.bank_error_defaults import seed_defaults
from finue.services.events import Event

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "fints_fake.py"
_SPEC = importlib.util.spec_from_file_location("fints_fake_sync_payload", _FIXTURE)
if _SPEC is None or _SPEC.loader is None:  # pragma: no cover - Ladefehler der Umgebung
    raise RuntimeError("fints_fake.py konnte nicht geladen werden")
fints_fake = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = fints_fake
_SPEC.loader.exec_module(fints_fake)

FakeClient = fints_fake.FakeFinTS3PinTanClient
FakeScript = fints_fake.FakeScript
FAKE_PRODUCT_ID = fints_fake.FAKE_PRODUCT_ID
FAKE_USER_ID = fints_fake.FAKE_USER_ID
FAKE_BANK_IDENTIFIER = fints_fake.FAKE_BANK_IDENTIFIER
FAKE_SERVER = fints_fake.FAKE_SERVER
FAKE_IBAN_GIRO = fints_fake.FAKE_IBAN_GIRO
script_tan_text = fints_fake.script_tan_text

# Offensichtliche, erfundene Testmuster - keine echten Geheimnisse (D8).
PIN_MARKER = "PIN-GEHEIM-0815"
TAN_MARKER = "TAN-GEHEIM-4711"

# Erwartete ID-Schluessel je Sync-Ereignis (DoD T-144): nur IDs und der Status.
EXPECTED_KEYS = {
    "sync.status": {"job_id", "bank_access_id", "status"},
    "sync.tan_required": {"job_id", "bank_access_id"},
    "sync.tan_answered": {"job_id", "bank_access_id"},
}

SYNC_EVENT_TYPES = tuple(EXPECTED_KEYS)


class SharedClientFactory:
    """Liefert immer denselben Fake-Client fuer alle Dialoge eines Tests."""

    def __init__(self, script: FakeScript) -> None:
        self._script = script
        self.client: Any | None = None

    def __call__(self, **kwargs: Any) -> Any:
        if self.client is None:
            self.client = FakeClient(script=self._script, **kwargs)
        return self.client


def _make_app(tmp_path: Path, factory: Callable[..., Any], *, name: str = "sync_payload") -> FastAPI:
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / (name + '.db')).as_posix()}",
        data_dir=tmp_path,
        fints_product_id=FAKE_PRODUCT_ID,
    )
    return create_app(settings, clock=None, sync_client_factory=factory)


def _seed(client: TestClient) -> tuple[int, int]:
    """Legt einen Zugang mit genau einem aktiven FinTS-Konto an (store_pin=False)."""

    with client.app.state.session_factory() as session:  # type: ignore[attr-defined]
        access = create_access(
            session,
            blz=FAKE_BANK_IDENTIFIER,
            login_name=FAKE_USER_ID,
            store_pin=False,
            bank_name="Erfundene Testbank",
        )
        access.bank.fints_url = FAKE_SERVER
        account = Account(
            name="Erfundenes Girokonto",
            iban=FAKE_IBAN_GIRO,
            currency="EUR",
            source="fints",
            bank_access_id=access.id,
            active=True,
        )
        session.add(account)
        session.flush()
        account_id = account.id
        seed_defaults(session)
        session.commit()
        return access.id, account_id


def _wait_status(client: TestClient, job_id: str, statuses: set[str], *, timeout: float = 3.0) -> dict[str, Any]:
    """Wartet, bis der Job einen der Zustaende erreicht (beschraenkte Schleife)."""

    deadline = time.monotonic() + timeout
    body: dict[str, Any] = {}
    while time.monotonic() < deadline:
        body = client.get(f"/api/sync/jobs/{job_id}").json()
        if body["status"] in statuses:
            return body
        time.sleep(0.01)
    raise AssertionError(f"Status {statuses} nicht erreicht, zuletzt: {body!r}")


def test_sync_ereignisse_tragen_ids_ohne_challenge_und_tan(tmp_path: Path) -> None:
    """F-SYN-04, N-SEC-02/03: die drei Sync-Ereignisse tragen nur job_id/bank_access_id (und Status)."""

    app = _make_app(tmp_path, SharedClientFactory(script_tan_text()))
    events: list[Event] = []
    with TestClient(app) as client:
        client.app.state.event_bus.subscribe(events.append)  # type: ignore[attr-defined]
        access_id, account_id = _seed(client)

        start = client.post(f"/api/accounts/{account_id}/sync", json={"pin": PIN_MARKER})
        assert start.status_code == 202, start.text
        job = start.json()
        _wait_status(client, job["job_id"], {"wartet_auf_tan"})

        # Die Challenge liegt am Job, nicht im Ereignis (F-SYN-04).
        job_state = client.get(f"/api/sync/jobs/{job['job_id']}")
        assert job_state.status_code == 200, job_state.text
        assert job_state.json()["challenge"]

        tan_response = client.post(f"/api/sync/jobs/{job['job_id']}/tan", json={"tan": TAN_MARKER})
        assert tan_response.status_code == 200, tan_response.text
        _wait_status(client, job["job_id"], {"erfolgreich"})

    by_type = {event_type: [event for event in events if event.type == event_type] for event_type in SYNC_EVENT_TYPES}

    # Jeder der drei Ereignistypen tritt auf (F-CON-04).
    for event_type, matching in by_type.items():
        assert matching, f"Ereignis {event_type} fehlt: {[event.type for event in events]}"

    for event_type, matching in by_type.items():
        for event in matching:
            ids = dict(event.ids)
            assert set(ids) == EXPECTED_KEYS[event_type], f"{event_type}: unerwartete Schluessel {set(ids)}"
            assert ids["job_id"] == job["job_id"]
            assert ids["bank_access_id"] == job["bank_access_id"] == access_id
            # Kein Challenge-Text, keine TAN, keine PIN im Ereignis (N-SEC-02/03).
            assert "challenge" not in ids
            assert "tan" not in ids
            assert "pin" not in ids
            serialized = repr(event.as_dict())
            assert TAN_MARKER not in serialized
            assert PIN_MARKER not in serialized

    assert by_type["sync.tan_required"][0].get("challenge") is None
