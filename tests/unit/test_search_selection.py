"""Tests der Auswahl-Aufloesung ``GET /api/search/selection`` (T-143).

Referenziert **F-SEL-01** ("Alle" bezieht sich auf die aktuelle Liste bzw. die
Suchtreffer), **F-CON-02** (jeder Eintrag traegt die Version fuer die
optimistische Pruefung der Batch-Aktionen) und **F-DUP-04** (zusammengefuehrte
Buchungen fehlen). Die Auswahl nutzt denselben Filterbaustein wie
``GET /api/search`` (:mod:`finue.services.search`) und liefert damit ueber alle
Seiten dieselbe Treffermenge, dazu Trefferzahl, vorzeichenbehaftete Trefferumme
und ``truncated``; die Eintraege sind auf ``api_max_batch_size`` begrenzt.

Die Laufzeitmessung bei 100.000 Buchungen folgt dem Perf-Muster
(``scripts/perf_data.py``, Marker ``perf``, Budget 500 ms, N-PERF-01) und laeuft
nur ueber ``pytest -m perf`` bzw. ``scripts/validate.py perf``.

Alle Buchungen und Konten sind erfundene Testdaten (D8); es gibt keine echten
Zugangsdaten und keine Bankzugriffe.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from finue.config import Settings
from finue.db.engine import create_db_engine, make_session_factory
from finue.main import create_app
from finue.models.account import Account, AccountGroup
from finue.models.transaction import Transaction
from finue.services.search import (
    SearchPeriod,
    SearchScope,
    build_query,
    run_selection,
)
from finue.services.search_text import build_search_text

_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import perf_data  # noqa: E402  (Import erst nach sys.path-Anpassung)

_sequence = 0


def _next_fingerprint() -> str:
    global _sequence
    _sequence += 1
    return f"{_sequence:064x}"


def _session(client: TestClient):  # type: ignore[no-untyped-def]
    """Oeffnet eine Session auf derselben Datenbank wie die Test-App."""

    return client.app.state.session_factory()


def _add_account(client: TestClient, name: str = "Konto", **overrides: object) -> int:
    """Legt ein Konto an und liefert seine ID (erfundene Testdaten, D8)."""

    fields: dict[str, object] = {"name": name, "currency": "EUR", "source": "datei"}
    fields.update(overrides)
    with _session(client) as session:
        account = Account(**fields)
        session.add(account)
        session.commit()
        return account.id


def _add_group(client: TestClient, name: str = "Gruppe") -> int:
    with _session(client) as session:
        group = AccountGroup(name=name)
        session.add(group)
        session.commit()
        return group.id


def _add_transaction(
    client: TestClient,
    account_id: int,
    *,
    counterparty: str | None = None,
    purpose: str | None = None,
    note: str | None = None,
    counterparty_iban: str | None = None,
    external_ref: str | None = None,
    booking_date: date | None = None,
    **overrides: object,
) -> int:
    """Legt eine Testbuchung mit gefuellter Suchspalte an (F-SUC-01)."""

    fields: dict[str, object] = {
        "account_id": account_id,
        "booking_date": booking_date or date.today(),
        "amount_cents": -1000,
        "currency": "EUR",
        "origin": "csv",
        "status": "gebucht",
        "counterparty": counterparty,
        "purpose": purpose,
        "note": note,
        "counterparty_iban": counterparty_iban,
        "external_ref": external_ref,
        "fingerprint": _next_fingerprint(),
        "occurrence_index": 1,
    }
    fields.update(overrides)
    fields["search_text"] = build_search_text(
        counterparty=counterparty,
        purpose=purpose,
        note=note,
        counterparty_iban=counterparty_iban,
        external_ref=external_ref,
    )
    with _session(client) as session:
        transaction = Transaction(**fields)
        session.add(transaction)
        session.commit()
        return transaction.id


def _all_search_ids(client: TestClient, params: dict[str, object], *, page_size: int = 2) -> list[int]:
    """Sammelt die IDs aller Seiten von ``GET /api/search`` (F-SUC-01)."""

    ids: list[int] = []
    cursor: str | None = None
    while True:
        query = dict(params)
        query["limit"] = page_size
        if cursor is not None:
            query["cursor"] = cursor
        body = client.get("/api/search", params=query).json()
        ids.extend(item["id"] for item in body["items"])
        cursor = body["next_cursor"]
        if cursor is None:
            return ids


# ------------------------------------------------------------------ Treffermenge


def test_gleiche_treffermenge_wie_suche_ueber_alle_seiten(client: TestClient) -> None:
    """F-SEL-01: Die Auswahl liefert ueber alle Seiten dieselbe Treffermenge wie die Suche."""

    account_id = _add_account(client)
    for day in range(5):
        _add_transaction(client, account_id, counterparty="Treffer", booking_date=date.today())
        _add_transaction(client, account_id, counterparty="Andere", booking_date=date.today())

    params = {"q": "treffer", "period": "all"}
    selection = client.get("/api/search/selection", params=params).json()
    search_ids = _all_search_ids(client, params)

    assert {item["id"] for item in selection["items"]} == set(search_ids)
    assert selection["total_count"] == len(search_ids) == 5


def test_auswahl_eintraege_tragen_id_version_betrag_waehrung_status(client: TestClient) -> None:
    """F-CON-02: Jeder Auswahl-Eintrag traegt ID, Version, Betrag, Waehrung und Status."""

    account_id = _add_account(client)
    transaction_id = _add_transaction(client, account_id, counterparty="Treffer", amount_cents=-4883)

    selection = client.get("/api/search/selection", params={"q": "treffer"}).json()
    assert len(selection["items"]) == 1
    entry = selection["items"][0]
    assert entry == {
        "id": transaction_id,
        "version": 1,
        "amount_cents": -4883,
        "currency": "EUR",
        "status": "gebucht",
    }


def test_summe_ueber_die_gesamte_menge(client: TestClient) -> None:
    """F-SEL-01: ``total_cents`` ist die vorzeichenbehaftete Summe der gesamten Menge."""

    account_id = _add_account(client)
    _add_transaction(client, account_id, counterparty="Treffer", amount_cents=-4883)
    _add_transaction(client, account_id, counterparty="Treffer", amount_cents=1000)

    selection = client.get("/api/search/selection", params={"q": "treffer"}).json()
    assert selection["total_count"] == 2
    assert selection["total_cents"] == -3883
    assert sum(entry["amount_cents"] for entry in selection["items"]) == -3883


def test_zusammengefuehrte_buchung_fehlt(client: TestClient) -> None:
    """F-DUP-04: ``merged``-Buchungen sind nicht Teil der Auswahl."""

    account_id = _add_account(client)
    _add_transaction(client, account_id, counterparty="Treffer")
    _add_transaction(client, account_id, counterparty="Treffer", merged=True)

    selection = client.get("/api/search/selection", params={"q": "treffer"}).json()
    assert selection["total_count"] == 1
    assert selection["truncated"] is False


# ------------------------------------------------------------------ Grenze/truncated


@pytest.fixture
def small_batch_client(tmp_path: Path) -> Iterator[TestClient]:
    """Test-App mit kleiner Batch-Grenze, um ``truncated`` zu pruefen (F-CON-03)."""

    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'api.db').as_posix()}",
        data_dir=tmp_path,
        api_max_batch_size=3,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        yield client


def test_grenze_und_truncated(small_batch_client: TestClient) -> None:
    """F-SEL-01: Die Auswahl ist auf ``api_max_batch_size`` begrenzt, ``truncated`` meldet den Rest."""

    account_id = _add_account(small_batch_client)
    for _ in range(5):
        _add_transaction(small_batch_client, account_id, counterparty="Treffer")

    selection = small_batch_client.get("/api/search/selection", params={"q": "treffer"}).json()
    assert len(selection["items"]) == 3
    assert selection["total_count"] == 5
    assert selection["truncated"] is True


def test_untergrenze_ohne_truncated(small_batch_client: TestClient) -> None:
    """F-SEL-01: Bei weniger Treffern als der Grenze ist ``truncated`` ``False``."""

    account_id = _add_account(small_batch_client)
    _add_transaction(small_batch_client, account_id, counterparty="Treffer")

    selection = small_batch_client.get("/api/search/selection", params={"q": "treffer"}).json()
    assert len(selection["items"]) == 1
    assert selection["total_count"] == 1
    assert selection["truncated"] is False


def test_limit_verkleinert_die_grenze(small_batch_client: TestClient) -> None:
    """F-SEL-01: Ein kleineres ``limit`` kuerzt die Lieferung, ``truncated`` bleibt ``True``."""

    account_id = _add_account(small_batch_client)
    for _ in range(5):
        _add_transaction(small_batch_client, account_id, counterparty="Treffer")

    selection = small_batch_client.get("/api/search/selection", params={"q": "treffer", "limit": 2}).json()
    assert len(selection["items"]) == 2
    assert selection["total_count"] == 5
    assert selection["truncated"] is True


def test_limit_ueber_grenze_wird_gekappt(small_batch_client: TestClient) -> None:
    """F-CON-03: Ein ``limit`` ueber ``api_max_batch_size`` wird auf die Grenze gekappt."""

    account_id = _add_account(small_batch_client)
    for _ in range(5):
        _add_transaction(small_batch_client, account_id, counterparty="Treffer")

    selection = small_batch_client.get("/api/search/selection", params={"q": "treffer", "limit": 999}).json()
    assert len(selection["items"]) == 3
    assert selection["total_count"] == 5
    assert selection["truncated"] is True


# ------------------------------------------------------------------ Bereich (F-SUC-03)


def test_bereich_konto(client: TestClient) -> None:
    """F-SUC-03: ``scope=account`` beschraenkt die Auswahl auf ein Konto."""

    first = _add_account(client, "Erstes")
    second = _add_account(client, "Zweites")
    _add_transaction(client, first, counterparty="Treffer")
    _add_transaction(client, second, counterparty="Treffer")

    params = {"q": "treffer", "scope": "account", "account_id": first}
    expected = client.get("/api/search", params=params).json()
    body = client.get("/api/search/selection", params=params).json()
    assert {item["id"] for item in body["items"]} == {item["id"] for item in expected["items"]}
    assert body["total_count"] == 1


def test_bereich_gruppe(client: TestClient) -> None:
    """F-SUC-03: ``scope=group`` beschraenkt die Auswahl auf die Gruppenmitglieder."""

    group_id = _add_group(client, "Haushalt")
    member = _add_account(client, "Mitglied", group_id=group_id)
    other = _add_account(client, "Anderes")
    _add_transaction(client, member, counterparty="Treffer")
    _add_transaction(client, other, counterparty="Treffer")

    params = {"q": "treffer", "scope": "group", "group_id": group_id}
    expected = client.get("/api/search", params=params).json()
    body = client.get("/api/search/selection", params=params).json()
    assert {item["id"] for item in body["items"]} == {item["id"] for item in expected["items"]}
    assert body["total_count"] == 1


def test_bereich_alle_laesst_archivierte_aus(client: TestClient) -> None:
    """F-SUC-03: ``scope=all`` zaehlt nur aktive Konten."""

    active = _add_account(client, "Aktiv")
    archived = _add_account(client, "Archiv", active=False)
    _add_transaction(client, active, counterparty="Treffer")
    _add_transaction(client, archived, counterparty="Treffer")

    body = client.get("/api/search/selection", params={"q": "treffer"}).json()
    assert body["total_count"] == 1


# ------------------------------------------------------------------ 422


def test_bereich_konto_ohne_id_ist_422(client: TestClient) -> None:
    """F-SUC-03: ``scope=account`` ohne ``account_id`` liefert deutschen 422-Fehler."""

    response = client.get("/api/search/selection", params={"scope": "account"})

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert "account_id" in response.json()["message"]


def test_custom_ohne_grenzen_ist_422(client: TestClient) -> None:
    """F-SUC-04: ``period=custom`` ohne Von/Bis wird abgelehnt."""

    response = client.get("/api/search/selection", params={"period": "custom"})

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


# ------------------------------------------------------------------ Laufzeit (N-PERF-01)


@pytest.fixture(scope="module")
def perf_selection_db(tmp_path_factory: pytest.TempPathFactory) -> perf_data.PerfInfo:
    """Erzeugt den Performance-Bestand einmal je Testlauf (nur mit Marker ``perf``)."""

    db_path = tmp_path_factory.mktemp("selection-perf") / "perf.db"
    return perf_data.generate_perf_database("sqlite:///" + db_path.as_posix())


@pytest.fixture(scope="module")
def perf_selection_session(perf_selection_db: perf_data.PerfInfo) -> Iterator[Session]:
    """Lese-Session auf den Performance-Bestand (warme Verbindung)."""

    engine = create_db_engine(perf_selection_db.db_url)
    session = make_session_factory(engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.mark.perf
def test_auswahl_laufzeit_bei_100_000_buchungen(
    perf_selection_db: perf_data.PerfInfo,
    perf_selection_session: Session,
) -> None:
    """N-PERF-01: Auswahl-Aufloesung ueber alle Konten unter 500 ms bei 100.000 Buchungen."""

    query = build_query(
        today=perf_selection_db.reference_day,
        scope=SearchScope.ALL,
        search=perf_data.SEARCH_ONE_TERM,
        period=SearchPeriod.DAYS_365,
    )
    measurement = perf_data.measure_ms(
        "auswahl_1_begriff",
        lambda: run_selection(perf_selection_session, query, limit=1000),
    )
    print("PERF", perf_data.format_measurement(measurement), flush=True)
    perf_data.append_report(measurement)
    assert measurement.within_budget(perf_data.BUDGET_MS), (
        f"auswahl_1_begriff: Median {measurement.median_ms:.1f} ms "
        f">= Budget {perf_data.BUDGET_MS:.0f} ms (Maximum {measurement.max_ms:.1f} ms)"
    )
