"""Auftragsbestand je Konto ersetzen und Anzeigezustand liefern.

Der Service setzt die Persistenzseite der Auftragsanzeige um:

- F-AUF-04: :func:`replace_standing_orders` ersetzt den Auftragsbestand eines
  Kontos vollstaendig. Jeder Abruf schreibt genau den Stand, den die Bank
  geliefert hat; ``last_seen_at`` haelt den Zeitstempel des letzten
  erfolgreichen Abrufs fest.
- F-AUF-01: :func:`project_orders` berechnet fuer ein Konto die Ausfuehrungen
  im Zeitraum heute bis heute+``horizon_days`` (30, 60 oder 90 Tage), die Summe
  in Cent, die Anzahl und den daraus erwarteten Saldo (aktueller Saldo plus
  Summe). :func:`execution_dates` liefert je Auftrag die einzelnen Termine.
- F-AUF-02: Die gespeicherten Auftraege tragen naechste, erste und letzte
  Ausfuehrung; die Liste ist nach naechster Ausfuehrung sortiert, Auftraege
  ohne naechste Ausfuehrung stehen am Ende (portable Sortierung ohne NULLS).
- F-AUF-05: :func:`get_orders_state` liefert ``available`` mit Zeitstempel,
  wenn Auftraege vorliegen, sonst ``unavailable`` mit dem festen Klartext
  "Keine Auftragsdaten von der Bank verfuegbar" und ohne Zeilen. Datei-Konten
  erhalten keinen Bereich und liefern ``None``.
- F-AUF-03: Es gibt ausschliesslich lesende Abbildung und Ersetzung. Auftraege
  werden bei der Bank nie angelegt, geaendert, ausgesetzt oder geloescht.
- F-CON-01: Die vorhandenen Zeilen werden als ORM-Objekte geladen und ueber
  ``Session.delete()`` entfernt. Damit wirkt die Versionsspalte auch beim
  Loeschen; ein zwischenzeitlich geaenderter Datensatz fuehrt zu
  ``sqlalchemy.orm.exc.StaleDataError`` statt zu stillem Datenverlust.
- N-OPS-06: Ohne festes ``today`` wird das lokale Datum der konfigurierten
  Zeitzone (Standard Europe/Berlin) verwendet.
- N-DB-01: Ausschliesslich SQLAlchemy-Ausdruecke, kein rohes SQL.
- N-DB-02: Betraege bleiben ganze Cent, Zeitstempel sind aware UTC.
- N-SEC-02: Meldungen enthalten nur festen Klartext, keine Kontodaten.

Es finden keine Bankzugriffe statt. Der Aufrufer uebergibt die bereits lesend
abgerufenen Auftraege als
:class:`~finue.services.fints_types.FetchedStandingOrder`. Die Funktion
committet nicht; der Sync-Aufrufer speichert sie in derselben Transaktion wie
Saldo und Umsaetze (:func:`finue.services.sync_persist.persist_account_sync`).
"""

from __future__ import annotations

import calendar
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final, Literal, cast

from sqlalchemy import Select, case, select
from sqlalchemy.orm import Session

from finue.models.account import Account
from finue.models.standing_order import StandingOrder
from finue.services.fints_types import FetchedStandingOrder
from finue.timeutil import get_tz

__all__ = [
    "DEFAULT_HORIZON_DAYS",
    "HORIZON_CHOICES",
    "ORDERS_UNAVAILABLE_MESSAGE",
    "HorizonDays",
    "OrdersProjection",
    "OrdersState",
    "OrdersStateStatus",
    "execution_dates",
    "get_orders_state",
    "project_orders",
    "replace_standing_orders",
    "resolve_horizon_days",
]

#: Fester Anzeigetext ohne Auftragsdaten (F-AUF-05).
ORDERS_UNAVAILABLE_MESSAGE: Final[str] = "Keine Auftragsdaten von der Bank verfuegbar"

#: Anzeigezustand des Auftragsbereichs eines FinTS-Kontos (F-AUF-05).
OrdersStateStatus = Literal["available", "unavailable"]

#: Zulaessige Vorschau-Zeitraeume als Typ fuer die Route (F-AUF-01).
HorizonDays = Literal[30, 60, 90]

#: Kontoquelle, fuer die der Auftragsbereich entfaellt (F-AUF-05).
_FINTS_SOURCE: Final[str] = "fints"

#: Waehlbare Vorschau-Zeitraeume in Tagen (F-AUF-01); andere Werte sind ungueltig.
HORIZON_CHOICES: Final[tuple[HorizonDays, ...]] = (30, 60, 90)

#: Standard-Zeitraum der Vorschau (F-AUF-01).
DEFAULT_HORIZON_DAYS: Final[HorizonDays] = 30

#: Monatsintervalle des Modells in Monaten (F-AUF-02).
_MONTH_STEPS: Final[dict[str, int]] = {
    "monatlich": 1,
    "quartalsweise": 3,
    "halbjaehrlich": 6,
    "jaehrlich": 12,
}

#: Wochenintervalle des Modells in Wochen (F-AUF-02).
_WEEK_STEPS: Final[dict[str, int]] = {
    "woechentlich": 1,
}

#: Generische Intervallformen "alle N Monate"/"alle N Wochen".
_MONTHS_GENERIC: Final[re.Pattern[str]] = re.compile(r"^alle\s+(\d+)\s+monate$")
_WEEKS_GENERIC: Final[re.Pattern[str]] = re.compile(r"^alle\s+(\d+)\s+wochen$")


@dataclass(frozen=True, slots=True)
class OrdersProjection:
    """Vorschau der Auftragsausfuehrungen eines Kontos (F-AUF-01).

    Attributes:
        horizon_days: Gewaehlter Zeitraum in Tagen (30, 60 oder 90).
        sum_cents: Summe aller Ausfuehrungen im Zeitraum in ganzen Cent. Ein
            Termin- oder Dauerauftrag ist eine ausgehende Zahlung, sein Beitrag
            ist daher negativ (Auftraege ohne Betrag zaehlen 0).
        count: Anzahl der Ausfuehrungen im Zeitraum.
        expected_balance_cents: Erwarteter Saldo als aktueller Saldo plus Summe.
    """

    horizon_days: HorizonDays
    sum_cents: int
    count: int
    expected_balance_cents: int


@dataclass(frozen=True, slots=True)
class OrdersState:
    """Anzeigezustand des Auftragsbereichs (F-AUF-04, F-AUF-05).

    Attributes:
        status: ``available`` mit mindestens einer Zeile oder ``unavailable``
            ohne Zeilen.
        fetched_at: Zeitstempel des letzten erfolgreichen Abrufs; nur bei
            ``available`` gesetzt.
        orders: Gespeicherte Auftraege in Anzeigereihenfolge; bei
            ``unavailable`` leer.
        message: Fester Klartext bei ``unavailable``, sonst ``None``.
        projection: Vorschau der naechsten Ausfuehrungen (F-AUF-01); nur bei
            ``available`` und angefordertem Zeitraum gesetzt.
    """

    status: OrdersStateStatus
    fetched_at: datetime | None = None
    orders: tuple[StandingOrder, ...] = ()
    message: str | None = None
    projection: OrdersProjection | None = None


def replace_standing_orders(
    session: Session,
    account_id: int,
    orders: Sequence[FetchedStandingOrder],
    fetched_at: datetime,
) -> tuple[StandingOrder, ...]:
    """Ersetzt den Auftragsbestand eines Kontos vollstaendig (F-AUF-04).

    Alle vorhandenen Auftraege des Kontos werden geloescht und die neu
    gelieferten angelegt. Eine leere Sequenz loescht den Bestand; das ist der
    regulaere Fall "Bank liefert keine Auftraege" (F-AUF-05). Die Funktion
    committet nicht und ruft ``flush()`` auf, damit die Constraints sofort
    greifen.

    Args:
        session: SQLAlchemy-Session des laufenden Kontos.
        account_id: Konto, dessen Auftragsbestand ersetzt wird.
        orders: Lesend abgerufene Auftraege. Die Reihenfolge bleibt erhalten.
        fetched_at: Zeitstempel des Abrufs als aware ``datetime``. Er wird als
            ``last_seen_at`` jeder neuen Zeile gespeichert.

    Returns:
        Die neu angelegten, bereits der Session hinzugefuegten Auftraege.

    Raises:
        LookupError: Wenn das Konto nicht existiert.
        ValueError: Wenn ``fetched_at`` keine Zeitzone traegt.
        sqlalchemy.orm.exc.StaleDataError: Wenn eine vorhandene Zeile
            zwischenzeitlich geaendert wurde (F-CON-01).
    """

    account = session.get(Account, account_id)
    if account is None:
        raise LookupError(f"Konto {account_id} nicht gefunden.")
    if fetched_at.tzinfo is None or fetched_at.utcoffset() is None:
        raise ValueError("fetched_at muss zeitzonenbehaftet (aware) sein")

    existing = session.scalars(select(StandingOrder).where(StandingOrder.account_id == account_id)).all()
    for row in existing:
        session.delete(row)
    session.flush()

    inserted = tuple(_from_fetched(account_id, order, fetched_at) for order in orders)
    session.add_all(inserted)
    session.flush()
    return inserted


def get_orders_state(
    session: Session,
    account_id: int,
    *,
    horizon_days: int | None = None,
    today: date | None = None,
) -> OrdersState | None:
    """Liefert den Anzeigezustand des Auftragsbereichs (F-AUF-04, F-AUF-05).

    FinTS-Konten mit gespeicherten Auftraegen liefern ``available`` samt
    Zeitstempel des letzten Abrufs und - wenn ``horizon_days`` gesetzt ist -
    die Vorschau der naechsten Ausfuehrungen (F-AUF-01). Ohne Zeilen liefert der
    Bereich ``unavailable`` mit festem Klartext und ohne Auftraege. Datei-Konten
    haben keinen Auftragsbereich und liefern ``None``.

    Args:
        session: SQLAlchemy-Session (nur lesend).
        account_id: Konto, dessen Bereichszustand gelesen wird.
        horizon_days: Optionaler Vorschau-Zeitraum (30, 60 oder 90 Tage).
            ``None`` laesst ``projection`` leer.
        today: Optionales Bezugsdatum ("heute"). Ohne Angabe das lokale Datum
            der konfigurierten Zeitzone (N-OPS-06).

    Returns:
        :class:`OrdersState` fuer FinTS-Konten oder ``None`` fuer Datei-Konten.

    Raises:
        LookupError: Wenn das Konto nicht existiert.
        ValueError: Wenn ``horizon_days`` nicht 30, 60 oder 90 ist.
    """

    account = session.get(Account, account_id)
    if account is None:
        raise LookupError(f"Konto {account_id} nicht gefunden.")
    if account.source != _FINTS_SOURCE:
        return None

    orders = tuple(session.scalars(_orders_select(account_id)).all())
    if not orders:
        return OrdersState(
            status="unavailable",
            message=ORDERS_UNAVAILABLE_MESSAGE,
        )

    # Das Modell annotiert ``last_seen_at`` mit dem TypeDecorator; zur
    # Laufzeit liefert er ein aware ``datetime`` (N-DB-02).
    fetched_at = max(cast(datetime, order.last_seen_at) for order in orders)
    projection: OrdersProjection | None = None
    if horizon_days is not None:
        projection = project_orders(
            orders,
            balance_cents=account.balance_cents or 0,
            horizon_days=horizon_days,
            today=today,
        )
    return OrdersState(
        status="available",
        fetched_at=fetched_at,
        orders=orders,
        projection=projection,
    )


def _orders_select(account_id: int) -> Select[StandingOrder]:
    """Auftraege eines Kontos, portabel nach naechster Ausfuehrung sortiert (F-AUF-02).

    ``NULLS LAST`` ist nicht portabel: MySQL kennt es nicht und weist es als
    Syntaxfehler ab (N-DB-01). Die Sortierung bildet "Auftraege ohne naechste
    Ausfuehrung ans Ende" deshalb mit einem ``CASE``-Ausdruck ab (0 fuer eine
    gesetzte, 1 fuer eine fehlende Ausfuehrung) und steigt danach nach
    ``next_execution`` und ``id`` auf. In SQLite und PostgreSQL ergibt das
    dieselbe Reihenfolge (NULL zuletzt), ohne dialektspezifisches ``NULLS``.
    """

    return (
        select(StandingOrder)
        .where(StandingOrder.account_id == account_id)
        .order_by(
            case((StandingOrder.next_execution.is_(None), 1), else_=0),
            StandingOrder.next_execution,
            StandingOrder.id,
        )
    )


def execution_dates(
    order: StandingOrder,
    today: date,
    until: date,
) -> tuple[date, ...]:
    """Ausfuehrungstermine eines Auftrags im Fenster ``today..until`` (F-AUF-01).

    Terminauftraege haben genau eine Ausfuehrung (``terminauftrag``). Bei
    Dauerauftraegen werden die Termine ab ``next_execution`` im Turnus des
    Intervalls fortgeschrieben (monatlich, quartalsweise, halbjaehrlich,
    jaehrlich, woechentlich, dazu "alle N Monate"/"alle N Wochen"); der
    Ausfuehrungstag der Ankerausfuehrung bleibt erhalten und wird auf das
    Monatsende begrenzt, wenn ein Monat kuerzer ist. ``first_execution`` und
    ``last_execution`` begrenzen den Lauf (befristete Auftraege). Beide Grenzen
    sind einschliesslich.

    Args:
        order: Gespeicherter Auftrag.
        today: Untere Grenze (einschliesslich).
        until: Obere Grenze (einschliesslich).

    Returns:
        Aufsteigend sortierte Termine; leer, wenn keine Ausfuehrung faellt.
    """

    if until < today:
        return ()
    start = order.next_execution
    if start is None:
        return ()
    if order.kind == "terminauftrag":
        return (start,) if today <= start <= until else ()

    step = _interval_step(order.interval)
    if step is None:
        return ()
    unit, count = step

    dates: list[date] = []
    if unit == "months":
        anchor_day = start.day
        current = start
        # Vor dem Fenster liegende Termine ueberspringen; die Ankerausfuehrung
        # selbst (``next_execution``) gehoert dazu, wenn sie im Fenster liegt.
        while current < today:
            current = _shift_months(current, anchor_day, count)
        while current <= until:
            dates.append(current)
            current = _shift_months(current, anchor_day, count)
    else:  # weeks
        step_days = 7 * count
        current = start
        if current < today:
            elapsed = (today - current).days
            current = current + timedelta(days=-(-elapsed // step_days) * step_days)
        while current <= until:
            dates.append(current)
            current = current + timedelta(days=step_days)

    if order.first_execution is not None:
        dates = [day for day in dates if day >= order.first_execution]
    if order.last_execution is not None:
        dates = [day for day in dates if day <= order.last_execution]
    return tuple(dates)


def project_orders(
    orders: Sequence[StandingOrder],
    balance_cents: int,
    horizon_days: int,
    today: date | None = None,
) -> OrdersProjection:
    """Vorschau der naechsten Ausfuehrungen eines Kontos (F-AUF-01).

    Zaehlt fuer jeden Auftrag die Ausfuehrungen im Zeitraum ``today`` bis
    ``today+horizon_days`` (einschliesslich) und summiert die Betraege in Cent.
    Ein Termin- oder Dauerauftrag ist eine ausgehende Zahlung, daher ist
    ``sum_cents`` negativ; der erwartete Saldo ist der aktuelle Saldo plus diese
    Summe (Mockup 1: ``(- 3.639,00 €) - 2.868,11 €``).

    Args:
        orders: Gespeicherte Auftraege des Kontos.
        balance_cents: Aktueller Saldo in ganzen Cent.
        horizon_days: Vorschau-Zeitraum; nur 30, 60 oder 90 sind zulaessig.
        today: Optionales Bezugsdatum; ohne Angabe das lokale Datum der
            konfigurierten Zeitzone (N-OPS-06).

    Returns:
        :class:`OrdersProjection` mit Zeitraum, Summe, Anzahl und erwartetem Saldo.

    Raises:
        ValueError: Wenn ``horizon_days`` nicht 30, 60 oder 90 ist.
    """

    horizon = resolve_horizon_days(horizon_days)
    reference = today if today is not None else _local_today()
    until = reference + timedelta(days=horizon)

    total_cents = 0
    count = 0
    for order in orders:
        executions = execution_dates(order, reference, until)
        count += len(executions)
        # Ein Termin- oder Dauerauftrag ist eine ausgehende Zahlung: jeder Termin
        # traegt den negativen Betrag bei (Mockup 1, F-AUF-01). Auftraege ohne
        # Betrag zaehlen als Ausfuehrung, tragen aber 0 zur Summe bei.
        total_cents -= (order.amount_cents or 0) * len(executions)

    return OrdersProjection(
        horizon_days=horizon,
        sum_cents=total_cents,
        count=count,
        expected_balance_cents=balance_cents + total_cents,
    )


def resolve_horizon_days(value: int | None) -> HorizonDays:
    """Prueft und verengt einen Vorschau-Zeitraum auf den Literal-Typ (F-AUF-01).

    Args:
        value: Angeforderter Zeitraum in Tagen oder ``None`` fuer den Standard.

    Returns:
        Einer der Werte aus :data:`HORIZON_CHOICES`.

    Raises:
        ValueError: Wenn ``value`` nicht ``None``, 30, 60 oder 90 ist.
    """

    if value is None:
        return DEFAULT_HORIZON_DAYS
    if isinstance(value, bool) or value not in HORIZON_CHOICES:
        raise ValueError("Der Vorschau-Zeitraum muss 30, 60 oder 90 Tage betragen.")
    return value


def _interval_step(interval: str | None) -> tuple[Literal["months", "weeks"], int] | None:
    """Uebersetzt das Intervall in Einheit und Schrittweite (F-AUF-02)."""

    if interval is None:
        return None
    key = interval.strip().lower()
    if key in _MONTH_STEPS:
        return ("months", _MONTH_STEPS[key])
    if key in _WEEK_STEPS:
        return ("weeks", _WEEK_STEPS[key])
    month_match = _MONTHS_GENERIC.match(key)
    if month_match is not None and int(month_match.group(1)) >= 1:
        return ("months", int(month_match.group(1)))
    week_match = _WEEKS_GENERIC.match(key)
    if week_match is not None and int(week_match.group(1)) >= 1:
        return ("weeks", int(week_match.group(1)))
    return None


def _shift_months(current: date, anchor_day: int, months: int) -> date:
    """Verschiebt ein Datum um Monate und behaelt den Ausfuehrungstag bei."""

    zero_based = current.year * 12 + (current.month - 1) + months
    year, month = zero_based // 12, zero_based % 12 + 1
    return date(year, month, min(anchor_day, calendar.monthrange(year, month)[1]))


def _local_today() -> date:
    """Aktuelles lokales Datum der konfigurierten Zeitzone (N-OPS-06)."""

    return datetime.now(get_tz()).date()


def _from_fetched(
    account_id: int,
    order: FetchedStandingOrder,
    fetched_at: datetime,
) -> StandingOrder:
    """Bildet einen abgerufenen Auftrag auf das Persistenzmodell ab."""

    return StandingOrder(
        account_id=account_id,
        kind=order.kind,
        counterparty=order.counterparty,
        counterparty_iban=order.counterparty_iban,
        purpose=order.purpose,
        amount_cents=order.amount_cents,
        currency=order.currency,
        interval=order.interval,
        next_execution=order.next_execution,
        first_execution=order.first_execution,
        last_execution=order.last_execution,
        last_seen_at=fetched_at,
    )
