"""Tests fuer die Auftrags-Vorschau der naechsten 30/60/90 Tage (F-AUF-01/02).

Abgedeckt:

- F-AUF-01: Ausfuehrungen im Zeitraum ``heute..heute+horizon_days`` (30, 60, 90
  Tage) werden gezaehlt und ihre Betraege in ganzen Cent summiert. Ein Termin-
  oder Dauerauftrag ist eine ausgehende Zahlung, die Summe ist daher negativ und
  der erwartete Saldo ist der aktuelle Saldo plus diese Summe (Mockup 1:
  ``(- 3.639,00 €) - 2.868,11 €``).
- F-AUF-01: Monatsende (31.), Schaltjahr (29. Februar), befristeter Auftrag
  (``last_execution``) und Terminauftrag ausserhalb des Zeitraums.
- F-AUF-02: Die Zeilen sind nach naechster Ausfuehrung sortiert; Auftraege ohne
  naechste Ausfuehrung stehen am Ende (portable NULL-Sortierung).
- F-AUF-05: Ohne Auftraege (``unavailable``) oder bei Datei-Konten (``none``)
  gibt es keine Vorschau.
- F-AUF-01: Ein Zeitraum ausserhalb 30/60/90 ist ein Eingabefehler (422).

Es werden ausschliesslich erfundene Testdaten verwendet (D8). Das Bezugsdatum
"heute" wird ueber die injizierbare Uhr fest auf ``TODAY`` gesetzt (N-OPS-06,
Europe/Berlin), damit die Termine deterministisch sind - der Test haengt nicht am
echten Kalendertag.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime, time, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.dialects import mysql, sqlite
from sqlalchemy.orm import Session

from finue.config import Settings
from finue.main import create_app
from finue.models.account import Account
from finue.models.standing_order import StandingOrder
from finue.services.fints_types import FetchedStandingOrder
from finue.services.standing_orders import (
    OrdersProjection,
    _orders_select,
    execution_dates,
    get_orders_state,
    project_orders,
    replace_standing_orders,
)
from finue.timeutil import utc_now

UTC = timezone.utc

#: Festes Bezugsdatum aller Tests (N-OPS-06, Europe/Berlin).
TODAY = date(2026, 1, 15)


def _clock(day: date = TODAY) -> Callable[[], datetime]:
    """Feste Uhr: 09:00 UTC ist in Europe/Berlin derselbe Kalendertag."""

    return lambda: datetime.combine(day, time(9, 0), tzinfo=UTC)


@contextmanager
def _client(tmp_path: Path, day: date = TODAY) -> Iterator[TestClient]:
    """TestClient mit fester Uhr und temporaerer SQLite-Datenbank (N-DB-04)."""

    url = f"sqlite:///{(tmp_path / 'api.db').as_posix()}"
    app = create_app(Settings(database_url=url, data_dir=tmp_path), clock=_clock(day))
    with TestClient(app) as client:
        yield client


def _order(
    *,
    kind: str = "dauerauftrag",
    interval: str | None = None,
    amount_cents: int | None = None,
    next_execution: date | None = None,
    first_execution: date | None = None,
    last_execution: date | None = None,
) -> StandingOrder:
    """Baut einen (nicht persistierten) Auftrag fuer die Service-Tests (D8)."""

    return StandingOrder(
        account_id=1,
        kind=kind,
        interval=interval,
        amount_cents=amount_cents,
        next_execution=next_execution,
        first_execution=first_execution,
        last_execution=last_execution,
        last_seen_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _fints_account(client: TestClient, *, balance_cents: int | None = None) -> int:
    """Legt ein FinTS-Konto direkt an (kein Bankzugriff, D8)."""

    factory: Callable[[], Session] = client.app.state.session_factory
    with factory() as session:
        account = Account(name="Erfundene Bank", currency="EUR", source="fints", balance_cents=balance_cents)
        session.add(account)
        session.commit()
        account_id: int = account.id
    return account_id


def _store_orders(client: TestClient, account_id: int, orders: tuple[FetchedStandingOrder, ...]) -> None:
    """Setzt den Auftragsbestand in einem Aufruf (F-AUF-04: ersetzt komplett)."""

    factory: Callable[[], Session] = client.app.state.session_factory
    with factory() as session:
        replace_standing_orders(session, account_id, orders, utc_now())
        session.commit()


def _store_order(client: TestClient, account_id: int, order: FetchedStandingOrder) -> None:
    """Setzt einen einzelnen Auftrag (F-AUF-04)."""

    _store_orders(client, account_id, (order,))


# --------------------------------------------------------- Service: Termine/Summe


def test_monatsende_klemmt_auf_den_monatsletzten_f_auf_01() -> None:
    """F-AUF-01: ein Auftrag zum Monatsende bleibt am Monatsletzten (31.)."""

    order = _order(interval="monatlich", amount_cents=10000, next_execution=date(2026, 1, 31))

    dates = execution_dates(order, date(2026, 1, 31), date(2026, 5, 1))

    assert dates == (
        date(2026, 1, 31),
        date(2026, 2, 28),
        date(2026, 3, 31),
        date(2026, 4, 30),
    )
    projection = project_orders([order], balance_cents=5000, horizon_days=90, today=date(2026, 1, 31))
    assert projection.count == 4
    assert projection.sum_cents == -40000
    assert projection.expected_balance_cents == -35000


def test_schaltjahr_29_februar_f_auf_01() -> None:
    """F-AUF-01: der 29. Februar existiert nur im Schaltjahr."""

    leap = _order(interval="monatlich", amount_cents=1000, next_execution=date(2024, 1, 31))
    assert execution_dates(leap, date(2024, 1, 31), date(2024, 3, 31)) == (
        date(2024, 1, 31),
        date(2024, 2, 29),
        date(2024, 3, 31),
    )

    normal = _order(interval="monatlich", amount_cents=1000, next_execution=date(2026, 1, 31))
    assert execution_dates(normal, date(2026, 1, 31), date(2026, 3, 31)) == (
        date(2026, 1, 31),
        date(2026, 2, 28),
        date(2026, 3, 31),
    )


def test_befristeter_auftrag_endet_im_zeitraum_f_auf_01() -> None:
    """F-AUF-01: ``last_execution`` begrenzt die Ausfuehrungen (befristet)."""

    order = _order(
        interval="monatlich",
        amount_cents=2500,
        next_execution=date(2026, 1, 15),
        first_execution=date(2026, 1, 15),
        last_execution=date(2026, 2, 15),
    )

    projection = project_orders([order], balance_cents=0, horizon_days=90, today=date(2026, 1, 1))

    # Ohne Befristung waeren es 15.01., 15.02. und 15.03.
    assert projection.count == 2
    assert projection.sum_cents == -5000
    assert projection.expected_balance_cents == -5000


def test_terminauftrag_ausserhalb_zaehlt_nicht_f_auf_01() -> None:
    """F-AUF-01: ein Terminauftrag ausserhalb des Zeitraums zaehlt nicht."""

    outside = _order(kind="terminauftrag", amount_cents=12000, next_execution=date(2026, 6, 1))
    projection = project_orders([outside], balance_cents=100000, horizon_days=30, today=date(2026, 1, 1))
    assert projection.count == 0
    assert projection.sum_cents == 0
    assert projection.expected_balance_cents == 100000

    inside = _order(kind="terminauftrag", amount_cents=12000, next_execution=date(2026, 1, 20))
    assert execution_dates(inside, date(2026, 1, 1), date(2026, 1, 31)) == (date(2026, 1, 20),)


def test_woechentliches_intervall_f_auf_01() -> None:
    """F-AUF-01/02: das Wochenintervall wird im Turnus fortgeschrieben."""

    order = _order(interval="woechentlich", amount_cents=500, next_execution=date(2026, 1, 5))

    projection = project_orders([order], balance_cents=0, horizon_days=30, today=date(2026, 1, 5))

    assert projection.count == 5
    assert projection.sum_cents == -2500


def test_summe_ist_negativ_und_erwarteter_saldo_f_auf_01() -> None:
    """F-AUF-01: ausgehende Zahlungen summieren negativ; Saldo = Saldo + Summe."""

    order = _order(interval="monatlich", amount_cents=10000, next_execution=date(2026, 1, 1))

    projection = project_orders([order], balance_cents=50000, horizon_days=30, today=date(2026, 1, 15))

    assert projection.count == 1
    assert projection.sum_cents == -10000
    assert projection.expected_balance_cents == 50000 + projection.sum_cents == 40000


def test_ungueltiger_zeitraum_ist_wertfehler_f_auf_01() -> None:
    """F-AUF-01: nur 30, 60 und 90 Tage sind zulaessig."""

    order = _order(interval="monatlich", amount_cents=100, next_execution=date(2026, 1, 1))

    with pytest.raises(ValueError, match="30, 60 oder 90"):
        project_orders([order], balance_cents=0, horizon_days=45, today=date(2026, 1, 1))


# --------------------------------------------------------------- Service: Zustand


def test_projektion_im_zustand_sortiert_und_summiert_f_auf_01_02(tmp_path: Path) -> None:
    """F-AUF-01/02: der Zustand traegt die Vorschau; Zeilen nach naechster Ausfuehrung."""

    with _client(tmp_path) as client:
        account_id = _fints_account(client, balance_cents=100000)
        _store_orders(
            client,
            account_id,
            (
                FetchedStandingOrder(
                    kind="dauerauftrag",
                    amount_cents=1000,
                    interval="monatlich",
                    next_execution=date(2026, 1, 1),
                ),
                FetchedStandingOrder(
                    kind="dauerauftrag",
                    amount_cents=2500,
                    interval="monatlich",
                    next_execution=date(2026, 1, 20),
                ),
            ),
        )

        factory: Callable[[], Session] = client.app.state.session_factory
        with factory() as session:
            state = get_orders_state(session, account_id, horizon_days=90, today=TODAY)

        assert state is not None
        assert state.status == "available"
        # Sortiert nach naechster Ausfuehrung (01.01. vor 20.01.).
        assert [order.amount_cents for order in state.orders] == [1000, 2500]
        assert isinstance(state.projection, OrdersProjection)
        assert state.projection.horizon_days == 90
        assert state.projection.count == 6
        assert state.projection.sum_cents == -10500
        assert state.projection.expected_balance_cents == 89500


def test_sortierung_null_ans_ende_f_auf_02(tmp_path: Path) -> None:
    """F-AUF-02: Auftraege ohne naechste Ausfuehrung stehen am Ende (portabel)."""

    with _client(tmp_path) as client:
        account_id = _fints_account(client)
        _store_orders(
            client,
            account_id,
            (
                FetchedStandingOrder(kind="terminauftrag", amount_cents=3000, next_execution=date(2026, 3, 1)),
                FetchedStandingOrder(kind="dauerauftrag", amount_cents=1000, next_execution=date(2026, 2, 1)),
                FetchedStandingOrder(kind="terminauftrag", amount_cents=9000, next_execution=None),
            ),
        )

        factory: Callable[[], Session] = client.app.state.session_factory
        with factory() as session:
            state = get_orders_state(session, account_id, today=TODAY)

        assert state is not None
        assert [order.amount_cents for order in state.orders] == [1000, 3000, 9000]


def test_sortierung_ist_ohne_nulls_last_portabel_f_auf_02() -> None:
    """F-AUF-02/N-DB-01: die Sortierung kompiliert fuer MySQL ohne ``NULLS``.

    ``NULLS LAST`` ist in MySQL kein gueltiges ORDER BY und liess die
    Auftragsabfrage dort als Syntaxfehler scheitern (Verifier-Befund auf
    8754ba5). Die portable Sortierung nutzt einen ``CASE``-Ausdruck; das
    kompilierte SQL darf fuer keinen Dialekt ``NULLS`` enthalten. Das
    SQLite-Verhalten (NULL am Ende) belegt ``test_sortierung_null_ans_ende_f_auf_02``.
    """

    stmt = _orders_select(1)

    for dialect in (mysql.dialect(), sqlite.dialect()):
        sql = str(stmt.compile(dialect=dialect))
        assert "NULLS" not in sql.upper(), sql
        assert "ORDER BY" in sql.upper(), sql
        # Die Reihenfolge bleibt nach naechster Ausfuehrung und ID.
        assert "next_execution" in sql
        assert "standing_order.id" in sql


def test_ohne_auftraege_keine_projektion_f_auf_05(tmp_path: Path) -> None:
    """F-AUF-05: ``unavailable`` traegt keine Vorschau; Datei-Konto liefert ``None``."""

    with _client(tmp_path) as client:
        empty = _fints_account(client)
        factory: Callable[[], Session] = client.app.state.session_factory
        with factory() as session:
            state = get_orders_state(session, empty, horizon_days=30, today=TODAY)
            assert state is not None
            assert state.status == "unavailable"
            assert state.projection is None

        with factory() as session:
            file_account = Account(name="Datei", currency="EUR", source="datei")
            session.add(file_account)
            session.commit()
            assert get_orders_state(session, file_account.id, horizon_days=30, today=TODAY) is None


# ------------------------------------------------------------------ API-Route


def test_api_standardzeitraum_ist_30_tage_f_auf_01(tmp_path: Path) -> None:
    """F-AUF-01: ohne Parameter betraegt der Vorschau-Zeitraum 30 Tage."""

    with _client(tmp_path) as client:
        account_id = _fints_account(client, balance_cents=200000)
        _store_order(
            client,
            account_id,
            FetchedStandingOrder(
                kind="dauerauftrag",
                amount_cents=1500,
                interval="monatlich",
                next_execution=date(2026, 1, 20),
            ),
        )

        response = client.get(f"/api/accounts/{account_id}/standing-orders")

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "available"
        projection = body["projection"]
        assert projection is not None
        assert projection["horizon_days"] == 30
        assert projection["count"] == 1
        assert projection["sum_cents"] == -1500
        assert projection["expected_balance_cents"] == 198500


def test_api_zeitraum_60_und_90_aendert_summe_f_auf_01(tmp_path: Path) -> None:
    """F-AUF-01: ``horizon_days`` 60/90 waehlt den Zeitraum und die Summe."""

    with _client(tmp_path) as client:
        account_id = _fints_account(client, balance_cents=0)
        _store_order(
            client,
            account_id,
            FetchedStandingOrder(
                kind="dauerauftrag",
                amount_cents=1000,
                interval="monatlich",
                next_execution=date(2026, 1, 20),
            ),
        )

        sixty = client.get(f"/api/accounts/{account_id}/standing-orders", params={"horizon_days": 60})
        assert sixty.status_code == 200, sixty.text
        assert sixty.json()["projection"]["horizon_days"] == 60
        assert sixty.json()["projection"]["count"] == 2
        assert sixty.json()["projection"]["sum_cents"] == -2000

        ninety = client.get(f"/api/accounts/{account_id}/standing-orders", params={"horizon_days": 90})
        assert ninety.status_code == 200, ninety.text
        assert ninety.json()["projection"]["horizon_days"] == 90
        assert ninety.json()["projection"]["count"] == 3
        assert ninety.json()["projection"]["sum_cents"] == -3000


def test_api_zeilen_tragen_erste_und_letzte_ausfuehrung_f_auf_02(tmp_path: Path) -> None:
    """F-AUF-02: die Zeilen tragen erste und letzte Ausfuehrung (befristet)."""

    with _client(tmp_path) as client:
        account_id = _fints_account(client)
        _store_order(
            client,
            account_id,
            FetchedStandingOrder(
                kind="dauerauftrag",
                amount_cents=1000,
                interval="monatlich",
                next_execution=date(2026, 1, 15),
                first_execution=date(2026, 1, 15),
                last_execution=date(2027, 1, 15),
            ),
        )

        response = client.get(f"/api/accounts/{account_id}/standing-orders")

        assert response.status_code == 200, response.text
        order = response.json()["orders"][0]
        assert order["first_execution"] == "2026-01-15"
        assert order["last_execution"] == "2027-01-15"


def test_api_unzulaessiger_zeitraum_ist_422_f_auf_01(tmp_path: Path) -> None:
    """F-AUF-01: ein Zeitraum ausserhalb 30/60/90 ist ein Eingabefehler (422)."""

    with _client(tmp_path) as client:
        account_id = _fints_account(client)

        response = client.get(f"/api/accounts/{account_id}/standing-orders", params={"horizon_days": 45})

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


def test_api_ohne_auftraege_keine_projektion_f_auf_05(tmp_path: Path) -> None:
    """F-AUF-05: ``unavailable`` und Datei-Konten liefern keine Vorschau."""

    with _client(tmp_path) as client:
        empty = _fints_account(client)
        unavailable = client.get(f"/api/accounts/{empty}/standing-orders", params={"horizon_days": 60})
        assert unavailable.status_code == 200, unavailable.text
        assert unavailable.json()["projection"] is None

        file_account = client.post("/api/accounts", json={"name": "Datei", "currency": "EUR"})
        assert file_account.status_code == 201, file_account.text
        none_body = client.get(f"/api/accounts/{file_account.json()['id']}/standing-orders").json()
        assert none_body["status"] == "none"
        assert none_body["projection"] is None
