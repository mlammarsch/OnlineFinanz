"""Tests der Statusseite und der Fehlerquittierung (T-165).

Referenzierte Anforderungen:

- F-UI-08: Statusseite mit letztem Sync je Bankzugang, offenen Fehlern und
  aktiven Sitzungen; Fehlschlaege sind erst nach Quittierung erledigt.
- F-SYN-07: Letzter Status je Lauf samt Fehlercode und Klartext.
- F-CON-06: Aktive Sitzungen mit Geraet/Browser und letztem Zugriff.
- F-CON-01: Quittierung ist Setz-Semantik (idempotent, kein Umschalten).
- N-SEC-02: Keine PIN, TAN, Schluessel, Tokens oder Dialogdaten in Antwort,
  Sitzungs- oder Fehlerfeldern; der Anzeigename ist der Bankname.
- SPEC F-MCP-11: Die offene Fehlerliste ist per ``limit`` begrenzt.
- F-CON-04: ``status.changed`` bei neuem Fehllauf und bei Quittierung.

Alle Zugangsdaten sind erfunden (D8): Es gibt keine echten PINs, TANs oder
Kontodaten, nur offensichtliche Testmuster.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from finue.config import Settings
from finue.main import create_app
from finue.models.account import Account
from finue.models.bank import Bank, BankAccess
from finue.models.import_run import ImportRun, ImportRunError
from finue.models.security import UserSession
from finue.services.bank_access import create_access
from finue.services.bank_error_defaults import seed_defaults

# Fake-Client der FinTS-Schicht (D8): kein echter Bankzugriff, keine Secrets.
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "fints_fake.py"
_SPEC = importlib.util.spec_from_file_location("fints_fake_status_api", _FIXTURE)
if _SPEC is None or _SPEC.loader is None:  # pragma: no cover - Ladefehler der Umgebung
    raise RuntimeError("fints_fake.py konnte nicht geladen werden")
fints_fake = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = fints_fake
_SPEC.loader.exec_module(fints_fake)

FakeClient = fints_fake.FakeFinTS3PinTanClient
FakeScript = fints_fake.FakeScript
FakeBankError = fints_fake.FakeBankError
FinTSClientError = fints_fake.FinTSClientError
fake_accounts = fints_fake.fake_accounts
fake_balance = fints_fake.fake_balance
FAKE_PIN = fints_fake.FAKE_PIN
FAKE_PRODUCT_ID = fints_fake.FAKE_PRODUCT_ID
FAKE_USER_ID = fints_fake.FAKE_USER_ID
FAKE_BANK_IDENTIFIER = fints_fake.FAKE_BANK_IDENTIFIER
FAKE_SERVER = fints_fake.FAKE_SERVER
FAKE_IBAN_GIRO = fints_fake.FAKE_IBAN_GIRO
FAKE_IBAN_CARD = fints_fake.FAKE_IBAN_CARD

UTC = timezone.utc

# Offensichtliche, erfundene Testmuster (keine echten Geheimnisse, N-SEC-02).
LEAK_LOGIN = "GEHEIM-LOGIN-4711"
LEAK_PIN = b"GEHEIM-PIN-CHIFFRE-0001"
LEAK_TOKEN_HASH = "fake-session-token-hash-not-a-secret-000000"


def _session(client: TestClient) -> Any:
    """Oeffnet eine Session auf derselben Datenbank wie die Test-App."""

    return client.app.state.session_factory()


def _seed_access(
    client: TestClient,
    *,
    accounts: int = 2,
    login_name: str = LEAK_LOGIN,
) -> tuple[int, list[int]]:
    """Legt einen Bankzugang mit aktiven FinTS-Konten an (F-SYN-01)."""

    with _session(client) as session:
        bank = Bank(blz="50010517", name="Erfundene Testbank")
        session.add(bank)
        session.flush()
        access = BankAccess(
            bank_id=bank.id,
            login_name=login_name,
            pin_encrypted=LEAK_PIN,
            store_pin=False,
        )
        session.add(access)
        session.flush()
        account_ids: list[int] = []
        for index in range(accounts):
            account = Account(
                name=f"Erfundenes Konto {index + 1}",
                currency="EUR",
                source="fints",
                bank_access_id=access.id,
                active=True,
            )
            session.add(account)
            session.flush()
            account_ids.append(account.id)
        session.commit()
        return access.id, account_ids


def _add_run(
    client: TestClient,
    account_id: int,
    *,
    status: str = "fehler",
    kind: str = "sync",
    message: str = "Sync fehlgeschlagen.",
    code: str = "9800",
    acknowledged: bool = False,
    minutes_ago: int = 0,
) -> int:
    """Legt einen Import-Lauf direkt an (kein echter Sync, D8)."""

    now = datetime.now(UTC)
    with _session(client) as session:
        run = ImportRun(
            account_id=account_id,
            kind=kind,
            status=status,
            message=message,
            failed_count=0 if status == "erfolgreich" else 1,
        )
        run.started_at = now - timedelta(minutes=minutes_ago)
        run.finished_at = now - timedelta(minutes=minutes_ago)
        if acknowledged:
            run.acknowledged_at = now
        if status in {"fehler", "teilweise"}:
            run.errors.append(ImportRunError(row_no=None, code=code, message=message))
        session.add(run)
        session.commit()
        return run.id


def _add_user_session(client: TestClient) -> int:
    """Legt eine aktive Sitzung direkt an (Anlage folgt N-SEC-04/M10)."""

    now = datetime.now(UTC)
    with _session(client) as session:
        row = UserSession(
            token_hash=LEAK_TOKEN_HASH,
            expires_at=now + timedelta(hours=12),
            user_agent="Mozilla/5.0 (Windows NT 10.0; rv:121.0) Gecko/20100101 Firefox/121.0",
        )
        session.add(row)
        session.commit()
        return row.id


def _bad_own_json() -> bytes:
    """Eigenes JSON-Dokument, dessen einzige Buchung ungueltig ist (F-IMP-04)."""

    return json.dumps(
        {
            "format": "finanzuebersicht",
            "version": 1,
            "created_at": "2026-11-26T10:41:13Z",
            "filter": {
                "scope": "account",
                "account_ids": [1],
                "group_ids": None,
                "transaction_ids": None,
                "search": None,
                "checked": None,
                "reconciled": None,
                "with_note": None,
            },
            "period": {"start": "2026-01-01", "end": "2026-11-25"},
            "accounts": [
                {"id": 1, "name": "Testkonto", "iban": None, "currency": "EUR", "account_type": "giro"},
            ],
            "transactions": [{}],
        }
    ).encode("utf-8")


# ------------------------------------------------------------------ Aggregation


def test_status_aggregiert_letzten_sync_je_zugang(client: TestClient) -> None:
    """F-UI-08/F-SYN-07: letzter Sync je Zugang samt Status und Fehlercode."""

    access_id, account_ids = _seed_access(client)
    run_id = _add_run(client, account_ids[0], status="fehler", code="9800", message="Wiederholbar.")
    _add_user_session(client)

    body = client.get("/api/status").json()

    assert body["bank_accesses"] == [
        {
            "id": access_id,
            "name": "Erfundene Testbank",
            "bank": "Erfundene Testbank",
            "last_sync_at": body["bank_accesses"][0]["last_sync_at"],
            "last_status": "fehler",
            "error_code": "9800",
            "message": "Wiederholbar.",
        }
    ]
    assert body["bank_accesses"][0]["last_sync_at"] is not None
    assert [item["run_id"] for item in body["open_errors"]] == [run_id]
    assert body["unacknowledged_count"] == 1
    assert len(body["sessions"]) == 1
    assert body["sessions"][0]["device"] == "Firefox auf Windows"
    assert body["sessions"][0]["current"] is False


def test_nur_offene_fehler_zaehlen(client: TestClient) -> None:
    """F-UI-08: nur fehler/teilweise ohne Quittierung sind offene Fehler."""

    _access_id, account_ids = _seed_access(client)
    account_id = account_ids[0]
    erfolg = _add_run(client, account_id, status="erfolgreich", minutes_ago=5)
    offen = _add_run(client, account_id, status="fehler", minutes_ago=4)
    quittiert = _add_run(client, account_id, status="fehler", minutes_ago=3, acknowledged=True)
    teilweise = _add_run(client, account_id, status="teilweise", kind="csv", minutes_ago=2)
    abgebrochen = _add_run(client, account_id, status="abgebrochen", minutes_ago=1)

    body = client.get("/api/status").json()

    open_ids = {item["run_id"] for item in body["open_errors"]}
    assert open_ids == {offen, teilweise}
    assert body["unacknowledged_count"] == 2
    for run_id in (erfolg, quittiert, abgebrochen):
        assert run_id not in open_ids


def test_offene_fehler_juengste_zuerst(client: TestClient) -> None:
    """F-UI-08: offene Fehler stehen jüngste zuerst."""

    _access_id, account_ids = _seed_access(client)
    account_id = account_ids[0]
    alt = _add_run(client, account_id, status="fehler", minutes_ago=10)
    neu = _add_run(client, account_id, status="fehler", minutes_ago=1)

    open_ids = [item["run_id"] for item in client.get("/api/status").json()["open_errors"]]

    assert open_ids == [neu, alt]


def test_limit_begrenzt_liste_nicht_den_zaehler(client: TestClient) -> None:
    """SPEC F-MCP-11: limit begrenzt die Liste, nicht unacknowledged_count."""

    _access_id, account_ids = _seed_access(client)
    for index in range(3):
        _add_run(client, account_ids[0], status="fehler", minutes_ago=index)

    body = client.get("/api/status?limit=1").json()

    assert len(body["open_errors"]) == 1
    assert body["unacknowledged_count"] == 3


@pytest.mark.parametrize("query", ["limit=0", "limit=201", "limit=abc"])
def test_ungueltige_listenparameter_sind_422(client: TestClient, query: str) -> None:
    """SPEC F-MCP-11/F-CON-02: ungueltige Listenparameter liefern 422."""

    response = client.get(f"/api/status?{query}")

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


# --------------------------------------------------------------- Quittierung


def test_quittierung_einzel_idempotent_ohne_409(client: TestClient) -> None:
    """F-UI-08/F-CON-01: Quittieren ist Setz-Semantik, idempotent, kein 409."""

    _access_id, account_ids = _seed_access(client)
    run_id = _add_run(client, account_ids[0], status="fehler")

    erste = client.post(f"/api/status/errors/{run_id}/acknowledge")
    assert erste.status_code == 200, erste.text
    erste_body = erste.json()
    assert erste_body["run_id"] == run_id
    assert erste_body["already_acknowledged"] is False
    assert erste_body["acknowledged_at"] is not None

    zweite = client.post(f"/api/status/errors/{run_id}/acknowledge")
    assert zweite.status_code == 200
    assert zweite.json()["already_acknowledged"] is True
    assert zweite.json()["acknowledged_at"] == erste_body["acknowledged_at"]

    assert client.get("/api/status").json()["unacknowledged_count"] == 0


def test_quittierung_unbekannt_oder_kein_fehler_ist_404(client: TestClient) -> None:
    """F-UI-08: nur offene Fehler sind quittierbar, sonst 404."""

    _access_id, account_ids = _seed_access(client)
    erfolg = _add_run(client, account_ids[0], status="erfolgreich")

    assert client.post("/api/status/errors/999999/acknowledge").status_code == 404
    assert client.post(f"/api/status/errors/{erfolg}/acknowledge").status_code == 404


def test_quittierung_alle_idempotent(client: TestClient) -> None:
    """F-UI-08/F-CON-01: Sammelquittierung setzt alle offenen Fehler, idempotent."""

    _access_id, account_ids = _seed_access(client)
    _add_run(client, account_ids[0], status="fehler", minutes_ago=2)
    _add_run(client, account_ids[0], status="teilweise", kind="csv", minutes_ago=1)
    _add_run(client, account_ids[1], status="erfolgreich", minutes_ago=1)

    erste = client.post("/api/status/errors/acknowledge-all")
    assert erste.status_code == 200, erste.text
    assert erste.json() == {"acknowledged": 2, "unacknowledged_count": 0}

    zweite = client.post("/api/status/errors/acknowledge-all")
    assert zweite.json() == {"acknowledged": 0, "unacknowledged_count": 0}
    assert client.get("/api/status").json()["open_errors"] == []


# ------------------------------------------------------------------- Ereignisse


def test_quittierung_meldet_status_changed(client: TestClient) -> None:
    """F-CON-04/F-UI-08: eine tatsaechliche Quittierung meldet status.changed."""

    events: list[str] = []
    client.app.state.services.event_bus.subscribe(lambda event: events.append(event.type))
    _access_id, account_ids = _seed_access(client)
    run_id = _add_run(client, account_ids[0], status="fehler")

    client.post(f"/api/status/errors/{run_id}/acknowledge")
    assert events.count("status.changed") == 1

    client.post(f"/api/status/errors/{run_id}/acknowledge")
    assert events.count("status.changed") == 1, "wiederholte Quittierung meldet nichts"


def test_neuer_fehllauf_meldet_status_changed(client: TestClient) -> None:
    """F-CON-04/F-UI-08: ein neuer Fehllauf meldet status.changed.

    Ein Datei-Import, dessen einzige Zeile fehlerhaft ist, protokolliert einen
    Lauf mit Status ``fehler``; die Statusanzeige zieht darueber ohne Neuladen
    nach.
    """

    events: list[str] = []
    client.app.state.services.event_bus.subscribe(lambda event: events.append(event.type))
    account_id = client.post("/api/accounts", json={"name": "Ziel", "currency": "EUR"}).json()["id"]

    detect = client.post("/api/import/detect", content=_bad_own_json()).json()
    execute = client.post(
        "/api/import/execute",
        json={"token": detect["token"], "account_id": account_id, "kind": detect["kind"]},
    )

    assert execute.status_code == 200, execute.text
    assert execute.json()["status"] == "fehler"
    assert "status.changed" in events


# ------------------------------------------------------------------ Leckage


def test_keine_geheimnisse_in_antwort_log_und_sitzungen(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """N-SEC-02: PIN, Zugangskennung und Sitzungshash verlassen das Backend nie."""

    caplog.set_level("DEBUG")
    _access_id, account_ids = _seed_access(client)
    run_id = _add_run(client, account_ids[0], status="fehler")
    _add_user_session(client)

    antwort = client.get("/api/status")
    assert LEAK_LOGIN not in antwort.text
    assert LEAK_TOKEN_HASH not in antwort.text
    assert LEAK_PIN.decode() not in antwort.text
    body = antwort.json()
    for bank_access in body["bank_accesses"]:
        for forbidden in ("login_name", "pin", "pin_encrypted", "challenge", "tan"):
            assert forbidden not in bank_access
    for session in body["sessions"]:
        assert "token_hash" not in session

    quittung = client.post(f"/api/status/errors/{run_id}/acknowledge")
    assert LEAK_LOGIN not in quittung.text
    assert LEAK_TOKEN_HASH not in quittung.text
    assert LEAK_TOKEN_HASH not in caplog.text
    assert LEAK_LOGIN not in caplog.text


def test_endpunkt_haengt_an_der_auth_naht(tmp_path: Path) -> None:
    """N-SEC-04: mit aktivierter Anmeldung liefern die Statusrouten 401."""

    url = f"sqlite:///{(tmp_path / 'status_auth.db').as_posix()}"
    app = create_app(Settings(database_url=url, data_dir=tmp_path, auth_required=True))
    with TestClient(app) as client:
        assert client.get("/api/status").status_code == 401
        assert client.post("/api/status/errors/1/acknowledge").status_code == 401
        assert client.post("/api/status/errors/acknowledge-all").status_code == 401


# ------------------------------------------ Sync-Runner: status.changed (F-CON-04)


class _SharedClientFactory:
    """Liefert fuer alle Dialoge eines Laufs denselben Fake-Client (D8)."""

    def __init__(self, script: Any) -> None:
        self._script = script
        self._client: Any | None = None

    def __call__(self, **kwargs: Any) -> Any:
        if self._client is None:
            self._client = FakeClient(script=self._script, **kwargs)
        return self._client


def _make_sync_app(tmp_path: Path, script: Any) -> FastAPI:
    """App mit Fake-Client fuer einen echten Sync-Lauf (kein Bankzugriff, D8)."""

    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / 'status_sync.db').as_posix()}",
        data_dir=tmp_path,
        fints_product_id=FAKE_PRODUCT_ID,
    )
    return create_app(settings, sync_client_factory=_SharedClientFactory(script))


def _seed_sync_access(client: TestClient) -> int:
    """Legt einen Zugang mit zwei aktiven FinTS-Konten an (store_pin=False)."""

    with _session(client) as session:
        access = create_access(
            session,
            blz=FAKE_BANK_IDENTIFIER,
            login_name=FAKE_USER_ID,
            store_pin=False,
            bank_name="Erfundene Testbank",
        )
        access.bank.fints_url = FAKE_SERVER
        for name, iban in (("Giro", FAKE_IBAN_GIRO), ("Kreditkarte", FAKE_IBAN_CARD)):
            session.add(
                Account(
                    name=f"Erfundenes {name}konto",
                    iban=iban,
                    currency="EUR",
                    source="fints",
                    bank_access_id=access.id,
                    active=True,
                )
            )
        seed_defaults(session)
        session.commit()
        return access.id


def _sync_script(*balance_outcomes: Any) -> Any:
    """Skript mit zwei Konten und den uebergebenen Saldo-Ergebnissen (D8)."""

    return FakeScript(name="status_sync", accounts=fake_accounts(), balance=tuple(balance_outcomes))


def _start_sync(client: TestClient, access_id: int) -> dict[str, Any]:
    response = client.post("/api/sync", json={"bank_access_id": access_id, "pin": FAKE_PIN})
    assert response.status_code == 202, response.text
    job: dict[str, Any] = response.json()["jobs"][0]
    return job


def _wait_terminal(client: TestClient, job_id: str, *, timeout: float = 5.0) -> str:
    """Wartet, bis der Job einen Endzustand erreicht, und liefert den Status."""

    deadline = time.monotonic() + timeout
    status = "laeuft"
    while time.monotonic() < deadline:
        status = client.get(f"/api/sync/jobs/{job_id}").json()["status"]
        if status in {"erfolgreich", "teilweise", "fehler", "abgebrochen", "zeitueberschreitung"}:
            return status
        time.sleep(0.01)
    raise AssertionError(f"Sync-Job erreichte keinen Endzustand, zuletzt: {status!r}")


def _wait_event(events: list[str], event_type: str, *, timeout: float = 3.0) -> bool:
    """Wartet begrenzt auf ein Ereignis (der Runner meldet nach dem Status)."""

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if event_type in events:
            return True
        time.sleep(0.01)
    return False


@pytest.mark.parametrize(
    ("name", "outcomes", "expected"),
    [
        (
            "fehler",
            (
                FakeBankError(FinTSClientError, "9000", "9000: Erfundener Bankfehler (Testfall)"),
                FakeBankError(FinTSClientError, "9000", "9000: Erfundener Bankfehler (Testfall)"),
            ),
            "fehler",
        ),
        (
            "teilweise",
            (
                fake_balance("10,00"),
                FakeBankError(FinTSClientError, "9000", "9000: Erfundener Bankfehler (Testfall)"),
            ),
            "teilweise",
        ),
    ],
)
def test_sync_fehlauf_meldet_status_changed(
    tmp_path: Path,
    name: str,
    outcomes: tuple[Any, ...],
    expected: str,
) -> None:
    """F-CON-04/F-UI-08: ein Sync-Fehllauf (fehler/teilweise) meldet status.changed.

    Ein Konto scheitert am Bankfehler 9000 (nicht wiederholbar); der Runner
    protokolliert ``fehler`` bzw. bei einem erfolgreichen zweiten Konto
    ``teilweise``. Genau dann meldet er ``status.changed``.
    """

    app = _make_sync_app(tmp_path, _sync_script(*outcomes))
    with TestClient(app) as client:
        events: list[str] = []
        client.app.state.services.event_bus.subscribe(lambda event: events.append(event.type))
        access_id = _seed_sync_access(client)

        job = _start_sync(client, access_id)

        assert _wait_terminal(client, job["job_id"]) == expected
        assert _wait_event(events, "status.changed"), f"status.changed fehlt fuer {name}: {events}"


def test_sync_erfolg_meldet_kein_status_changed(tmp_path: Path) -> None:
    """F-CON-04/F-UI-08: ein erfolgreicher Sync meldet kein status.changed."""

    app = _make_sync_app(tmp_path, _sync_script(fake_balance("10,00"), fake_balance("20,00")))
    with TestClient(app) as client:
        events: list[str] = []
        client.app.state.services.event_bus.subscribe(lambda event: events.append(event.type))
        access_id = _seed_sync_access(client)

        job = _start_sync(client, access_id)

        assert _wait_terminal(client, job["job_id"]) == "erfolgreich"
        # Kurze Nachfrist: der Runner meldet erst nach dem Statuswechsel.
        time.sleep(0.1)
        assert "status.changed" not in events, events
