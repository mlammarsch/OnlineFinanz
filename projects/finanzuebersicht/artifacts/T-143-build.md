# T-143 Evidenz (M6 Welle 1): Auswahl-Aufloesung `GET /api/search/selection`

Task: T-143, Goal G-007, Risiko medium. Claim per `python hx.py task-set finanzuebersicht T-143 running`.
Arbeitsbaum: gemeinsam mit T-142 (E2E-Infrastruktur) und T-146 (Dialog/Toast) — nur eigene Dateien geaendert, kein Commit (Koordinator integriert).

## Umsetzung

Backend-Auswahlaufloesung fuer alle Treffer eines Filters mit denselben Suchparametern
wie `GET /api/search` (F-SEL-01, F-CON-02).

Geaenderte/neue Dateien:

- `backend/finue/services/search.py` (gemeinsamer Filterbaustein):
  - neue Dataclasses `SelectionEntry` (`id`, `version`, `amount_cents`, `currency`, `status`)
    und `SelectionResult` (`items`, `total_count`, `total_cents`, `truncated`);
  - `build_selection_select(query)` — dieselben Bedingungen/Sortierung wie
    `build_select`, nur die fuenf Auswahlspalten (portables SQLAlchemy, N-DB-01/F-SUC-06);
  - `run_selection(session, query, *, limit)` — schlanke Eintraege begrenzt auf
    `limit`, dazu `total_count`/`total_cents` der gesamten gefilterten Menge und
    `truncated = total_count > len(items)`.
  - Zusammengefuehrte Buchungen bleiben ueber `_conditions` ausgeschlossen (F-DUP-04).
- `backend/finue/api/search.py`:
  - Modelle `SelectionItem`/`SelectionResponse`;
  - Route `GET /api/search/selection` (nur lesend, `require_user` ueber den Router),
    dieselben Suchparameter wie `GET /api/search` (ohne `sort`/`direction`/`cursor`),
    optionales `limit` (Standard und Maximum `api_max_batch_size`).
- `tests/unit/test_search_selection.py` (neu): gleiche Treffermenge wie `/api/search`
  ueber alle Seiten, Eintragsform (ID/Version/Betrag/Waehrung/Status), Summe,
  `merged` fehlt, Grenze/`truncated` (auch Limit unter/ueber der Grenze), Scope
  account/group/all, 422 bei ungueltigem Bereich/Zeitraum, Laufzeit bei 100.000
  Buchungen (Marker `perf`, < 500 ms).
- `tests/unit/test_api_contract.py`: Vertragseintrag `/api/search/selection`
  (`lesen`, `is_list=True`, `limit`-Parameter vorhanden).
- `docs/api.md`: Abschnitt "Auswahl aufloesen" (Zweck Auswahl "Alle", Batch-Grenze,
  Antwortform, `truncated`).

Kein rohes SQL (nur SQLAlchemy-Ausdruecke), keine PIN-/Banklogik, keine Aenderung
ausserhalb T-143. Fremde Welle-Arbeit (T-142 `tests/e2e/**`, `scripts/validate.py`,
`tests/fixtures/fints_fake.py`; T-146 `frontend/**`, `docs/entwicklung.md`)
unangetastet.

## Verifikationsplan (exakt, Task-Datei)

| Befehl | Ergebnis |
|---|---|
| `uv run pytest tests/unit/test_search_selection.py tests/unit/test_api_contract.py -q` | **26 passed, 1 deselected** (6,3 s) |
| `uv run ruff check backend tests scripts` | **All checks passed!** |
| `uv run ruff format --check backend tests scripts` | **247 files already formatted** |
| `uv run mypy backend` | **Success: no issues found in 105 source files** |

## Zusatzbelege

- Vollstaendige Unit-Suite (Regression): `uv run pytest tests/unit -q` =
  **1673 passed, 1 skipped, 1 deselected** (232 s).
- Perf-Messung explizit (nicht Teil des Plans, Marker deselektiert):
  `uv run pytest tests/unit/test_search_selection.py -m perf -q -s` =
  **1 passed**, `PERF auswahl_1_begriff median=270.4ms max=367.5ms (5 Laeufe) OK`
  (Budget 500 ms, N-PERF-01, 100.000 Buchungen).

## Offene Befunde

- Geteilter Arbeitsbaum: `ruff check`/`mypy` laufen planweit und erfassen fremde,
  parallel entstehende Dateien (T-142/T-146). Zum Messzeitpunkt gruen; ein
  spaeterer Fremdstand kann den planweiten Lint rot machen.
- Kein Commit/Push durch den Builder; Integration durch den Koordinator.
