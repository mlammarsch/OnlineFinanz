# T-119 Korrektur zum Verifierbefund (frontend_dist-Standard)

Bezug: Verifikation `artifacts/T-119-verifier.md` (PASS, Commit 98e626a), Hinweis:
"Standard frontend_dist=frontend/dist wird relativ zum Arbeitsverzeichnis, nicht
zur Projektwurzel aufgeloest". Der Hinweis war als nicht blockierend vermerkt,
ist aber eine DoD-Abweichung ("Standard frontend/dist relativ zur Projektwurzel")
und wird hier behoben.

## Aenderung

- `backend/finue/config.py`: neue Modulkonstanten `PROJECT_ROOT` (`parents[2]`
  von `backend/finue/config.py`, gleiches Muster wie `db/migrate.py` fuer
  `alembic.ini`) und `DEFAULT_FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"`.
  Das Feld `frontend_dist` nutzt `DEFAULT_FRONTEND_DIST` als Default; der Wert ist
  damit absolut und vom aktuellen Arbeitsverzeichnis unabhaengig. `FRONTEND_DIST`
  bleibt ueberschreibbar und akzeptiert weiterhin absolute wie (vom Nutzer
  gewaehlte) relative Pfade.
- `resolve_frontend_dist` in `frontend_static.py` war bereits korrekt (es ruft
  `.resolve()` auf); keine Aenderung noetig.
- `tests/unit/test_spa_static.py`: `test_config_standard_und_env_override` prueft
  jetzt den Projektwurzel-Standard; neuer Test
  `test_standard_findet_projektwurzel_unabhaengig_vom_arbeitsverzeichnis` wechselt
  per `monkeypatch.chdir` in ein temporaeres Verzeichnis und prueft, dass der
  Default weiterhin `<Projektwurzel>/frontend/dist` ist.

## Verifikationsplan (alle Exit 0)

- `uv run pytest tests/unit/test_spa_static.py tests/unit/test_api_contract.py -q`
  = 26 passed (vorher 25; +1 neuer Test)
- `uv run ruff check backend tests scripts` = All checks passed!
- `uv run ruff format --check backend tests scripts` = 223 files already formatted
- `uv run mypy backend` = Success: no issues found in 104 source files

## Beleg der CWD-Unabhaengigkeit

Prozess mit `os.chdir(<Temp>)`; Standard und Aufloesung:

```
cwd      = C:\Users\...\AppData\Local\Temp
default  = C:\00_mldata\programming\OnlineFinanz\frontend\dist
exists   = True
resolved = C:\00_mldata\programming\OnlineFinanz\frontend\dist
is_abs   = True
```

## Abgrenzung

Nur `backend/finue/config.py`, `tests/unit/test_spa_static.py` und dieses
Artefakt geaendert. `SPEC.md` und die laufenden Welle-3-Dateien
(`tasks/T-122.md`, `pyproject.toml`, `uv.lock`, `queues.md`, `status.md`,
`runs/events.jsonl`) bleiben unangetastet. Kein erneutes `task-done`
(Task bereits `done`); kein Push.
