"""App-Info und Entwicklungsmodus-Route (T-117, F-UI-05, F-DES-10).

- ``GET /api/app-info`` liefert Version, Entwicklungsmodus und die Information,
  ob bereits Konten existieren - ohne Geheimnisse (F-UI-05). Das Frontend fragt
  den Entwicklungsmodus ueber diese Route ab (Entscheidung in ``decisions.md``),
  nicht ueber ``import.meta.env``, weil die E2E-Tests den Produktionsbuild gegen
  einen Server im Entwicklungsmodus fahren.
- ``POST /api/dev/demo`` laedt den Demo-Bestand ueber :mod:`finue.demo`, sobald
  der Entwicklungsmodus aktiv ist und noch keine Konten existieren; ausserhalb
  des Modus antwortet die Route 404, bei vorhandenen Konten 409 mit Klartext
  (F-UI-05). Fuer jedes angelegte Konto meldet der Aufruf das Ereignis
  ``account.changed`` (F-CON-04).

Die Fachlogik liegt in :mod:`finue.services.dev`; dieser Router uebersetzt nur
HTTP. Der Router bringt ``prefix="/api"`` und die Auth-Naht ``require_user``
selbst mit (T-088-Konvention). Die Auslieferung von ``frontend/dist`` gehoert
nicht hierher (T-119).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from finue.api.container import AppServices
from finue.api.deps import get_event_bus, get_services, get_session, require_user
from finue.api.errors import CODE_CONFLICT, ApiError, NotFoundError
from finue.services.dev import AccountsExistError, app_info, seed_demo_data
from finue.services.events import EventBus

__all__ = ["router"]

router = APIRouter(prefix="/api", tags=["dev"], dependencies=[Depends(require_user)])


class AppInfoResponse(BaseModel):
    """App-Info ohne Geheimnisse (F-UI-05)."""

    version: str
    dev_mode: bool
    has_accounts: bool


class DemoSeedResponse(BaseModel):
    """Ergebnis des Demo-Ladevorgangs; die IDs der neuen Konten (F-UI-05)."""

    accounts: list[int]


@router.get("/app-info", response_model=AppInfoResponse)
def get_app_info(
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
) -> AppInfoResponse:
    """Version, Entwicklungsmodus und Kontenvorhandensein, ohne Geheimnisse (F-UI-05)."""

    info = app_info(session, dev_mode=services.settings.dev_mode)
    return AppInfoResponse(
        version=info.version,
        dev_mode=info.dev_mode,
        has_accounts=info.has_accounts,
    )


@router.post("/dev/demo", response_model=DemoSeedResponse, status_code=status.HTTP_201_CREATED)
def seed_demo_route(
    session: Session = Depends(get_session),
    services: AppServices = Depends(get_services),
    event_bus: EventBus = Depends(get_event_bus),
) -> DemoSeedResponse:
    """Laedt den Demo-Bestand im Entwicklungsmodus in eine leere Datenbank (F-UI-05).

    404 ausserhalb des Entwicklungsmodus, 409 mit Klartext, sobald bereits
    Konten existieren. Fuer jedes neu angelegte Konto folgt das Ereignis
    ``account.changed`` (F-CON-04). Es werden keine Geheimnisse verarbeitet
    (N-SEC-02).
    """

    if not services.settings.dev_mode:
        raise NotFoundError("Der Entwicklungsmodus ist nicht aktiviert.")
    try:
        account_ids = seed_demo_data(session)
    except AccountsExistError as exc:
        raise ApiError(
            "Es existieren bereits Konten. Der Demo-Bestand wird nur in eine leere Datenbank geladen.",
            code=CODE_CONFLICT,
            status_code=status.HTTP_409_CONFLICT,
        ) from exc
    for account_id in account_ids:
        event_bus.emit("account.changed", account=account_id)
    return DemoSeedResponse(accounts=account_ids)
