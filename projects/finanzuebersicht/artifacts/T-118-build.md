# T-118 Auftrags-Vorschau 30/60/90 Tage (F-AUF-01/02) - Korrektur nach Verifier-FAIL

Worktree: `.kilo/worktrees/m5-t118-correction-...`, Basis `m5/develop` (kanonische
Task-Definition T-118 aus `m5/develop` uebernommen, Code-Aenderungen auf dem
M4-Stand). Die zu korrigierende Implementierung lag uncommitted im Hauptbaum.

## Ausgangslage (Verifier-FAIL)

Der unabhaengige Verifier lehnte T-118 ab: drei rote Projektion/API-Tests
(am echten Datum haengend), mypy-Fehler (`DEFAULT_HORIZON_DAYS: int` vs.
`Literal`-Query), Ruff-Format, fehlende `docs/api.md`, nicht portable
NULL-Sortierung und fehlender Migrationstest/Head-Nachweis. Zusaetzlich (vom
Verifier nicht bemerkt, hier belegt) war die Vorzeichen-Regel falsch: die
Summe war positiv, obwohl Mockup 1 `(- 3.639,00 €) - 2.868,11 €` zeigt, d. h.
`expected_balance_cents = Saldo + Summe` nur mit **negativer** Summe stimmt.

## Aenderungen

- `backend/finue/services/standing_orders.py`
  - Summe ist jetzt negativ: jeder Termin traegt `-(amount_cents or 0)` bei
    (`expected_balance_cents = balance_cents + sum_cents`, Mockup 1).
  - `HorizonDays = Literal[30, 60, 90]`; `DEFAULT_HORIZON_DAYS: Final[HorizonDays]`
    und `HORIZON_CHOICES: Final[tuple[HorizonDays, ...]]`.
  - `resolve_horizon_days(value: int | None) -> HorizonDays` (Verengung plus
    Validierung) als eine Pruefstelle fuer Service und Route.
  - Portable Sortierung: `order_by(case((next_execution.is_(None), 1),
    else_=0), next_execution, id)` statt `nulls_last()` (MySQL kennt
    `NULLS LAST` nicht; siehe Korrektur 2, `T-118-fix-mysql-nulls.md`).
  - Ruff-Format bereinigt.
- `backend/finue/api/standing_orders.py`
  - Query `horizon_days: int | None` mit eigener Validierung
    (`resolve_horizon_days`) -> ungueltig ergibt 422 `validation_error`.
    Grund: FastAPI/Pydantic bildet Query-Strings nicht auf `Literal[int]` ab,
    ein `Literal`-Query-Typ lieferte 422 fuer jeden expliziten Wert.
  - "Heute" kommt aus der injizierbaren Uhr in Europe/Berlin (N-OPS-06),
    `local_today(clock)`; die API-Tests setzen die Uhr fest.
- `backend/finue/models/standing_order.py`, `.../migrations/versions/0006_auftrag_ausfuehrungen.py`:
  `first_execution`/`last_execution` (nullable, F-AUF-02), `downgrade` =
  `NotImplementedError` (N-DB-03).
- `tests/unit/test_standing_order_projection.py`: festes `TODAY` + feste Uhr;
  Monatsende (31.), Schaltjahr (29.02.), befristeter Auftrag, Terminauftrag
  ausserhalb, Wochenintervall, negative Summe/Saldo, NULL-ans-Ende-Sortierung,
  API 30/60/90, 422, unavailable/none ohne Projektion.
- `tests/unit/test_migration_0006.py`: Head-Nachweis (0006 einziger Head, folgt
  auf 0005), Spalten/Nullable, Schema-Drift, Daten erhalten, Downgrade.
- `docs/api.md`: `horizon_days`/30/60/90, Projektionsfelder und Vorzeichen.
- `projects/finanzuebersicht/decisions.md`: T-118-Entscheidung dokumentiert.

## Evidenz

- `uv run pytest tests/unit/test_standing_order_projection.py tests/unit/test_api_contract.py -q`: 28 passed.
- `uv run pytest tests/unit -q`: 1626 passed, 1 skipped.
- `uv run pytest tests/integration -q -k order`: 5 passed.
- `uv run ruff check backend tests scripts`: All checks passed.
- `uv run ruff format --check backend tests scripts`: 221 files already formatted.
- `uv run mypy backend`: Success, 0 Fehler (102 Dateien).
- Verifikationsartefakt: `artifacts/T-118-verify-*.json` (von `hx.py task-done`).

## Naechste Schritte

- Unabhaengige Verifier-Pruefung von T-118 (Risiko medium), insbesondere der
  Vorzeichen-Regel gegen Mockup 1 und der Herkunft von "heute" (N-OPS-06).

## Hinweis

`SPEC.md` wurde bewusst nicht geaendert oder gestaged.
