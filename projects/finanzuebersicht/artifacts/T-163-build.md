# T-163 Build-Evidenz

Task: M7 Backend - Badge ungepruefter Buchungen (F-KTO-09) und
Auftrags-Uebersicht mit Monatssummen (F-AUF-06). Risiko medium.

## Aenderungsumfang

Backend (Produktion):

- `backend/finue/services/accounts.py`: neu `unchecked_counts_by_account`
  (eine gruppierte Abfrage, kein N+1; `checked=false` und `merged=false`),
  `GroupSummary.unchecked_count`, Zaehlung in `list_groups`.
- `backend/finue/api/accounts.py`: `AccountSummary.unchecked_count`; die
  Listenroute zaehlt in einer Abfrage ueber alle Konten, die Detail- und
  Schreib-Routen ueber `_unchecked_count` (Einzelkonto).
- `backend/finue/api/groups.py`: `GroupView.unchecked_count`.
- `backend/finue/services/standing_orders.py`: F-AUF-06 - Konstanten
  `DEFAULT_OVERVIEW_MONTHS` (12), `MIN/MAX_OVERVIEW_MONTHS` (1/24),
  `MAX_EXECUTIONS_PER_MONTH` (100); Dataclasses `OverviewExecution`,
  `OverviewCurrencyTotal`, `OverviewMonth`, `OrdersOverview`; Funktionen
  `resolve_overview_months`, `orders_overview` (auf Basis `execution_dates`,
  nur aktive FinTS-Konten, eine Auftragsabfrage) und Helfer.
- `backend/finue/api/standing_orders.py`: `GET /api/standing-orders/overview`
  mit DTOs; `months` ausserhalb 1..24 -> 422 `validation_error`; rein lesend.

Doku und Vertrag:

- `docs/api.md`: Badge-Abschnitt (F-KTO-09, inkl. Ereignisname
  `transaction.changed`), Route und Abschnitt zur Auftrags-Uebersicht (F-AUF-06).
- `projects/finanzuebersicht/decisions.md`: zwei Entscheidungen (Vormerkungen im
  Badge; Monatsuebersicht/Vorzeichen/Begrenzung).
- `tests/unit/test_api_contract.py`: Vertragseintrag fuer
  `/api/standing-orders/overview`.

Tests:

- neu `tests/unit/test_unchecked_badge.py` (Konto, Gruppe, merged, Vormerkung,
  archiviert, kein N+1 ueber die Zahl der `transaction`-Abfragen).
- neu `tests/unit/test_orders_overview.py` (Monatsgrenzen, mehrere Waehrungen,
  befristete Auftraege, Zeitraumgrenzen 1..24, begrenzte Zeilenzahl, nur
  lesend; F-AUF-06 im Namen).

## Verifikationsplan (Exit 0)

- `uv run pytest tests/unit/test_unchecked_badge.py tests/unit/test_orders_overview.py -q`
  = 13 passed
- `python scripts/validate.py perf` = bestanden (Suche/Liste/Gruppe unter Budget)
- `uv run pytest tests/unit/test_api_contract.py -q` = 13 passed
- `uv run ruff check backend tests scripts` = All checks passed
- `uv run ruff format --check backend tests scripts` = 271 files already formatted
- `uv run mypy backend` = Success: no issues found in 105 source files

Ergaenzend: `uv run pytest tests/unit -q` = 1721 passed, 1 skipped.

Rohausgaben: `T-163-tests.txt`, `T-163-lint.txt` (dieses Verzeichnis).

## Risiken / Blocker

- Kein Blocker. Medium-Risiko: unabhaengige Verifier-Pruefung steht aus; kein
  `task-done`.
- Der Ereignisname `transaction.changed` ist im Bestand (T-108) bereits
  vorhanden; die UI-Zuordnung (`frontend/src/api/events.ts`) invalidiert
  `accounts`/`groups` daraus. Der eigentliche Badge-Consumer entsteht in T-167/T-178.
