# T-165 Evidenz: Statusseite und Quittierung fehlgeschlagener Syncs (F-UI-08), Migration 0007

Stand: 2026-12-02, Branch `m7/develop`, Risiko medium (Verifier ausstehend, kein `task-done`).

## Umfang

- Migration 0007 `0007_import_run_acknowledged.py`: `import_run.acknowledged_at`
  (nullable, aware UTC), einzige Migration in M7; `downgrade()` bricht mit
  `NotImplementedError` ab (N-DB-03).
- Modell `ImportRun.acknowledged_at` (nullable) — kein Modell-/Schema-Drift.
- `GET /api/status`: `bank_accesses[]` (Anzeigename/Bankname, letzter
  Sync-Zeitpunkt, F-SYN-07-Status, Fehlercode/Klartext), `open_errors[]`
  (fehler/teilweise ohne Quittierung, jüngste zuerst, per `limit` begrenzt),
  `unacknowledged_count` (ungezählt), `sessions[]` (wie `GET /api/sessions`).
  Backup-/MCP-Abschnitte bewusst nicht enthalten.
- `POST /api/status/errors/{run_id}/acknowledge` und
  `.../acknowledge-all`: Setz-Semantik, idempotent, kein 409; nur offene Fehler
  (fehler/teilweise) quittierbar, sonst 404.
- Ereignis `status.changed` bei tatsaechlicher Quittierung sowie bei neuem
  Fehllauf aus Sync (`sync_runner._apply_result`, Overall fehler/teilweise) und
  Datei-Import (`imports.execute_import_route`, status fehler/teilweise).
- N-SEC-02: keine PIN/TAN/Schluessel/Tokens/Dialogdaten; Anzeigename ist der
  Bankname, Benutzerkennung und PIN-Chiffretext fehlen.
- Routen in `docs/api.md` und `tests/unit/test_api_contract.py` eingetragen;
  Entscheidung in `decisions.md`; kein rohes SQL (N-DB-01).
- Ausserhalb der DoD, notwendig: `tests/unit/test_migration_0006.py` prueft nicht
  mehr `head == 0006`, sondern die Kante 0006 -> 0005 und die Erreichbarkeit in
  der linearen Historie (head ist jetzt 0007).

## Dateien

Neu: `backend/finue/migrations/versions/0007_import_run_acknowledged.py`,
`backend/finue/services/status.py`, `backend/finue/api/status.py`,
`tests/unit/test_migration_0007.py`, `tests/unit/test_status_api.py`.

Geaendert: `backend/finue/models/import_run.py`, `backend/finue/api/routes.py`,
`backend/finue/api/imports.py`, `backend/finue/services/sync_runner.py`,
`tests/unit/test_api_contract.py`, `tests/unit/test_migration_0006.py`,
`docs/api.md`, `projects/finanzuebersicht/decisions.md`.

## Verifikationsplan (alle Exit 0)

| Befehl | Ergebnis |
|---|---|
| `uv run pytest tests/unit/test_status_api.py tests/unit/test_migration_0007.py -q` | 22 passed |
| `uv run pytest tests/unit/test_api_contract.py -q` | 13 passed (mit test_migration_0006: 18 passed) |
| `uv run ruff check backend tests scripts` | All checks passed |
| `uv run ruff format --check backend tests scripts` | 278 files already formatted |
| `uv run mypy backend` | Success: no issues found in 109 source files |

## Nachtrag 2026-12-02 (Verifier-Folgepruefung: Sync-Runner-Ereignis)

Der Verifier bestaetigte T-165, bemangelte aber, dass `status.changed` beim neuen
Sync-Fehllauf nur im Importpfad getestet war. In `tests/unit/test_status_api.py`
ergaenzt (kein Produktionscode geaendert), mit dem bestehenden Fake-Client
(`tests/fixtures/fints_fake.py`, D8, keine echten Bankzugaenge/Secrets):

- `test_sync_fehlauf_meldet_status_changed[fehler]` und `[...][teilweise]`:
  Bankfehler 9000 (nicht wiederholbar) auf einem bzw. beiden Konten; der
  Sync-Runner (`_apply_result`) meldet genau dann `status.changed`.
- `test_sync_erfolg_meldet_kein_status_changed`: erfolgreicher Batch meldet
  kein `status.changed` (Nachfrist beachtet, da der Runner nach dem
  Statuswechsel meldet).

Nachweise: die drei Tests gruen; der vollstaendige Verifikationsplan oben erneut
ausgefuehrt (22 + 13 passed, ruff/mypy gruen). Kein `task-done`; die Erweiterung
wartet auf die unabhaengige Verifier-Folgepruefung.

## Zusatzpruefungen (Regression der beruehrten Flaechen, Exit 0)

- `uv run pytest tests/unit/test_sync_api.py tests/unit/test_import_api.py tests/unit/test_models_registry.py tests/unit/test_alembic_config.py tests/unit/test_migration_data.py tests/unit/test_migration_policy.py tests/unit/test_events.py tests/unit/test_sync_event_payload.py -q` -> 57 passed.
- `uv run pytest tests/unit/test_migration_0001.py ... test_migration_0005.py -q` -> 19 passed.
- `uv run pytest tests/unit/test_requirement_refs.py -q` -> 1 passed.

## Rest-Risiken / offen

- Kopfzeilenhinweis (F-UI-08) und `SSE_EVENT_TYPES` im Frontend folgen mit T-177;
  das Backend meldet `status.changed` bereits (Serververtrag).
- Unabhaengige Verifier-Pruefung (Risiko medium) steht aus; `task-done` erst
  danach.
