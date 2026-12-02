"""REST-Router fuer das pflegbare Bankfehler-Mapping (F-SYN-05/06/09).

Die Fachlogik liegt in :mod:`finue.services.bank_errors` (CRUD, Vorrang,
Standard-Reset); dieser Router uebersetzt nur HTTP (D10) und bringt sein
``prefix="/api"`` sowie die Auth-Naht ``require_user`` selbst mit (T-088).
Setzt die API-Konventionen aus ``docs/api.md`` um: einheitliches Fehlerformat,
Paginierung ``{items, next_cursor}``, Versionsfeld mit 409 und aktuellem Stand
(:class:`finue.api.errors.ConflictError`) sowie das Ereignis
``bank_error.changed`` mit **nur** der ID (F-CON-04, N-SEC-02).

F-SYN-05 (Bankcode -> Klartext und Handlungsempfehlung), F-SYN-06 (wiederholbare
Codes), F-SYN-09 (BLZ-Bindung, Standardkennzeichnung, Reset ohne Verlust eigener
Eintraege, eigene Eintraege haben Vorrang; Code/BLZ eines Standards sind gesperrt,
damit er zuruecksetzbar bleibt). Es werden keine Geheimnisse gespeichert oder
ausgegeben (N-SEC-01..03); der Leckagetest der Tests sichert das.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from finue.api.container import AppServices
from finue.api.conventions import VersionedRequest
from finue.api.deps import get_event_bus, get_services, get_session, require_user
from finue.api.errors import ConflictError, DomainError, NotFoundError
from finue.api.pagination import decode_cursor, encode_cursor, resolve_page_params
from finue.models.bank_error import BankErrorMapping
from finue.services import bank_errors as service
from finue.services.events import EventBus

__all__ = ["router"]

router = APIRouter(prefix="/api", tags=["bank-errors"], dependencies=[Depends(require_user)])

_CODE_MAX_LENGTH = 20
_BLZ_MAX_LENGTH = 8


# ------------------------------------------------------------------- DTOs


class BankErrorView(BaseModel):
    """Ein Eintrag des Bankfehler-Mappings (F-SYN-05/09).

    ``is_default`` kennzeichnet mitgelieferte Standardeintraege, ``modified``
    meldet bei einem Standard, ob er vom mitgelieferten Stand abweicht
    (dann stellt ``POST .../reset`` ihn wieder her). Eigene Eintraege sind nie
    ``modified``.
    """

    id: int
    code: str
    blz: str | None
    message: str
    recommendation: str
    retryable: bool
    is_default: bool
    modified: bool
    version: int


class BankErrorListResponse(BaseModel):
    """Bankfehler-Liste mit Cursor (F-SYN-09, F-MCP-11)."""

    items: list[BankErrorView]
    next_cursor: str | None = None


class BankErrorCreateRequest(BaseModel):
    """Anlage eines eigenen Fehler-Mapping-Eintrags (F-SYN-09)."""

    code: str = Field(min_length=1, max_length=_CODE_MAX_LENGTH)
    blz: str | None = Field(default=None, max_length=_BLZ_MAX_LENGTH)
    message: str = Field(min_length=1)
    recommendation: str = Field(min_length=1)
    retryable: bool = False


class BankErrorUpdateRequest(VersionedRequest):
    """Aenderung eines Eintrags mit Versionspruefung (F-SYN-09, F-CON-02).

    Nicht gesetzte Felder bleiben unveraendert; ein ausdrueckliches ``blz: null``
    loest die BLZ-Bindung (allgemeiner Eintrag). Bei einem Standardeintrag sind
    ``code`` und ``blz`` gesperrt (422), damit der Reset den mitgelieferten
    Eintrag zuverlaessig wiederherstellt; ``message``, ``recommendation`` und
    ``retryable`` bleiben editierbar.
    """

    code: str | None = Field(default=None, min_length=1, max_length=_CODE_MAX_LENGTH)
    blz: str | None = Field(default=None, max_length=_BLZ_MAX_LENGTH)
    message: str | None = Field(default=None, min_length=1)
    recommendation: str | None = Field(default=None, min_length=1)
    retryable: bool | None = None


# ---------------------------------------------------------------- Uebersetzung


def _error_dto(entry: BankErrorMapping) -> BankErrorView:
    """Baut die API-Ansicht eines Mapping-Eintrags (F-SYN-05/09)."""

    return BankErrorView(
        id=entry.id,
        code=entry.code,
        blz=entry.blz,
        message=entry.message,
        recommendation=entry.recommendation,
        retryable=entry.retryable,
        is_default=entry.is_default,
        modified=service.is_default_modified(entry),
        version=entry.version,
    )


def _require_error(session: Session, error_id: int) -> BankErrorMapping:
    """Liefert einen Eintrag oder wirft ``NotFoundError``."""

    entry = service.get_error(session, error_id)
    if entry is None:
        raise NotFoundError(f"Bankfehler-Eintrag {error_id} wurde nicht gefunden.")
    return entry


def _scope_conflict(session: Session, exc: service.BankErrorScopeConflict) -> ConflictError:
    """Uebersetzt einen Scope-Konflikt in einen 409 mit Klartext und Stand."""

    existing = exc.existing
    if existing is None:
        matches = service.list_errors(session, code=exc.code)
        existing = next((entry for entry in matches if entry.blz == exc.blz), None)
    current: BankErrorView | dict[str, object]
    current = _error_dto(existing) if existing is not None else {"code": exc.code, "blz": exc.blz}
    return ConflictError(str(exc), current=current)


def _page(items: list[BankErrorView], limit: int, cursor: str | None) -> tuple[list[BankErrorView], str | None]:
    """Schneidet eine Seite heraus und liefert den naechsten Cursor (F-MCP-11)."""

    offset = decode_cursor(cursor) if cursor else 0
    window = items[offset : offset + limit]
    next_offset = offset + limit
    next_cursor = encode_cursor(next_offset) if next_offset < len(items) else None
    return window, next_cursor


# ------------------------------------------------------------------- Routen


@router.get("/bank-errors", response_model=BankErrorListResponse)
def list_bank_errors_route(
    request: Request,
    limit: int | None = None,
    cursor: str | None = None,
    code: str | None = None,
    blz: str | None = None,
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
) -> BankErrorListResponse:
    """Listet das Fehler-Mapping, optional gefiltert nach ``code`` und ``blz`` (F-SYN-09)."""

    params = resolve_page_params(request, services.settings)
    try:
        if blz is None:
            entries = service.list_errors(session, code=code)
        else:
            entries = service.list_errors(session, code=code, blz=blz)
    except ValueError as exc:
        raise DomainError(str(exc)) from exc
    views = [_error_dto(entry) for entry in entries]
    page_items, next_cursor = _page(views, params.limit, params.cursor)
    return BankErrorListResponse(items=page_items, next_cursor=next_cursor)


@router.post("/bank-errors", response_model=BankErrorView, status_code=status.HTTP_201_CREATED)
def create_bank_error_route(
    payload: BankErrorCreateRequest,
    session: Session = Depends(get_session),
    event_bus: EventBus = Depends(get_event_bus),
) -> BankErrorView:
    """Legt einen eigenen Mapping-Eintrag an; Scope-Konflikt -> 409 (F-SYN-09)."""

    try:
        entry = service.create_error(
            session,
            code=payload.code,
            blz=payload.blz,
            message=payload.message,
            recommendation=payload.recommendation,
            retryable=payload.retryable,
        )
    except service.BankErrorScopeConflict as exc:
        raise _scope_conflict(session, exc) from exc
    except ValueError as exc:
        raise DomainError(str(exc)) from exc

    event_bus.emit("bank_error.changed", bank_error=entry.id)
    return _error_dto(entry)


@router.patch("/bank-errors/{error_id}", response_model=BankErrorView)
def update_bank_error_route(
    error_id: int,
    payload: BankErrorUpdateRequest,
    session: Session = Depends(get_session),
    event_bus: EventBus = Depends(get_event_bus),
) -> BankErrorView:
    """Aendert einen Eintrag mit Versionspruefung und 409 mit Stand (F-SYN-09, F-CON-02)."""

    changes = payload.model_dump(exclude_unset=True)
    changes.pop("version", None)
    try:
        entry = service.update_error(session, error_id, expected_version=payload.version, **changes)
    except service.BankErrorScopeConflict as exc:
        raise _scope_conflict(session, exc) from exc
    except service.BankErrorVersionConflict as exc:
        raise ConflictError(current=_error_dto(_require_error(session, error_id))) from exc
    except LookupError as exc:
        raise NotFoundError(f"Bankfehler-Eintrag {error_id} wurde nicht gefunden.") from exc
    except ValueError as exc:
        raise DomainError(str(exc)) from exc

    event_bus.emit("bank_error.changed", bank_error=entry.id)
    return _error_dto(entry)


@router.delete("/bank-errors/{error_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bank_error_route(
    error_id: int,
    version: int = Query(..., ge=1, description="Bekannte Versionsnummer des Eintrags"),
    session: Session = Depends(get_session),
    event_bus: EventBus = Depends(get_event_bus),
) -> Response:
    """Loescht einen eigenen Eintrag; Standardeintraege sind 422 (F-SYN-09, F-CON-02)."""

    try:
        service.delete_error(session, error_id, expected_version=version)
    except service.BankErrorVersionConflict as exc:
        raise ConflictError(current=_error_dto(_require_error(session, error_id))) from exc
    except service.BankErrorNotDefault as exc:
        raise DomainError(str(exc)) from exc
    except LookupError as exc:
        raise NotFoundError(f"Bankfehler-Eintrag {error_id} wurde nicht gefunden.") from exc

    event_bus.emit("bank_error.changed", bank_error=error_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/bank-errors/{error_id}/reset", response_model=BankErrorView)
def reset_bank_error_route(
    error_id: int,
    session: Session = Depends(get_session),
    event_bus: EventBus = Depends(get_event_bus),
) -> BankErrorView:
    """Setzt einen Standardeintrag auf den mitgelieferten Stand zurueck (F-SYN-09).

    Setz-Semantik: Der Aufruf stellt Klartext, Handlungsempfehlung und
    Wiederholbarkeit aus ``services/bank_error_defaults.py`` wieder her und
    erhoeht die Version. Eigene Eintraege sind nicht zuruecksetzbar (422).
    """

    try:
        entry = service.reset_error(session, error_id)
    except service.BankErrorNotDefault as exc:
        raise DomainError(str(exc)) from exc
    except LookupError as exc:
        raise NotFoundError(f"Bankfehler-Eintrag {error_id} wurde nicht gefunden.") from exc
    except ValueError as exc:
        raise DomainError(str(exc)) from exc

    event_bus.emit("bank_error.changed", bank_error=entry.id)
    return _error_dto(entry)
