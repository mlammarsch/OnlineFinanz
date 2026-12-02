"""Tests der kontouebergreifenden Auftrags-Uebersicht mit Monatssummen (F-AUF-06).

Referenziert F-AUF-06 (Monatsuebersicht aller aktiven Auftraege mit Summe pro
Monat, nur lesend), F-AUF-04 (gespeicherter Auftragsbestand) und F-AUF-03 (keine
schreibende Route). Die Berechnung baut auf der Ausfuehrungsberechnung aus
Migration 0006/T-118 (:func:`finue.services.standing_orders.execution_dates`)
auf. Abgedeckt sind Monatsgrenzen, mehrere Waehrungen, befristete Auftraege,
die Zeitraumgrenzen (1..24) sowie die begrenzte Zeilenzahl je Monat.

Es werden ausschliesslich erfundene Testdaten verwendet (D8); es gibt keine
echten Kontodaten oder Bankzugriffe. "Heute" ist ueber die injizierbare Uhr fest
auf ``TODAY`` gesetzt (N-OPS-06, Europe/Berlin), damit die Monate deterministisch
sind.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime, time, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from finue.config import Settings
from finue.main import create_app
from finue.models.account import Account
from finue.services.fints_types import FetchedStandingOrder, OrderKind
from finue.services.standing_orders import MAX_EXECUTIONS_PER_MONTH, replace_standing_orders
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


def _add_account(
    client: TestClient,
    *,
    name: str = "Bank",
    source: str = "fints",
    active: bool = True,
) -> int:
    """Legt ein Konto direkt in der Datenbank an (erfundene Testdaten, D8)."""

    factory = client.app.state.session_factory
    with factory() as session:
        account = Account(name=name, currency="EUR", source=source, active=active)
        session.add(account)
        session.commit()
        return int(account.id)


def _set_orders(client: TestClient, account_id: int, orders: list[FetchedStandingOrder]) -> None:
    """Ersetzt den Auftragsbestand eines Kontos ueber den Service (F-AUF-04)."""

    factory = client.app.state.session_factory
    with factory() as session:
        replace_standing_orders(session, account_id, orders, utc_now())
        session.commit()


def _add_order(
    client: TestClient,
    account_id: int,
    *,
    kind: OrderKind,
    amount_cents: int | None,
    currency: str | None = None,
    interval: str | None = None,
    next_execution: date | None = None,
    first_execution: date | None = None,
    last_execution: date | None = None,
) -> None:
    """Setzt einen einzelnen Auftragsbestand eines Kontos ueber den Service (F-AUF-04)."""

    order = FetchedStandingOrder(
        kind=kind,
        amount_cents=amount_cents,
        currency=currency,
        interval=interval,
        next_execution=next_execution,
        first_execution=first_execution,
        last_execution=last_execution,
    )
    _set_orders(client, account_id, [order])


def _overview(client: TestClient, **params: object) -> dict:
    """Ruft die Auftrags-Uebersicht ab und prueft den Erfolgsstatus (F-AUF-06)."""

    response = client.get("/api/standing-orders/overview", params=params)
    assert response.status_code == 200, response.text
    return response.json()


# ------------------------------------------------------------- Monatsgrenzen


def test_monatsgrenzen_und_fenster_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: Fenster ab dem laufenden Monat, je Monat die faelligen Ausfuehrungen."""

    with _client(tmp_path) as client:
        account_id = _add_account(client)
        _add_order(
            client,
            account_id,
            kind="dauerauftrag",
            interval="monatlich",
            amount_cents=100_000,
            currency="EUR",
            next_execution=date(2026, 1, 20),
        )

        body = _overview(client, months=3)

        assert body["months"] == 3
        assert body["start"] == "2026-01-15"
        assert body["end"] == "2026-03-31"
        assert [month["month"] for month in body["items"]] == ["2026-01", "2026-02", "2026-03"]

        january = body["items"][0]
        assert january["total_count"] == 1
        assert january["totals"] == [{"currency": "EUR", "sum_cents": -100_000, "count": 1}]
        execution = january["executions"][0]
        assert execution["account_id"] == account_id
        assert execution["account_name"] == "Bank"
        assert execution["counterparty"] is None
        assert execution["amount_cents"] == 100_000
        assert execution["currency"] == "EUR"
        assert execution["date"] == "2026-01-20"
        assert january["truncated"] is False
        assert body["items"][1]["executions"][0]["date"] == "2026-02-20"
        assert body["items"][2]["executions"][0]["date"] == "2026-03-20"


def test_termin_ausserhalb_des_fensters_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: ein Termin nach dem Fenster erscheint in keinem Monat."""

    with _client(tmp_path) as client:
        account_id = _add_account(client)
        _add_order(
            client,
            account_id,
            kind="terminauftrag",
            amount_cents=50_000,
            currency="EUR",
            next_execution=date(2026, 5, 1),
        )

        body = _overview(client, months=3)

        assert all(month["total_count"] == 0 for month in body["items"])
        assert all(month["executions"] == [] for month in body["items"])


# ---------------------------------------------------------- mehrere Waehrungen


def test_monatssummen_je_waehrung_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: die Monatssumme wird je Waehrung getrennt ausgewiesen (T-088-Regel)."""

    with _client(tmp_path) as client:
        account_id = _add_account(client)
        _set_orders(
            client,
            account_id,
            [
                FetchedStandingOrder(
                    kind="dauerauftrag",
                    interval="monatlich",
                    amount_cents=10_000,
                    currency="EUR",
                    next_execution=date(2026, 1, 20),
                ),
                FetchedStandingOrder(
                    kind="dauerauftrag",
                    interval="monatlich",
                    amount_cents=5_000,
                    currency="USD",
                    next_execution=date(2026, 1, 22),
                ),
                # Auftrag ohne Waehrung: es gilt die Kontowaehrung (EUR).
                FetchedStandingOrder(
                    kind="dauerauftrag",
                    interval="monatlich",
                    amount_cents=2_500,
                    next_execution=date(2026, 1, 24),
                ),
            ],
        )

        january = _overview(client, months=1)["items"][0]

        assert january["totals"] == [
            {"currency": "EUR", "sum_cents": -12_500, "count": 2},
            {"currency": "USD", "sum_cents": -5_000, "count": 1},
        ]
        assert january["total_count"] == 3


# --------------------------------------------------------- befristete Auftraege


def test_befristeter_auftrag_endet_mit_last_execution_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: ``last_execution`` begrenzt die Ausfuehrungen (F-AUF-02)."""

    with _client(tmp_path) as client:
        account_id = _add_account(client)
        _add_order(
            client,
            account_id,
            kind="dauerauftrag",
            interval="monatlich",
            amount_cents=1_000,
            currency="EUR",
            next_execution=date(2026, 1, 20),
            first_execution=date(2026, 1, 20),
            last_execution=date(2026, 1, 31),
        )

        body = _overview(client, months=3)

        assert body["items"][0]["total_count"] == 1
        assert body["items"][1]["total_count"] == 0
        assert body["items"][2]["total_count"] == 0


# ------------------------------------------- archivierte und Datei-Konten


def test_archivierte_und_datei_konten_ausgenommen_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: nur aktive FinTS-Konten; archivierte und Datei-Konten fehlen."""

    with _client(tmp_path) as client:
        active_id = _add_account(client, name="Aktiv")
        archived_id = _add_account(client, name="Archiv", active=False)
        file_id = _add_account(client, name="Datei", source="datei")
        for account_id in (active_id, archived_id, file_id):
            _add_order(
                client,
                account_id,
                kind="terminauftrag",
                amount_cents=1_000,
                currency="EUR",
                next_execution=date(2026, 1, 20),
            )

        january = _overview(client, months=1)["items"][0]

        assert [execution["account_id"] for execution in january["executions"]] == [active_id]


# --------------------------------------------------------------- Zeitraumgrenzen


@pytest.mark.parametrize("months", [0, -1, 25, 100])
def test_ungueltiger_zeitraum_ist_422_f_auf_06(tmp_path: Path, months: int) -> None:
    """F-AUF-06: ein Zeitraum ausserhalb 1..24 ist ein Eingabefehler (422)."""

    with _client(tmp_path) as client:
        response = client.get("/api/standing-orders/overview", params={"months": months})

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


def test_standard_und_grenzwerte_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: Standard 12; 1 und 24 sind gueltig."""

    with _client(tmp_path) as client:
        assert len(_overview(client)["items"]) == 12
        assert len(_overview(client, months=1)["items"]) == 1
        assert len(_overview(client, months=24)["items"]) == 24


# ----------------------------------------------------------- begrenzte Zeilen


def test_begrenzte_zeilenzahl_je_monat_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-06: die Ausfuehrungsliste je Monat ist begrenzt; die Summe bleibt vollstaendig."""

    with _client(tmp_path) as client:
        account_id = _add_account(client)
        orders = [
            FetchedStandingOrder(
                kind="terminauftrag",
                amount_cents=100,
                currency="EUR",
                next_execution=date(2026, 1, 20),
            )
            for _ in range(MAX_EXECUTIONS_PER_MONTH + 1)
        ]
        _set_orders(client, account_id, orders)

        january = _overview(client, months=1)["items"][0]

        assert january["total_count"] == MAX_EXECUTIONS_PER_MONTH + 1
        assert len(january["executions"]) == MAX_EXECUTIONS_PER_MONTH
        assert january["truncated"] is True
        # Die Summe deckt alle Ausfuehrungen ab, nicht nur die gezeigten Zeilen.
        expected = -(MAX_EXECUTIONS_PER_MONTH + 1) * 100
        assert january["totals"] == [{"currency": "EUR", "sum_cents": expected, "count": MAX_EXECUTIONS_PER_MONTH + 1}]


# --------------------------------------------------------------- nur lesend


def test_uebersicht_ist_nur_lesend_f_auf_06(tmp_path: Path) -> None:
    """F-AUF-03: auf der Uebersicht gibt es keine schreibende Route (405)."""

    with _client(tmp_path) as client:
        for method in ("post", "put", "patch", "delete"):
            response = client.request(method.upper(), "/api/standing-orders/overview", json={})
            assert response.status_code == 405, f"{method.upper()} war erlaubt"
