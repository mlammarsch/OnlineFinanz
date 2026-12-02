"""Test fuer Migration 0006 (T-118, F-AUF-02).

Referenziert N-DB-01 (Migrationen ueber SQLAlchemy/Alembic, kein rohes SQL),
N-DB-03 (Migrationen nur vorwaerts) und F-AUF-02 (erste/letzte Ausfuehrung je
Auftrag).

Der Test faehrt echte ``upgrade``/``downgrade``-Laeufe gegen eine Datei-basierte
SQLite-Datenbank in ``tmp_path``:

* ``0006`` folgt auf ``0005`` und liegt in der linearen Historie (Head-Nachweis
  liegt bei der jeweils juengsten Migration, hier 0007),
* nach ``upgrade head`` traegt ``standing_order`` die beiden neuen, nullable
  Datumsspalten ``first_execution`` und ``last_execution``,
* das Schema weicht nach ``upgrade head`` nicht von den Modellen ab,
* vorhandene Auftraege ueberstehen das Upgrade (neue Spalten ``NULL``),
* ``downgrade`` bricht ohne Aenderung ab (N-DB-03).
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Final

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Date, inspect

import finue.models  # noqa: F401  registriert alle Tabellen in Base.metadata
from finue.db.base import Base
from finue.db.engine import create_db_engine
from finue.db.migrate import upgrade_to_head
from helpers_migration import build_alembic_config, fetch_rows, insert_rows, sqlite_url

#: Revision dieser Migration und ihre Vorgaengerin (N-DB-03, lineare Kette).
REVISION: Final[str] = "0006"
DOWN_REVISION: Final[str] = "0005"

#: Neue Spalten der Migration (F-AUF-02).
NEW_COLUMNS: Final[tuple[str, str]] = ("first_execution", "last_execution")


def test_migration_0006_follows_0005_in_history(tmp_path: Path) -> None:
    """0006 folgt auf 0005 und ist Teil der linearen Historie (N-DB-03).

    Geprueft wird die Kante ``0006 -> 0005`` und die Erreichbarkeit vom Head
    aus; spaetere Migrationen (0007, ...) verschieben den Head, brechen diese
    Pruefung aber nicht.
    """

    config = build_alembic_config(tmp_path / "migration_0006_head.db")
    script = ScriptDirectory.from_config(config)

    revision = script.get_revision(REVISION)
    assert revision is not None, f"Revision {REVISION} fehlt in versions/"
    assert revision.down_revision == DOWN_REVISION, (
        f"{REVISION} muss auf {DOWN_REVISION} folgen, gefunden: {revision.down_revision}"
    )

    revisions = {item.revision for item in script.walk_revisions()}
    assert REVISION in revisions, f"{REVISION} fehlt in der linearen Historie: {sorted(revisions)}"


def test_migration_0006_adds_nullable_execution_dates(tmp_path: Path) -> None:
    """Nach upgrade head existieren first_execution/last_execution (F-AUF-02)."""

    url = sqlite_url(tmp_path / "migration_0006_columns.db")
    upgrade_to_head(url)

    engine = create_db_engine(url)
    try:
        inspector = inspect(engine)
        columns = {column["name"]: column for column in inspector.get_columns("standing_order")}
        for name in NEW_COLUMNS:
            assert name in columns, f"Spalte {name} fehlt nach upgrade head"
            assert isinstance(columns[name]["type"], Date), f"Spalte {name} ist kein Datum: {columns[name]['type']}"
            assert columns[name]["nullable"] is True, f"Spalte {name} muss nullable sein"
    finally:
        engine.dispose()


def test_migration_0006_schema_matches_models(tmp_path: Path) -> None:
    """upgrade head laesst das Schema ohne Drift (N-DB-01, N-DB-03)."""

    url = sqlite_url(tmp_path / "migration_0006_drift.db")
    upgrade_to_head(url)

    engine = create_db_engine(url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            diff = compare_metadata(context, Base.metadata)
        assert diff == [], f"Drift zwischen Modellen und migriertem Schema: {diff}"
    finally:
        engine.dispose()


def test_migration_0006_preserves_existing_orders(tmp_path: Path) -> None:
    """Vorhandene Auftraege ueberstehen das Upgrade; neue Spalten bleiben NULL."""

    db_path = tmp_path / "migration_0006_data.db"
    url = sqlite_url(db_path)
    command.upgrade(build_alembic_config(db_path), DOWN_REVISION)

    insert_rows(
        db_path,
        "standing_order",
        [
            {
                "account_id": 1,
                "kind": "dauerauftrag",
                "amount_cents": 120000,
                "next_execution": date(2026, 12, 1),
                "last_seen_at": datetime(2026, 11, 29, 8, 0, tzinfo=timezone.utc),
                "version": 1,
                "created_at": datetime(2026, 11, 29, 8, 0, tzinfo=timezone.utc),
                "updated_at": datetime(2026, 11, 29, 8, 0, tzinfo=timezone.utc),
            }
        ],
    )
    before = fetch_rows(db_path, "standing_order")
    assert len(before) == 1

    upgrade_to_head(url)

    after = fetch_rows(db_path, "standing_order")
    assert len(after) == 1, "Auftrag ist beim Upgrade verloren gegangen"
    row: dict[str, Any] = after[0]
    assert row["amount_cents"] == before[0]["amount_cents"]
    assert row["next_execution"] == before[0]["next_execution"]
    assert row["first_execution"] is None
    assert row["last_execution"] is None


def test_migration_0006_downgrade_is_not_supported(tmp_path: Path) -> None:
    """downgrade() bricht ohne Aenderung ab (N-DB-03: nur vorwaerts)."""

    db_path = tmp_path / "migration_0006_downgrade.db"
    upgrade_to_head(sqlite_url(db_path))

    with pytest.raises(NotImplementedError):
        command.downgrade(build_alembic_config(db_path), "base")
