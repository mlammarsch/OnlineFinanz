"""Siebte Migration: Quittierung fehlgeschlagener Laeufe (T-165, F-UI-08).

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-02 20:15:00.000000

Ergaenzt ``import_run`` um ``acknowledged_at`` (nullable, aware UTC). Die
Statusseite (F-UI-08) fuehrt fehlgeschlagene oder teilweise Laeufe als offene
Fehler; ``acknowledged_at`` haelt den Zeitpunkt der Quittierung fest. ``NULL``
bedeutet "offen", ein gesetzter Zeitstempel "quittiert" (Setz-Semantik,
F-CON-01). Bestandszeilen bleiben offen (``NULL``).

N-DB-01: ausschliesslich Alembic-Operationen, kein rohes SQL fuer Daten
(``add_column`` ist DDL). N-DB-03: Migrationen laufen nur vorwaerts;
``downgrade()`` bricht mit ``NotImplementedError`` ab.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

import finue.db.mixins

# Revision-Kennungen fuer Alembic (nicht von Hand aendern).
revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Ergaenzt den Quittierungszeitstempel offener Fehler (F-UI-08)."""

    with op.batch_alter_table("import_run", schema=None) as batch_op:
        batch_op.add_column(sa.Column("acknowledged_at", finue.db.mixins.UtcDateTime(timezone=True), nullable=True))


def downgrade() -> None:
    """Rueckbau ist nicht unterstuetzt (N-DB-03: Migrationen nur vorwaerts).

    Bewusst ohne Logik: Ein ungetesteter Rueckbau koennte Datenverlust
    verursachen. Fuer einen Stand vor dieser Migration wird stattdessen ein
    Backup eingespielt und anschliessend vorwaerts migriert (N-DB-03, F-BAK-07).
    """

    raise NotImplementedError("Migrationen laufen nur vorwaerts (N-DB-03)")
