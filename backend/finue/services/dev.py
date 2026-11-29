"""Fachlogik des Entwicklungsmodus (T-117, F-UI-05, F-DES-10).

Die beiden Bausteine der Entwicklungsunterstuetzung liegen hier, damit REST
(M5) und spaeter MCP (M9) dieselbe Schicht nutzen (D10) und der API-Router nur
noch HTTP uebersetzt:

- :func:`app_info` liefert Version, Entwicklungsmodus und die Information, ob
  bereits Konten existieren - ohne Geheimnisse (F-UI-05). Das Frontend fragt den
  Entwicklungsmodus ueber diese Angabe ab (Entscheidung in ``decisions.md``),
  nicht ueber ``import.meta.env``, weil die E2E-Tests den Produktionsbuild gegen
  einen Server im Entwicklungsmodus fahren.
- :func:`seed_demo_data` laedt den Demo-Bestand ueber :mod:`finue.demo`, sobald
  noch keine Konten existieren, und liefert die IDs der angelegten Konten
  (F-UI-05, N-OPS-01).

Die Schicht kennt nur den Standardfehler :class:`AccountsExistError`; die
API-Schicht uebersetzt ihn in ein HTTP-Fehlerbild. Es werden keine Geheimnisse
verarbeitet (N-SEC-02).
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from finue import __version__, demo
from finue.models.account import Account

__all__ = [
    "AccountsExistError",
    "AppInfo",
    "app_info",
    "has_accounts",
    "seed_demo_data",
]


class AccountsExistError(RuntimeError):
    """Es existieren bereits Konten; der Demo-Bestand wird nicht angelegt (F-UI-05)."""


@dataclass(frozen=True, slots=True)
class AppInfo:
    """Antwort von ``GET /api/app-info`` ohne Geheimnisse (F-UI-05)."""

    version: str
    dev_mode: bool
    has_accounts: bool


def has_accounts(session: Session) -> bool:
    """True, sobald mindestens ein Konto existiert (aktive und archivierte).

    Prueft mit einem begrenzten ``select`` (kein Vollscan, N-DB-01) und liefert
    damit die Grundlage fuer den Leerzustand der Startseite (F-UI-05) und die
    Sperre der Demo-Route bei vorhandenem Bestand.
    """

    return session.scalar(select(Account.id).limit(1)) is not None


def app_info(session: Session, *, dev_mode: bool) -> AppInfo:
    """Baut die App-Info; die Version stammt aus dem Paket (keine Duplizierung)."""

    return AppInfo(version=__version__, dev_mode=dev_mode, has_accounts=has_accounts(session))


def seed_demo_data(session: Session, *, seed: int = 42) -> list[int]:
    """Laedt den Demo-Bestand in eine leere Datenbank (F-UI-05, N-OPS-01).

    Args:
        session: SQLAlchemy-Session.
        seed: Zufallsseed des Demo-Generators (Standard 42, reproduzierbar).

    Returns:
        Die IDs der neu angelegten Demo-Konten, damit der Aufrufer je Konto das
        Ereignis ``account.changed`` melden kann (F-CON-04).

    Raises:
        AccountsExistError: wenn bereits ein Konto existiert; der Bestand bleibt
            dann unveraendert (F-UI-05).
    """

    if has_accounts(session):
        raise AccountsExistError("Es existieren bereits Konten.")
    demo.seed_demo(session, seed=seed)
    return list(
        session.scalars(select(Account.id).where(Account.name.in_(demo.DEMO_ACCOUNT_NAMES)).order_by(Account.id))
    )
