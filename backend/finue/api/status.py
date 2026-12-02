"""REST-Router der Statusseite und der Fehlerquittierung (F-UI-08, F-CON-06).

Der Router uebersetzt nur HTTP; die Fachlogik liegt in
:mod:`finue.services.status` (D10, M9 nutzt dieselbe Schicht).

- ``GET /api/status``: Statusseite. Liefert je Bankzugang den letzten Sync
  (F-SYN-07), die offenen Fehler (fehlgeschlagene oder teilweise Laeufe ohne
  Quittierung, begrenzt per ``limit``), den Zaehler ``unacknowledged_count``
  und die aktiven Sitzungen wie ``GET /api/sessions`` (F-CON-06). **Backup-Jobs
  (M8)** und **MCP-Tokens (M9)** sind bewusst **nicht** Teil der Antwort; M8/M9
  ergaenzen diese Abschnitte (Entscheidung in ``decisions.md``).
- ``POST /api/status/errors/{run_id}/acknowledge``: quittiert einen offenen
  Fehler. Setz-Semantik (F-CON-01), idempotent, kein 409.
- ``POST /api/status/errors/acknowledge-all``: quittiert alle offenen Fehler.

Bei einem neu quittierten Fehler meldet die Route das Ereignis ``status.changed``
(F-CON-04), damit die Statusanzeige ohne Neuladen nachzieht.

N-SEC-02: Die Antworten tragen keine PIN, TAN, Schluessel, Tokens oder
Dialogdaten. Der Router bringt ``prefix="/api"`` und die Auth-Naht
``require_user`` selbst mit (T-088-Konvention).
"""

from __future__ import annotations

from datetime import datetime
from typing import cast

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from finue.api.container import AppServices
from finue.api.deps import CurrentUser, get_event_bus, get_services, get_session, require_user
from finue.api.errors import NotFoundError
from finue.api.pagination import resolve_limit
from finue.api.sessions import SessionView
from finue.services.events import EventBus
from finue.services.sessions import SessionSummary
from finue.services.status import (
    BankAccessStatusSummary,
    OpenErrorNotFound,
    OpenErrorSummary,
    acknowledge_all_errors,
    acknowledge_error,
    build_status_overview,
    count_open_errors,
)

__all__ = ["router"]

router = APIRouter(prefix="/api", tags=["status"], dependencies=[Depends(require_user)])


class BankAccessStatusView(BaseModel):
    """Letzter Sync eines Bankzugangs fuer die Statusseite (F-UI-08, F-SYN-07).

    Ohne Geheimnisse: ``name`` ist der Bankname (ein Zugang fuehrt keinen
    eigenen Namen), die Benutzerkennung und der PIN-Chiffretext fehlen
    (N-SEC-02).
    """

    id: int
    name: str
    bank: str
    last_sync_at: datetime | None = None
    last_status: str | None = None
    error_code: str | None = None
    message: str | None = None


class OpenErrorView(BaseModel):
    """Ein offener (unquittierter) Fehllauf (F-UI-08)."""

    run_id: int
    account_id: int
    kind: str
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    failed_count: int
    message: str | None = None
    error_code: str | None = None


class StatusView(BaseModel):
    """Antwort der Statusseite (F-UI-08, F-CON-06).

    ``open_errors`` und ``sessions`` sind durch ``limit`` begrenzt;
    ``unacknowledged_count`` zaehlt alle offenen Fehler. Backup- und
    MCP-Abschnitte fehlen bewusst (M8/M9).
    """

    bank_accesses: list[BankAccessStatusView]
    open_errors: list[OpenErrorView]
    unacknowledged_count: int
    sessions: list[SessionView]


class AcknowledgeView(BaseModel):
    """Ergebnis der Einzelquittierung (F-UI-08, Setz-Semantik F-CON-01)."""

    run_id: int
    acknowledged_at: datetime
    already_acknowledged: bool


class AcknowledgeAllView(BaseModel):
    """Ergebnis der Sammelquittierung (F-UI-08, Setz-Semantik F-CON-01)."""

    acknowledged: int
    unacknowledged_count: int


def _bank_access_view(summary: BankAccessStatusSummary) -> BankAccessStatusView:
    """Uebersetzt die Zugangsanzeige in das API-DTO (F-UI-08)."""

    return BankAccessStatusView(
        id=summary.id,
        name=summary.name,
        bank=summary.bank,
        last_sync_at=summary.last_sync_at,
        last_status=summary.last_status,
        error_code=summary.error_code,
        message=summary.message,
    )


def _open_error_view(summary: OpenErrorSummary) -> OpenErrorView:
    """Uebersetzt einen offenen Fehler in das API-DTO (F-UI-08)."""

    return OpenErrorView(
        run_id=summary.run_id,
        account_id=summary.account_id,
        kind=summary.kind,
        status=summary.status,
        started_at=summary.started_at,
        finished_at=summary.finished_at,
        failed_count=summary.failed_count,
        message=summary.message,
        error_code=summary.error_code,
    )


def _session_view(summary: SessionSummary) -> SessionView:
    """Uebersetzt eine aktive Sitzung (wie ``GET /api/sessions``, F-CON-06)."""

    return SessionView(
        id=summary.id,
        device=summary.device,
        last_seen_at=summary.last_seen_at,
        expires_at=summary.expires_at,
        current=summary.current,
    )


@router.get("/status", response_model=StatusView)
def get_status_route(
    request: Request,
    limit: int | None = None,
    user: CurrentUser = Depends(require_user),
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
) -> StatusView:
    """Statusseite: letzter Sync je Zugang, offene Fehler, aktive Sitzungen (F-UI-08).

    ``limit`` wird ueber :func:`resolve_limit` aus der Anfrage gelesen und gegen
    die zentralen Grenzen geprueft (SPEC F-MCP-11); es begrenzt ``open_errors``,
    ``bank_accesses`` und ``sessions``, nicht den Zaehler
    ``unacknowledged_count``.
    """

    page_limit = resolve_limit(request, services.settings)
    overview = build_status_overview(
        session,
        limit=page_limit,
        now=services.clock(),
        current_session_id=user.session_id,
    )
    return StatusView(
        bank_accesses=[_bank_access_view(item) for item in overview.bank_accesses],
        open_errors=[_open_error_view(item) for item in overview.open_errors],
        unacknowledged_count=overview.unacknowledged_count,
        sessions=[_session_view(item) for item in overview.sessions],
    )


@router.post("/status/errors/{run_id}/acknowledge", response_model=AcknowledgeView)
def acknowledge_error_route(
    run_id: int,
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
    event_bus: EventBus = Depends(get_event_bus),
) -> AcknowledgeView:
    """Quittiert einen offenen Fehler, idempotent und ohne 409 (F-UI-08, F-CON-01)."""

    try:
        run, changed = acknowledge_error(session, run_id, now=services.clock())
    except OpenErrorNotFound as exc:
        raise NotFoundError(f"Der Lauf {run_id} ist kein offener Fehler.") from exc
    if changed:
        event_bus.emit("status.changed")
    return AcknowledgeView(
        run_id=run.id,
        acknowledged_at=cast(datetime, run.acknowledged_at),
        already_acknowledged=not changed,
    )


@router.post("/status/errors/acknowledge-all", response_model=AcknowledgeAllView)
def acknowledge_all_errors_route(
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
    event_bus: EventBus = Depends(get_event_bus),
) -> AcknowledgeAllView:
    """Quittiert alle offenen Fehler, idempotent und ohne 409 (F-UI-08, F-CON-01)."""

    acknowledged = acknowledge_all_errors(session, now=services.clock())
    if acknowledged:
        event_bus.emit("status.changed")
    return AcknowledgeAllView(
        acknowledged=acknowledged,
        unacknowledged_count=count_open_errors(session),
    )
