# T-142 M6 E2E-Infrastruktur – Build- und Evidenzbericht

Task: T-142 (G-007, M6 Welle 1, Risiko low), DEV-Branch `m6/develop`.
Nur Testinfrastruktur und `scripts/validate.py`; keine Produktionsfachlogik,
keine Secrets, keine echten Zugangsdaten (D8, N-SEC-01/02).

## Geaenderte/neue Dateien

| Datei | Aenderung |
|---|---|
| `scripts/validate.py` | Block `e2e-m6` in `BLOCKS`, `STAGE_M6 = [E2E_M6_CHECK]` in `IMPLEMENTED`, `check_e2e_m6`, `E2E_M6_DIR`, `_e2e_plan`, `_run_e2e_block`; `check_e2e` refaktoriert und um `--ignore=tests/e2e/m6` ergaenzt |
| `tests/unit/test_validate_stage_m6.py` | neu: 7 Tests analog `test_validate_stage_m5.py` |
| `tests/e2e/app_factory.py` | neu: Uvicorn-Fabrik mit Fake-FinTS-Client (eine Instanz je Prozess), liest `FINUE_E2E_DATA_DIR`/`FINUE_E2E_SCRIPT`/`FINUE_DEV_MODE` |
| `tests/e2e/conftest.py` | Server-Fixture indirekt parametrisierbar (`dev_mode` an/aus, Fake-Skript); Fixture `demo_bank_access` (store_pin wahlweise); Konsolenwaechter mit opt-in-409-Freigabe (`allow_conflict_console`, `ConsolePolicy`) |
| `tests/e2e/m6/test_m6_smoke.py` | neu: 4 Tests (Fake-Server + Startseite, Fake-Kontenabruf, dev_mode aus ohne Demo-Aktion, 409-Freigabe) |
| `tests/fixtures/fints_fake.py` | Skripte `app_tan` (App-Freigabe) und `bank_error` (Code 9000 mit Klartext) ergaenzt und registriert |
| `tests/unit/test_fints_fake.py` | `app_tan`/`bank_error` in Pflichtmenge; 2 fokussierte Tests |
| `docs/entwicklung.md` | Abschnitt "E2E-Tests M6 (Interaktion)" mit Block `e2e-m6` |

## Verifikationsplan (alle Exit 0)

| Befehl | Ergebnis |
|---|---|
| `python scripts/validate.py e2e-m6` | `[OK] e2e-m6: 4 gesammelt; M6 gruen (1 Warmlauf + 0 parallele Gruppen)` |
| `uv run pytest tests/unit/test_validate_stage_m6.py -q` | 7 passed |
| `uv run ruff check backend tests scripts` | All checks passed! |
| `uv run ruff format --check backend tests scripts` | 249 files already formatted |

## Zusaetzliche Nachweise

- `python scripts/validate.py e2e` (M5-Regression, Server jetzt ueber die Fabrik):
  `[OK] e2e: 71 gesammelt; Desktop und Mobil gruen (1 Warmlauf + 3 parallele Gruppen)`.
- `--ignore` wirkt: `pytest -m e2e tests/e2e --collect-only` = 75 (mit m6);
  mit `--ignore=tests/e2e/m6` = 71 (m6 beitraegt genau 4).
- `uv run pytest tests/unit -q` = 1684 passed, 1 skipped, 1 deselected (keine Regression).
- `python scripts/validate.py --list m6` = Exit 0, weist den Check `e2e-m6` aus.

## Offene Befunde / Hinweise

- Der E2E-Server laeuft jetzt ueber `tests.e2e.app_factory:create_app` statt
  `finue.main:app`. Alle M5-Browser-Tests blieben gruen (71/71).
- `app_tan` liefert die App-Freigabe bei der naechsten lesenden Abfrage
  (decoupled, ohne TAN-Wert); das deckt den M6-TAN-Dialog (T-153) ab.
- Kein Push, kein Commit (Integration durch den Koordinator).
