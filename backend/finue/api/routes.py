"""Zentrale Router-Registrierung unter ``/api`` (F-CON-02, N-SEC-04).

Jede fachliche Route wird hier eingetragen. Folge-Tasks ergaenzen je eine Zeile
``protected.include_router(<modul>.router)``; das Modul bringt sein ``/api``-Praefix
selbst mit und traegt die Auth-Naht ``require_user`` als Router-Dependency. Die
Health-Routen liegen bewusst ausserhalb, damit Liveness und Readiness ohne
Anmeldung erreichbar bleiben (N-OPS-04).

Der geschuetzte Router traegt selbst kein Praefix: die Fachrouter bringen
jeweils ``prefix="/api"`` mit. So stehen die vollstaendigen Pfade bereits in
``route.path``, und die Vertragspruefung ``tests/unit/test_api_contract.py``
findet jede Route unter ihrem echten Pfad.

Die Reihenfolge der Includes bestimmt die Reihenfolge im OpenAPI-Dokument, nicht
die Erreichbarkeit. Jede fachliche Route gehoert in den ``protected``-Router,
damit die Vertragspruefung sie erfasst.
"""

from __future__ import annotations

from fastapi import APIRouter

from finue.api import (
    accounts,
    bank_accesses,
    bank_errors,
    banks,
    dev,
    duplicates,
    events,
    export,
    export_profiles,
    groups,
    icons,
    import_templates,
    imports,
    reconciliation,
    search,
    sessions,
    standing_orders,
    status,
    sync,
    transaction_list,
    transactions,
)
from finue.api.health import router as health_router

__all__ = ["build_protected_router", "build_router"]


def build_protected_router() -> APIRouter:
    """Erzeugt den geschuetzten Router.

    Jeder eingebundene Fachrouter bringt sein ``prefix="/api"`` und die Auth-Naht
    ``require_user`` selbst mit (N-SEC-04). Folge-Tasks erweitern genau diesen
    Router um eine Zeile je Fachmodul.
    """

    protected = APIRouter()
    # Fachliche Router; jeder weitere Task ergaenzt hier eine Zeile (T-088: Konten/Gruppen).
    # Die Auth-Naht traegt jeder Fachrouter selbst als Router-Dependency (N-SEC-04),
    # damit sie auch in verschachtelten Routen (FastAPI 0.16x) an jeder Route haengt.
    protected.include_router(accounts.router)
    protected.include_router(groups.router)
    # App-Info und Demo-Bestand im Entwicklungsmodus (T-117, F-UI-05, F-DES-10).
    protected.include_router(dev.router)
    # Abstimmungsuebersicht je Konto und Gruppe (T-095, F-ABS-03).
    protected.include_router(reconciliation.router)
    # FinTS-Anlage-Assistent: Bank-Lookup, Bankzugang und Kontenabruf (T-091, F-KTO-05a).
    # Vor dem Banken-Router, damit /api/banks/lookup nicht von /api/banks/{bank_id} verdeckt wird.
    protected.include_router(bank_accesses.router)
    # Banken-Stammdaten und Icon-Upload/-Auslieferung (T-090, F-KTO-10/11).
    protected.include_router(banks.router)
    protected.include_router(icons.router)
    # Pflegbares Bankfehler-Mapping mit Standard-Reset (T-164, F-SYN-05/06/09).
    protected.include_router(bank_errors.router)
    # Buchungssuche mit Filtern (T-092, F-SUC-01..07, F-ABS-04/05).
    protected.include_router(search.router)
    # Export als JSON, Markdown oder CSV ohne Datenänderung (T-097/T-098, F-EXP-01..06).
    protected.include_router(export.router)
    # Gespeicherte CSV-Exportprofile (T-098, F-EXP-03, F-CON-02).
    protected.include_router(export_profiles.router)
    # Buchungsliste je Konto und Gruppe mit Vormerkungen und Tagessalden (T-093, F-BUC-01..06).
    protected.include_router(transaction_list.router)
    # Einzelbuchung: Detail und Kennzeichen setzen (T-108, F-ABS-01/02, F-DET-01).
    protected.include_router(transactions.router)
    # Aufloesung von Verdachtsdubletten: Liste, Merge, Undo, Ignorieren (T-096, F-DUP-05).
    protected.include_router(duplicates.router)
    # Import-Assistent: Formaterkennung, Vorschau, Lauf und Vorlagen-CRUD (T-100, F-IMP-01..08).
    protected.include_router(imports.router)
    protected.include_router(import_templates.router)
    # Termin- und Dauerauftraege, rein lesend (T-100, F-AUF-02/04/05).
    protected.include_router(standing_orders.router)
    # Sitzungsuebersicht und Abmelden einzelner Sitzungen (T-102, F-CON-06).
    protected.include_router(sessions.router)
    # Statusseite und Quittierung fehlgeschlagener Laeufe (T-165, F-UI-08, F-SYN-07).
    protected.include_router(status.router)
    # Sync-Anstoesse, TAN-Endpunkte und Sync-Protokoll (T-112, F-SYN-01/02/04/07/10/11).
    protected.include_router(sync.router)
    # Server-Sent Events: Aenderungsbenachrichtigung an alle Sitzungen (T-101, F-CON-04).
    protected.include_router(events.router)
    return protected


def build_router() -> APIRouter:
    """Baut den Gesamt-Router: Health ohne Anmeldung, Fachrouten mit Naht."""

    root = APIRouter()
    # Health-Routen bleiben ohne Anmeldung erreichbar (N-OPS-04).
    root.include_router(health_router)
    # Fachliche Routen unter /api; Folge-Tasks ergaenzen hier je eine Zeile.
    root.include_router(build_protected_router())
    return root
