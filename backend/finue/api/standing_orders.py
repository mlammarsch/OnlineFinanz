"""REST-Router fuer Termin- und Dauerauftraege (F-AUF-02, F-AUF-04, F-AUF-05).

Rein lesende Auslieferung des zuletzt synchronisierten Auftragsbestands. Es gibt
hier **keine** schreibende Route: Auftraege werden bei der Bank nie geaendert
(F-AUF-03). Der Bestand entsteht ausschliesslich im FinTS-Sync
(:func:`finue.services.standing_orders.get_orders_state`).

- ``GET /api/accounts/{id}/standing-orders`` liefert den Bereich eines Kontos:
  ``available`` mit Zeitstempel und Zeilen, ``unavailable`` mit festem Klartext
  ("Keine Auftragsdaten von der Bank verfuegbar", F-AUF-05) oder ``none`` fuer
  ein Datei-Konto ohne Auftragsbereich.
- ``GET /api/standing-orders`` liefert dieselben Bereiche aller aktiven
  FinTS-Konten, paginiert (F-MCP-11).

Der Router bringt ``prefix="/api"`` und die Auth-Naht ``require_user`` selbst
mit (T-088-Konvention).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from typing import cast

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from finue.api.container import AppServices
from finue.api.deps import get_clock, get_services, get_session, require_user
from finue.api.errors import NotFoundError, ValidationApiError
from finue.api.pagination import decode_cursor, encode_cursor, resolve_page_params
from finue.models.standing_order import StandingOrder
from finue.services.accounts import AccountNotFound, list_accounts
from finue.services.search import local_today
from finue.services.standing_orders import (
    OrdersOverview,
    OrdersState,
    OverviewCurrencyTotal,
    OverviewExecution,
    OverviewMonth,
    get_orders_state,
    orders_overview,
    resolve_horizon_days,
    resolve_overview_months,
)

__all__ = ["router"]

router = APIRouter(prefix="/api", tags=["standing-orders"], dependencies=[Depends(require_user)])


# ------------------------------------------------------------------- DTOs


class StandingOrderView(BaseModel):
    """Ein Termin- oder Dauerauftrag als Anzeige (F-AUF-02)."""

    id: int
    kind: str
    counterparty: str | None
    counterparty_iban: str | None
    purpose: str | None
    amount_cents: int | None
    currency: str | None
    interval: str | None
    next_execution: date | None
    first_execution: date | None
    last_execution: date | None
    last_seen_at: datetime


class OrdersProjectionView(BaseModel):
    """Vorschau der Auftragsausfuehrungen eines Kontos (F-AUF-01).

    ``sum_cents`` ist die Summe aller Ausfuehrungen im Zeitraum; da ein Termin-
    oder Dauerauftrag eine ausgehende Zahlung ist, ist sie negativ.
    ``expected_balance_cents`` ist der aktuelle Saldo plus diese Summe.
    """

    horizon_days: int
    sum_cents: int
    count: int
    expected_balance_cents: int


class AccountStandingOrdersView(BaseModel):
    """Auftragsbereich eines Kontos (F-AUF-01/04/05)."""

    account_id: int
    status: str
    fetched_at: datetime | None = None
    message: str | None = None
    orders: list[StandingOrderView]
    projection: OrdersProjectionView | None = None


class StandingOrdersListResponse(BaseModel):
    """Auftragsbereiche aller FinTS-Konten mit Cursor (F-MCP-11)."""

    items: list[AccountStandingOrdersView]
    next_cursor: str | None = None


class OrderExecutionView(BaseModel):
    """Eine erwartete Auftragsausfuehrung in der Uebersicht (F-AUF-06).

    ``amount_cents`` ist der Beitrag zur Monatssumme (negativ, weil ausgehend;
    F-AUF-01) oder ``None``, wenn der Auftrag keinen Betrag traegt.
    """

    account_id: int
    account_name: str
    order_id: int
    kind: str
    counterparty: str | None
    amount_cents: int | None
    currency: str
    date: date


class OverviewCurrencyTotalView(BaseModel):
    """Monatssumme einer Waehrung (F-AUF-06)."""

    currency: str
    sum_cents: int
    count: int


class OverviewMonthView(BaseModel):
    """Ein Kalendermonat der Auftrags-Uebersicht (F-AUF-06)."""

    month: str
    total_count: int
    totals: list[OverviewCurrencyTotalView]
    executions: list[OrderExecutionView]
    truncated: bool


class OrdersOverviewView(BaseModel):
    """Kontouebergreifende Auftrags-Uebersicht mit Monatssummen (F-AUF-06)."""

    months: int
    start: date
    end: date
    items: list[OverviewMonthView]


# ---------------------------------------------------------------- Uebersetzung


def _order_dto(order: StandingOrder) -> StandingOrderView:
    """Uebersetzt einen gespeicherten Auftrag in das API-DTO (F-AUF-02)."""

    return StandingOrderView(
        id=order.id,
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
        last_seen_at=cast(datetime, order.last_seen_at),
    )


def _account_view(account_id: int, state: OrdersState | None) -> AccountStandingOrdersView:
    """Baut den Bereich eines Kontos aus dem Service-Ergebnis (F-AUF-01/05).

    ``None`` steht fuer ein Datei-Konto ohne Auftragsbereich.
    """

    if state is None:
        return AccountStandingOrdersView(account_id=account_id, status="none", orders=[])
    projection: OrdersProjectionView | None = None
    if state.projection is not None:
        projection = OrdersProjectionView(
            horizon_days=state.projection.horizon_days,
            sum_cents=state.projection.sum_cents,
            count=state.projection.count,
            expected_balance_cents=state.projection.expected_balance_cents,
        )
    return AccountStandingOrdersView(
        account_id=account_id,
        status=state.status,
        fetched_at=state.fetched_at,
        message=state.message,
        orders=[_order_dto(order) for order in state.orders],
        projection=projection,
    )


def _page(
    items: list[AccountStandingOrdersView], limit: int, cursor: str | None
) -> tuple[list[AccountStandingOrdersView], str | None]:
    """Schneidet eine Seite heraus und liefert den naechsten Cursor (F-MCP-11)."""

    offset = decode_cursor(cursor) if cursor else 0
    window = items[offset : offset + limit]
    next_offset = offset + limit
    next_cursor = encode_cursor(next_offset) if next_offset < len(items) else None
    return window, next_cursor


def _execution_dto(execution: OverviewExecution) -> OrderExecutionView:
    """Uebersetzt eine Ausfuehrung in das API-DTO (F-AUF-06)."""

    return OrderExecutionView(
        account_id=execution.account_id,
        account_name=execution.account_name,
        order_id=execution.order_id,
        kind=execution.kind,
        counterparty=execution.counterparty,
        amount_cents=execution.amount_cents,
        currency=execution.currency,
        date=execution.date,
    )


def _currency_total_dto(total: OverviewCurrencyTotal) -> OverviewCurrencyTotalView:
    """Uebersetzt eine Monatssumme in das API-DTO (F-AUF-06)."""

    return OverviewCurrencyTotalView(currency=total.currency, sum_cents=total.sum_cents, count=total.count)


def _month_dto(month: OverviewMonth) -> OverviewMonthView:
    """Uebersetzt einen Monat der Uebersicht in das API-DTO (F-AUF-06)."""

    return OverviewMonthView(
        month=month.month,
        total_count=month.total_count,
        totals=[_currency_total_dto(total) for total in month.totals],
        executions=[_execution_dto(execution) for execution in month.executions],
        truncated=month.truncated,
    )


def _overview_dto(overview: OrdersOverview) -> OrdersOverviewView:
    """Uebersetzt die Auftrags-Uebersicht in das API-DTO (F-AUF-06)."""

    return OrdersOverviewView(
        months=overview.months,
        start=overview.start,
        end=overview.end,
        items=[_month_dto(month) for month in overview.items],
    )


# ------------------------------------------------------------------- Routen


@router.get("/accounts/{account_id}/standing-orders", response_model=AccountStandingOrdersView)
def get_account_standing_orders(
    account_id: int,
    horizon_days: int | None = None,
    session: Session = Depends(get_session),
    clock: Callable[[], datetime] = Depends(get_clock),
) -> AccountStandingOrdersView:
    """Auftragsbereich eines Kontos (F-AUF-01/02/04/05); Datei-Konto ohne Bereich.

    ``horizon_days`` waehlt die Vorschau der naechsten Ausfuehrungen (30, 60 oder
    90 Tage, Standard 30, F-AUF-01); ein anderer Wert ist ein Eingabefehler (422).
    Bei ``available`` traegt die Antwort ``projection`` mit Summe (negativ, weil
    ausgehend) und erwartetem Saldo; Zeilen sind nach naechster Ausfuehrung
    sortiert (F-AUF-02). "Heute" kommt aus der injizierbaren Uhr in Europe/Berlin
    (N-OPS-06).
    """

    try:
        horizon = resolve_horizon_days(horizon_days)
    except ValueError as exc:
        raise ValidationApiError(str(exc)) from exc
    try:
        state = get_orders_state(
            session,
            account_id,
            horizon_days=horizon,
            today=local_today(clock),
        )
    except LookupError as exc:
        raise NotFoundError(f"Konto {account_id} wurde nicht gefunden.") from exc
    return _account_view(account_id, state)


@router.get("/standing-orders", response_model=StandingOrdersListResponse)
def list_standing_orders(
    request: Request,
    limit: int | None = None,
    cursor: str | None = None,
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
) -> StandingOrdersListResponse:
    """Auftragsbereiche aller aktiven FinTS-Konten (F-AUF-04/05); Datei-Konten fehlen."""

    params = resolve_page_params(request, services.settings)
    views: list[AccountStandingOrdersView] = []
    for account in list_accounts(session, archived=False):
        try:
            state = get_orders_state(session, account.id)
        except AccountNotFound:  # pragma: no cover - Konto kam gerade aus der Liste
            continue
        if state is None:
            # Datei-Konto ohne Auftragsbereich: entfaellt in der Gesamtliste.
            continue
        views.append(_account_view(account.id, state))
    page_items, next_cursor = _page(views, params.limit, params.cursor)
    return StandingOrdersListResponse(items=page_items, next_cursor=next_cursor)


@router.get("/standing-orders/overview", response_model=OrdersOverviewView)
def standing_orders_overview(
    months: int | None = None,
    session: Session = Depends(get_session),
    clock: Callable[[], datetime] = Depends(get_clock),
) -> OrdersOverviewView:
    """Kontouebergreifende Monatsuebersicht der aktiven Auftraege (F-AUF-06).

    ``months`` waehlt den Zeitraum in Monaten (1..24, Standard 12); ein anderer
    Wert ist ein Eingabefehler (422). Betrachtet werden nur aktive FinTS-Konten
    (archivierte Konten und Datei-Konten sind ausgenommen). Je Monat liefert die
    Antwort die erwarteten Ausfuehrungen (Konto, Empfaenger, Betrag, Datum) und
    die Summe je Waehrung; die Ausfuehrungsliste ist je Monat begrenzt
    (``truncated``). Rein lesend (F-AUF-03). "Heute" kommt aus der injizierbaren
    Uhr in Europe/Berlin (N-OPS-06).
    """

    try:
        resolved = resolve_overview_months(months)
    except ValueError as exc:
        raise ValidationApiError(str(exc)) from exc
    overview = orders_overview(session, months=resolved, today=local_today(clock))
    return _overview_dto(overview)
