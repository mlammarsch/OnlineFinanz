"""Tests fuer das Badge ungepruefter Buchungen an Konto und Gruppe (F-KTO-09).

Referenziert F-KTO-09 (Anzahl ungepruefter Buchungen je Konto und Gruppe),
F-DUP-04 (zusammengefuehrte Buchungen zaehlen nicht), F-KTO-06 (archivierte
Konten sind ausgenommen) und die Entscheidung zu Vormerkungen in
``projects/finanzuebersicht/decisions.md`` (Vormerkungen zaehlen mit, weil sie
in der Buchungsliste stehen und dasselbe Kennzeichen tragen). Die Zaehlung
liegt in :mod:`finue.services.accounts` und erfolgt in **einer** gruppierten
Abfrage je Liste (kein N+1); ein Test belegt das ueber die Zahl der
``transaction``-Abfragen. Testdaten sind erfunden (D8); es gibt keine echten
Zugangsdaten oder Bankzugriffe.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Callable
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import event

from finue.models.account import Account, AccountGroup
from finue.models.transaction import Transaction


def _session(client: TestClient):  # type: ignore[no-untyped-def]
    """Oeffnet eine Session auf derselben Datenbank wie die Test-App."""

    return client.app.state.session_factory()


def _add_account(
    client: TestClient,
    *,
    name: str = "Konto",
    source: str = "datei",
    group_id: int | None = None,
    active: bool = True,
) -> int:
    """Legt ein Konto an und liefert seine ID (erfundene Testdaten, D8)."""

    with _session(client) as session:
        account = Account(name=name, currency="EUR", source=source, group_id=group_id, active=active)
        session.add(account)
        session.commit()
        return account.id


def _add_group(client: TestClient, name: str = "Gruppe") -> int:
    """Legt eine Gruppe an und liefert ihre ID (erfundene Testdaten, D8)."""

    with _session(client) as session:
        group = AccountGroup(name=name)
        session.add(group)
        session.commit()
        return group.id


def _add_transaction(
    client: TestClient,
    account_id: int,
    *,
    checked: bool = False,
    merged: bool = False,
    status: str = "gebucht",
) -> None:
    """Legt eine Buchung an (erfundene Testdaten, D8)."""

    with _session(client) as session:
        session.add(
            Transaction(
                account_id=account_id,
                status=status,
                booking_date=date(2026, 1, 1),
                origin="fints",
                fingerprint=uuid4().hex,
                amount_cents=100,
                currency="EUR",
                checked=checked,
                merged=merged,
            )
        )
        session.commit()


def _account_unchecked(client: TestClient, account_id: int) -> int:
    """Liest ``unchecked_count`` eines Kontos aus ``GET /api/accounts`` (F-KTO-09)."""

    items = client.get("/api/accounts").json()["items"]
    return next(item["unchecked_count"] for item in items if item["id"] == account_id)


def _group_unchecked(client: TestClient, group_id: int) -> int:
    """Liest ``unchecked_count`` einer Gruppe aus ``GET /api/groups`` (F-KTO-09)."""

    items = client.get("/api/groups").json()["items"]
    return next(item["unchecked_count"] for item in items if item["id"] == group_id)


# ------------------------------------------------------------------- Konto


def test_konto_zaehlt_nur_ungepruefte_buchungen(client: TestClient) -> None:
    """F-KTO-09: das Konto zaehlt ungepruefte, nicht gepruefte Buchungen."""

    account_id = _add_account(client)
    _add_transaction(client, account_id, checked=False)
    _add_transaction(client, account_id, checked=False)
    _add_transaction(client, account_id, checked=True)

    assert _account_unchecked(client, account_id) == 2


def test_konto_ohne_buchungen_liefert_null(client: TestClient) -> None:
    """F-KTO-09: ein Konto ohne Buchungen liefert ``unchecked_count`` 0."""

    account_id = _add_account(client)

    assert _account_unchecked(client, account_id) == 0


def test_zusammengefuehrte_buchungen_zaehlen_nicht(client: TestClient) -> None:
    """F-DUP-04: eine zusammengefuehrte Buchung zaehlt nicht als ungeprueft."""

    account_id = _add_account(client)
    _add_transaction(client, account_id, checked=False)
    _add_transaction(client, account_id, checked=False, merged=True)

    assert _account_unchecked(client, account_id) == 1


def test_vormerkungen_zaehlen_mit(client: TestClient) -> None:
    """F-KTO-09 (Entscheidung): eine ungepruefte Vormerkung zaehlt mit."""

    account_id = _add_account(client)
    _add_transaction(client, account_id, checked=False, status="vorgemerkt")
    _add_transaction(client, account_id, checked=True, status="vorgemerkt")

    assert _account_unchecked(client, account_id) == 1


# ------------------------------------------------------------------- Gruppe


def test_gruppe_summiert_ungepruefte_der_mitglieder(client: TestClient) -> None:
    """F-KTO-09: die Gruppe zaehlt die ungeprueften Buchungen ihrer Mitglieder."""

    group_id = _add_group(client)
    first = _add_account(client, name="A", group_id=group_id)
    second = _add_account(client, name="B", group_id=group_id)
    outside = _add_account(client, name="C")

    _add_transaction(client, first, checked=False)
    _add_transaction(client, first, checked=False, merged=True)
    _add_transaction(client, second, checked=False)
    _add_transaction(client, second, checked=True)
    _add_transaction(client, outside, checked=False)

    assert _group_unchecked(client, group_id) == 2


def test_gruppe_ohne_mitglieder_liefert_null(client: TestClient) -> None:
    """F-KTO-09: eine leere Gruppe liefert ``unchecked_count`` 0."""

    group_id = _add_group(client)

    assert _group_unchecked(client, group_id) == 0


# ------------------------------------------------------------------- Archiv


def test_archiviertes_konto_und_seine_gruppe_zaehlen_nicht(client: TestClient) -> None:
    """F-KTO-06: ein archiviertes Konto fehlt in Liste und Gruppenzaehlung."""

    group_id = _add_group(client)
    active_id = _add_account(client, name="Aktiv", group_id=group_id)
    archived_id = _add_account(client, name="Archiv", group_id=group_id, active=False)
    _add_transaction(client, active_id, checked=False)
    _add_transaction(client, archived_id, checked=False)

    assert _account_unchecked(client, active_id) == 1
    assert archived_id not in [item["id"] for item in client.get("/api/accounts").json()["items"]]
    assert _group_unchecked(client, group_id) == 1


# --------------------------------------------------------------- kein N+1


def test_kontenliste_zaehlt_in_einer_abfrage(client: TestClient) -> None:
    """F-KTO-09: die Kontenliste zaehlt in genau einer gruppierten ``transaction``-Abfrage."""

    for index in range(3):
        account_id = _add_account(client, name=f"Konto {index}")
        _add_transaction(client, account_id, checked=False)

    statements = _transaction_selects(client, lambda: client.get("/api/accounts"))

    assert len(statements) == 1


def _transaction_selects(client: TestClient, request: Callable[[], Any]) -> list[str]:
    """Zaehlt die ``transaction``-SELECT-Anweisungen waehrend ``request``."""

    engine = client.app.state.engine
    seen: list[str] = []

    def _before(
        conn: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if 'FROM "transaction"' in statement:
            seen.append(statement)

    event.listen(engine, "before_cursor_execute", _before)
    try:
        request()
    finally:
        event.remove(engine, "before_cursor_execute", _before)
    return seen
