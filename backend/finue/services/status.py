"""Fachlogik der Statusseite und Quittierung offener Fehler (F-UI-08, F-SYN-07).

Die Statusseite (Einstellungen -> Status) fasst aus dem vorhandenen Bestand
zusammen:

- ``bank_accesses``: je Bankzugang der Anzeigename, die Bank, der letzte
  Sync-Zeitpunkt, der letzte Sync-Status nach F-SYN-07 sowie Fehlercode und
  Klartext des letzten Laufs.
- ``open_errors``: fehlgeschlagene oder teilweise Laeufe **ohne** Quittierung,
  begrenzt auf ``limit`` Zeilen.
- ``unacknowledged_count``: Gesamtzahl offener Fehler (unabhaengig von ``limit``).
- ``sessions``: die aktiven Sitzungen wie ``GET /api/sessions`` (F-CON-06); die
  Auswahl der Sitzungen liegt im Service :mod:`finue.services.sessions`.

Quittieren ist Setz-Semantik (F-CON-01): ``acknowledged_at`` wird einmal gesetzt
und bleibt gesetzt; ein wiederholter Aufruf ist wirkungslos (idempotent, kein
409). Es wird nur ein offener Fehler (Status ``fehler`` oder ``teilweise``)
quittiert.

M8 (Backup-Jobs) und M9 (MCP-Tokens) ergaenzen hier spaeter eigene Abschnitte
(Entscheidung in ``decisions.md``); dieser Baustein liefert sie bewusst nicht.

N-SEC-02: Weder die Daten noch die Fehler tragen PIN, TAN, Schluessel, Tokens
oder Dialogdaten. Der Anzeigename ist der Bankname; die Benutzerkennung und der
PIN-Chiffretext verlassen den Bestand nicht. N-DB-01: ausschliesslich
SQLAlchemy-Ausdruecke, kein rohes SQL.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Final, cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.sql.elements import ColumnElement

from finue.models.account import Account
from finue.models.bank import BankAccess
from finue.models.import_run import ImportRun
from finue.services.bank_access import list_accesses
from finue.services.sessions import SessionSummary, list_active_sessions

__all__ = [
    "OPEN_ERROR_STATUSES",
    "BankAccessStatusSummary",
    "OpenErrorSummary",
    "StatusOverview",
    "acknowledge_all_errors",
    "acknowledge_error",
    "build_status_overview",
    "count_open_errors",
    "list_bank_access_statuses",
    "list_open_errors",
]

#: Statuswerte, die als offener Fehler gelten (F-SYN-07, F-UI-08).
OPEN_ERROR_STATUSES: Final[frozenset[str]] = frozenset({"fehler", "teilweise"})


class OpenErrorNotFound(LookupError):
    """Der Lauf existiert nicht oder ist kein offener Fehler (F-UI-08).

    Die Statusseite quittiert nur fehlgeschlagene oder teilweise Laeufe; ein
    unbekannter Lauf oder ein erfolgreicher/abgebrochener Lauf gehoert nicht
    dazu. Die Route uebersetzt das in 404.
    """

    def __init__(self, run_id: int) -> None:
        self.run_id = run_id
        super().__init__(f"Der Lauf {run_id} ist kein offener Fehler.")


@dataclass(frozen=True, slots=True)
class BankAccessStatusSummary:
    """Letzter Sync je Bankzugang fuer die Statusseite (F-UI-08, F-SYN-07).

    ``last_status``, ``error_code`` und ``message`` stammen aus dem juesten
    Sync-Lauf (``kind='sync'``) der Konten des Zugangs; fehlt ein Lauf, sind die
    Werte ``None``. Es sind keine Geheimnisse enthalten (N-SEC-02).
    """

    id: int
    name: str
    bank: str
    last_sync_at: datetime | None
    last_status: str | None
    error_code: str | None
    message: str | None


@dataclass(frozen=True, slots=True)
class OpenErrorSummary:
    """Ein offener (unquittierter) Fehllauf fuer die Statusseite (F-UI-08).

    ``error_code`` ist der erste Fehlercode des Laufs, ``message`` der
    Klartext-Status. Beide sind geheimnisfrei (N-SEC-02).
    """

    run_id: int
    account_id: int
    kind: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    failed_count: int
    message: str | None
    error_code: str | None


@dataclass(frozen=True, slots=True)
class StatusOverview:
    """Gebundelte Statusansicht (F-UI-08)."""

    bank_accesses: tuple[BankAccessStatusSummary, ...]
    open_errors: tuple[OpenErrorSummary, ...]
    unacknowledged_count: int
    sessions: tuple[SessionSummary, ...]


def _open_errors_filter() -> tuple[ColumnElement[bool], ...]:
    """Bedingungen eines offenen Fehlers: Fehlerstatus ohne Quittierung."""

    return (
        ImportRun.status.in_(OPEN_ERROR_STATUSES),
        ImportRun.acknowledged_at.is_(None),
    )


def count_open_errors(session: Session) -> int:
    """Liefert die Gesamtzahl offener Fehler (unabhaengig von ``limit``)."""

    stmt = select(func.count()).select_from(ImportRun).where(*_open_errors_filter())
    return int(session.scalar(stmt) or 0)


def list_open_errors(session: Session, *, limit: int) -> list[OpenErrorSummary]:
    """Listet offene Fehler, jüngste zuerst, begrenzt auf ``limit`` (F-UI-08)."""

    stmt = (
        select(ImportRun)
        .options(selectinload(ImportRun.errors))
        .where(*_open_errors_filter())
        .order_by(ImportRun.started_at.desc(), ImportRun.id.desc())
        .limit(limit)
    )
    return [_open_error_summary(run) for run in session.scalars(stmt)]


def list_bank_access_statuses(session: Session, *, limit: int) -> list[BankAccessStatusSummary]:
    """Liefert je Bankzugang den letzten Sync-Lauf (F-UI-08, F-SYN-07)."""

    statuses: list[BankAccessStatusSummary] = []
    for access in list_accesses(session, limit=limit):
        run = _latest_sync_run(session, access.id)
        statuses.append(_bank_access_summary(access, run))
    return statuses


def build_status_overview(
    session: Session,
    *,
    limit: int,
    now: datetime,
    current_session_id: int | None = None,
) -> StatusOverview:
    """Baut die gebundelte Statusansicht (F-UI-08, F-CON-06).

    Alle Listen sind durch ``limit`` begrenzt (F-MCP-11-Geist); der Zaehler
    ``unacknowledged_count`` zaehlt dagegen **alle** offenen Fehler.
    """

    summaries = list_active_sessions(session, now=now, current_session_id=current_session_id)
    return StatusOverview(
        bank_accesses=tuple(list_bank_access_statuses(session, limit=limit)),
        open_errors=tuple(list_open_errors(session, limit=limit)),
        unacknowledged_count=count_open_errors(session),
        sessions=tuple(summaries[:limit]),
    )


def acknowledge_error(session: Session, run_id: int, *, now: datetime) -> tuple[ImportRun, bool]:
    """Quittiert einen offenen Fehler; wiederholte Aufrufe sind wirkungslos.

    Setz-Semantik (F-CON-01): Der Zeitstempel wird nur gesetzt, wenn der Lauf
    noch offen ist. Die Rueckgabe meldet mit ``changed``, ob dadurch tatsaechlich
    etwas geschrieben wurde; die Route meldet nur dann ``status.changed``.

    Raises:
        OpenErrorNotFound: Der Lauf existiert nicht oder ist kein offener Fehler.
    """

    run = session.get(ImportRun, run_id)
    if run is None or run.status not in OPEN_ERROR_STATUSES:
        raise OpenErrorNotFound(run_id)
    if run.acknowledged_at is not None:
        return run, False
    _set_acknowledged(run, now)
    session.commit()
    return run, True


def acknowledge_all_errors(session: Session, *, now: datetime) -> int:
    """Quittiert alle offenen Fehler und liefert die Anzahl (F-UI-08).

    Idempotent: ein zweiter Aufruf findet keine offenen Fehler mehr und liefert
    ``0``. Geschrieben wird in genau einer Transaktion.
    """

    stmt = select(ImportRun).where(*_open_errors_filter())
    runs = list(session.scalars(stmt))
    for run in runs:
        _set_acknowledged(run, now)
    if runs:
        session.commit()
    return len(runs)


def _set_acknowledged(run: ImportRun, now: datetime) -> None:
    """Setzt den Quittierungszeitstempel; ``UtcDateTime`` verlangt ``setattr``."""

    setattr(run, "acknowledged_at", now)


def _latest_sync_run(session: Session, access_id: int) -> ImportRun | None:
    """Liefert den jüngsten Sync-Lauf eines Bankzugangs (F-SYN-07)."""

    stmt = (
        select(ImportRun)
        .join(Account, ImportRun.account_id == Account.id)
        .options(selectinload(ImportRun.errors))
        .where(Account.bank_access_id == access_id, ImportRun.kind == "sync")
        .order_by(ImportRun.started_at.desc(), ImportRun.id.desc())
        .limit(1)
    )
    return session.scalars(stmt).first()


def _bank_access_summary(access: BankAccess, run: ImportRun | None) -> BankAccessStatusSummary:
    """Uebersetzt Zugang und letzten Lauf in eine Anzeige (ohne Geheimnisse)."""

    if run is None:
        return BankAccessStatusSummary(
            id=access.id,
            name=access.bank.name,
            bank=access.bank.name,
            last_sync_at=None,
            last_status=None,
            error_code=None,
            message=None,
        )
    return BankAccessStatusSummary(
        id=access.id,
        name=access.bank.name,
        bank=access.bank.name,
        last_sync_at=cast(datetime, run.started_at),
        last_status=run.status,
        error_code=_first_error_code(run),
        message=run.message,
    )


def _open_error_summary(run: ImportRun) -> OpenErrorSummary:
    """Uebersetzt einen offenen Fehllauf in die Anzeige (F-UI-08)."""

    return OpenErrorSummary(
        run_id=run.id,
        account_id=run.account_id,
        kind=run.kind,
        status=run.status,
        started_at=cast(datetime, run.started_at),
        finished_at=cast("datetime | None", run.finished_at),
        failed_count=run.failed_count,
        message=run.message,
        error_code=_first_error_code(run),
    )


def _first_error_code(run: ImportRun) -> str | None:
    """Liefert den ersten Fehlercode eines fehlgeschlagenen Laufs (F-SYN-05)."""

    if run.status not in OPEN_ERROR_STATUSES:
        return None
    for error in run.errors:
        return error.code
    return None
