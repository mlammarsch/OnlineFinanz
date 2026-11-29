# T-118 Korrektur 2: portable NULL-Sortierung ohne `NULLS LAST` (F-AUF-02, N-DB-01)

Worktree: `.kilo/worktrees/m5-t118-correction-7632fa2c82f34273` (Branch
`m5/t118-correction`). Basis: Commit `8754ba5` (Korrektur 1 aus T-118).
Meldender Befund: unabhaengige Verifier-Pruefung (Risiko medium) auf `8754ba5`.

## Blockierender Befund

`backend/finue/services/standing_orders.py` sortierte mit
`StandingOrder.next_execution.nulls_last()`. SQLAlchemy kompiliert `.nulls_last()`
fuer den **MySQL**-Dialekt zu `... ORDER BY standing_order.next_execution NULLS
LAST, standing_order.id`. MySQL kennt `NULLS LAST` nicht und weist die Abfrage
als Syntaxfehler ab. Die Auftragsliste eines Kontos waere auf MySQL (D1,
`DATABASE_URL`) nicht abrufbar.

Beleg (Dialekt-Kompilierung, vor der Korrektur):

- MySQL:  `ORDER BY standing_order.next_execution NULLS LAST, standing_order.id`
- SQLite: `ORDER BY standing_order.next_execution NULLS LAST, standing_order.id`

## Korrektur

Neuer, dialektunabhaengiger Selektor `_orders_select(account_id)` in
`services/standing_orders.py` (analog `services/import_templates.py`):

```python
.order_by(
    case((StandingOrder.next_execution.is_(None), 1), else_=0),
    StandingOrder.next_execution,
    StandingOrder.id,
)
```

`get_orders_state` nutzt `session.scalars(_orders_select(account_id))`. Kein
rohes SQL (N-DB-01). Beleg nach der Korrektur:

- MySQL:  `ORDER BY CASE WHEN (standing_order.next_execution IS NULL) THEN %s ELSE %s END, standing_order.next_execution, standing_order.id`
- SQLite: `ORDER BY CASE WHEN (standing_order.next_execution IS NULL) THEN ? ELSE ? END, standing_order.next_execution, standing_order.id`

Beide Kompilate enthalten kein `NULLS`. Die Reihenfolge bleibt
"Auftraege ohne naechste Ausfuehrung ans Ende" (CASE 0 gesetzt, 1 fehlend) und
danach aufsteigend nach `next_execution`, `id`.

## Neuer Nachweis-Test

`tests/unit/test_standing_order_projection.py::test_sortierung_ist_ohne_nulls_last_portabel_f_auf_02`:

- kompiliert `_orders_select(1)` fuer den MySQL- **und** den SQLite-Dialekt,
- prueft, dass `NULLS` in keinem der beiden Kompilate vorkommt (Regressionsschutz),
- prueft `ORDER BY` sowie die Sortierschluessel `next_execution` und `standing_order.id`.

Das SQLite-Laufzeitverhalten (NULL zuletzt) bleibt durch den bestehenden,
funktionalen Test `test_sortierung_null_ans_ende_f_auf_02` belegt (drei Auftraege,
einer ohne `next_execution`, erwartet `[1000, 3000, 9000]`).

## Evidenz (dieser Lauf)

- `uv run pytest tests/unit/test_standing_order_projection.py tests/unit/test_api_contract.py -q`: 29 passed.
- `uv run pytest tests/unit/test_standing_order_projection.py tests/unit/test_api_contract.py tests/unit/test_migration_0006.py tests/unit/test_migration_0005.py tests/unit/test_migrate.py tests/unit/test_alembic_config.py tests/unit/test_standing_orders.py tests/unit/test_model_standing_order.py tests/unit/test_orders_api.py tests/unit/test_fints_orders.py tests/unit/test_sync_persist.py tests/unit/test_sync_service.py -q`: 106 passed.
- `uv run pytest tests/integration -q`: 18 passed (inkl. `test_sync_orders.py`).
- `uv run pytest tests/unit -q`: 1627 passed, 1 skipped.
- `uv run ruff check backend tests scripts`: All checks passed.
- `uv run ruff format --check backend tests scripts`: 221 files already formatted.
- `uv run mypy backend`: Success: no issues found in 102 source files.

## Nicht angefasst

- `SPEC.md` unveraendert.
- Keine Aenderung am Service-Vertrag, an der API-Route, am Modell oder an
  Migration 0006; nur die Sortierung und ihr Nachweis.
