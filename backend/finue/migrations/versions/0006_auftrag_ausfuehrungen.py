"""Sechste Migration: erste/letzte Ausfuehrung je Auftrag (T-118, F-AUF-02).

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-29 11:30:00.000000

Ergaenzt ``standing_order`` um ``first_execution`` und ``last_execution``
(beide nullable). Der Sync liefert beide Termine bereits im
:class:`~finue.services.fints_types.FetchedStandingOrder`; die Auftrags-Vorschau
(F-AUF-01) braucht ``last_execution``, um befristete Auftraege am Auslaufen zu
begrenzen, und die Auftragsliste zeigt beide Termine (F-AUF-02).

N-DB-01: ausschliesslich Alembic-Operationen, kein rohes SQL fuer Daten
(``add_column`` ist DDL). N-DB-03: Migrationen laufen nur vorwaerts;
``downgrade()`` bricht mit ``NotImplementedError`` ab.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# Revision-Kennungen fuer Alembic (nicht von Hand aendern).
revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Ergaenzt erste und letzte Ausfuehrung je Auftrag (F-AUF-02)."""

    with op.batch_alter_table("standing_order", schema=None) as batch_op:
        batch_op.add_column(sa.Column("first_execution", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("last_execution", sa.Date(), nullable=True))


def downgrade() -> None:
    """Rueckbau ist nicht unterstuetzt (N-DB-03: Migrationen nur vorwaerts).

    Bewusst ohne Logik: Ein ungetesteter Rueckbau koennte Datenverlust
    verursachen. Fuer einen Stand vor dieser Migration wird stattdessen ein
    Backup eingespielt und anschliessend vorwaerts migriert (N-DB-03, F-BAK-07).
    """

    raise NotImplementedError("Migrationen laufen nur vorwaerts (N-DB-03)")
