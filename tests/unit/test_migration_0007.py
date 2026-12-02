"""Test fuer Migration 0007 (T-165, F-UI-08).

Referenziert N-DB-01 (Migrationen ueber SQLAlchemy/Alembic, kein rohes SQL),
N-DB-03 (Migrationen nur vorwaerts) und F-UI-08 (Quittierung offener Fehler auf
der Statusseite).

Der Test faehrt echte ``upgrade``/``downgrade``-Laeufe gegen eine Datei-basierte
SQLite-Datenbank in ``tmp_path``:

* ``0007`` ist der einzige Head und folgt auf ``0006`` (Head-Nachweis),
* nach ``upgrade head`` traegt ``import_run`` die neue, nullable Spalte
  ``acknowledged_at``,
* das Schema weicht nach ``upgrade head`` nicht von den Modellen ab,
* vorhandene Laeufe ueberstehen das Upgrade (``acknowledged_at`` bleibt ``NULL``),
* ``downgrade`` bricht ohne Aenderung ab (N-DB-03).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import DateTime, inspect

import finue.models  # noqa: F401  registriert alle Tabellen in Base.metadata
from finue.db.base import Base
from finue.db.engine import create_db_engine
from finue.db.migrate import upgrade_to_head
from helpers_migration import build_alembic_config, fetch_rows, insert_rows, sqlite_url

#: Revision dieser Migration und ihre Vorgaengerin (N-DB-03, lineare Kette).
REVISION: Final[str] = "0007"
DOWN_REVISION: Final[str] = "0006"

#: Neue Spalte der Migration (F-UI-08).
NEW_COLUMN: Final[str] = "acknowledged_at"


def test_migration_0007_is_single_head_after_0006(tmp_path: Path) -> None:
    """0007 ist der einzige Head und folgt auf 0006 (Head-Nachweis, N-DB-03)."""

    config = build_alembic_config(tmp_path / "migration_0007_head.db")
    script = ScriptDirectory.from_config(config)

    heads = list(script.get_heads())
    assert heads == [REVISION], f"Erwartet wurde der Head {REVISION}, gefunden: {heads}"

    revision = script.get_revision(REVISION)
    assert revision is not None, f"Revision {REVISION} fehlt in versions/"
    assert revision.down_revision == DOWN_REVISION, (
        f"{REVISION} muss auf {DOWN_REVISION} folgen, gefunden: {revision.down_revision}"
    )


def test_migration_0007_adds_nullable_acknowledged_at(tmp_path: Path) -> None:
    """Nach upgrade head existiert acknowledged_at und ist nullable (F-UI-08)."""

    url = sqlite_url(tmp_path / "migration_0007_columns.db")
    upgrade_to_head(url)

    engine = create_db_engine(url)
    try:
        inspector = inspect(engine)
        columns = {column["name"]: column for column in inspector.get_columns("import_run")}
        assert NEW_COLUMN in columns, f"Spalte {NEW_COLUMN} fehlt nach upgrade head"
        column = columns[NEW_COLUMN]
        assert isinstance(column["type"], DateTime), f"Spalte {NEW_COLUMN} ist kein Zeitstempel: {column['type']}"
        assert column["nullable"] is True, f"Spalte {NEW_COLUMN} muss nullable sein"
    finally:
        engine.dispose()


def test_migration_0007_schema_matches_models(tmp_path: Path) -> None:
    """upgrade head laesst das Schema ohne Drift (N-DB-01, N-DB-03)."""

    url = sqlite_url(tmp_path / "migration_0007_drift.db")
    upgrade_to_head(url)

    engine = create_db_engine(url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            diff = compare_metadata(context, Base.metadata)
        assert diff == [], f"Drift zwischen Modellen und migriertem Schema: {diff}"
    finally:
        engine.dispose()


def test_migration_0007_preserves_existing_runs(tmp_path: Path) -> None:
    """Vorhandene Laeufe ueberstehen das Upgrade; acknowledged_at bleibt NULL."""

    db_path = tmp_path / "migration_0007_data.db"
    url = sqlite_url(db_path)
    command.upgrade(build_alembic_config(db_path), DOWN_REVISION)

    now = datetime(2026, 12, 2, 8, 0, tzinfo=timezone.utc)
    insert_rows(
        db_path,
        "import_run",
        [
            {
                "account_id": 1,
                "kind": "sync",
                "status": "fehler",
                "started_at": now,
                "finished_at": now,
                "new_count": 0,
                "skipped_count": 0,
                "suspected_count": 0,
                "failed_count": 1,
                "message": "Sync fehlgeschlagen.",
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        ],
    )
    before = fetch_rows(db_path, "import_run")
    assert len(before) == 1

    upgrade_to_head(url)

    after = fetch_rows(db_path, "import_run")
    assert len(after) == 1, "Lauf ist beim Upgrade verloren gegangen"
    row: dict[str, Any] = after[0]
    assert row["status"] == before[0]["status"]
    assert row["message"] == before[0]["message"]
    assert row[NEW_COLUMN] is None


def test_migration_0007_downgrade_is_not_supported(tmp_path: Path) -> None:
    """downgrade() bricht ohne Aenderung ab (N-DB-03: nur vorwaerts)."""

    db_path = tmp_path / "migration_0007_downgrade.db"
    upgrade_to_head(sqlite_url(db_path))

    with pytest.raises(NotImplementedError):
        command.downgrade(build_alembic_config(db_path), "base")
