# T-141 Evidenz: Kontenliste und FinTS-Assistent liefern die volle IBAN (F-KTO-01)

## Umfang

Owner-Freigabe 2026-11-29 (SPEC F-KTO-01: Kontenliste zeigt die IBAN, nicht
maskiert). Umgesetzt:

- `GET /api/accounts` liefert je Konto zusätzlich `iban` (volle IBAN, ohne
  Leerzeichen) neben dem unveränderten `iban_masked`.
- Kontoliste des FinTS-Anlage-Assistenten (`POST /api/bank-accesses/{id}/accounts`,
  Feld `created`): `CreatedAccountView` trägt jetzt ebenfalls `iban`.
- Ohne IBAN sind `iban` und `iban_masked` `null`.
- `services.accounts.mask_iban` unverändert; keine Migration.

## Geänderte Dateien

- `backend/finue/api/accounts.py`: `AccountSummary` trägt `iban` (volle IBAN,
  normalisiert), `AccountDetail` erbt es; Helfer `_full_iban`; Modul-Docstring.
- `backend/finue/api/bank_accesses.py`: `CreatedAccountView.iban`; `_created_dto`.
- `docs/api.md`: Abschnitt "IBAN-Darstellung (F-KTO-01)" (nur eigener Hunk;
  parallel begonnene T-117-Hunks in derselben Datei wurden nicht gestaged).
- `tests/unit/test_accounts_api.py`: Listen-Test auf volle IBAN umgestellt
  (`/api/accounts`), neue Tests "ohne IBAN -> null" und "Leerzeichen entfernt".
- `tests/unit/test_fints_wizard.py`: Assistenten-Test prüft `iban` und
  `iban_masked` in `created`.

## Commit

- `ccb4ba3` "M5 T-141: Kontenliste und FinTS-Assistent liefern volle IBAN
  (F-KTO-01)" (5 Dateien, 82 +/21 -). Hunk-weises Staging in `docs/api.md`
  (Index-Blob = HEAD + eigener Hunk), da im geteilten Arbeitsbaum parallele
  Welle-Builder (T-116/T-117) dieselbe Datei bearbeiten.

## Verifikationsplan (low risk, alle Exit 0)

| # | Befehl | Ergebnis |
|---|---|---|
| 1 | `uv run pytest tests/unit -q -k account` | 97 passed, 1519 deselected |
| 2 | `uv run pytest tests/unit/test_api_contract.py -q` | 13 passed |
| 3 | `uv run ruff check backend tests scripts` | All checks passed |
| 4 | `uv run ruff format --check backend tests scripts` | 221 files already formatted |
| 5 | `uv run mypy backend` | Success: no issues found in 103 source files |

Zusatzbeleg (nicht Teil des Plans): `uv run pytest tests/unit -q` =
1615 passed, 1 skipped; gezielt `test_api_contract.py` + `test_fints_wizard.py`
+ `test_accounts_api.py` = 56 passed.

## Abgrenzung / Risiko

- `services.accounts.mask_iban` unverändert; keine Migration; keine weiteren
  Endpunkte (Discovery-Konten des Assistenten trugen die volle `iban` bereits).
- Keine Secrets in Code, Tests oder Fixtures; Test-IBANs sind frei erfunden (D8).
- Risiko low: Abschluss nach grünem Verifikationsplan ohne separaten Verifier.
- Der planweite `ruff format --check` war zwischenzeitlich rot nur durch die
  unfertige Fremddatei `backend/finue/services/dev.py` (T-117) im geteilten
  Arbeitsbaum; zum Prüfzeitpunkt formatiert und daher grün.
