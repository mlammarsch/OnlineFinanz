# T-144 Build/Evidenz: Bankzugaenge lesend auflisten und Sync-Ereignis-Nutzlast

Status: umgesetzt, Verifikationsplan gruen. Kein Commit (Koordinator integriert).

## Umfang

1. **`GET /api/bank-accesses`** (F-SYN-01/08, F-MCP-11): lesende Liste je
   Zugang mit den sicheren Feldern `id`, `name` (Bankname), `bank_id`,
   `bank_name`, `blz`, `store_pin`, `has_stored_pin`, `account_ids` (aktive
   FinTS-Konten) und `version`. Paginiert (`limit`, `cursor`,
   `{items, next_cursor}`). **Kein** PIN, **keine** Benutzerkennung, **keine**
   Dialogdaten (N-SEC-01..03).
2. **Sync-Ereignis-Nutzlast** (F-SYN-04, F-CON-04, N-SEC-02/03): `sync.status`,
   `sync.tan_required` und `sync.tan_answered` tragen jetzt `job_id` und
   `bank_access_id` (vorher `job`/`bank_access`). `sync.status` traegt weiter den
   `status`-Wert. **Kein** Challenge-Text, **keine** TAN, **keine** PIN im
   Ereignis; die Challenge holt die UI ueber `GET /api/sync/jobs/{job_id}`.

## Geaenderte Dateien

- `backend/finue/services/bank_access.py`: `BankAccessOverview` (Dataclass),
  `list_access_overviews` (Zugang + aktive FinTS-Konten in **einer** Abfrage,
  kein N+1), `_active_fints_account_ids` (nur `source='fints'`, `active`),
  `list_accesses(*, limit=...)`, Helfer `_checked_limit`.
- `backend/finue/api/bank_accesses.py`: DTOs `BankAccessListView`/
  `BankAccessListResponse`, `_access_list_dto`, `_page`, Route
  `GET /api/bank-accesses` (Router bringt `prefix="/api"` und `require_user`
  selbst mit, D10/T-088).
- `backend/finue/services/sync_runner.py`: `_on_registry_event` emittiert
  `job_id`/`bank_access_id` statt `job`/`bank_access`.
- `tests/unit/test_api_contract.py`: Vertragseintrag `/api/bank-accesses` um
  `GET` und `is_list=True` erweitert. (T-143-Zeilen unveraendert.)
- `tests/unit/test_sync_api.py`: bestehende Nutzlast-Asserts auf `job_id`/
  `bank_access_id` gezogen (kein Logikwechsel).
- `docs/api.md`: neuer Abschnitt "Bankzugaenge lesen" (Routentabelle + DTO) und
  aktualisierte Ereignis-Nutzlasten (`job_id`/`bank_access_id`).
- Neu: `tests/unit/test_bank_access_list.py` (5 Tests),
  `tests/unit/test_sync_event_payload.py` (1 integrativer Test).

## Tests (Felder, PIN-Bedarf, Leckage, Sync-Ereignisse)

`tests/unit/test_bank_access_list.py`

- `test_liste_liefert_die_geforderten_felder`: exakte Feldmenge, Werte.
- `test_store_pin_false_und_true_kennzeichen`: `store_pin`/`has_stored_pin`
  fuer `store_pin=true` (mit PIN) und `store_pin=false`.
- `test_account_ids_nur_aktive_fints_konten`: archiviertes FinTS-Konto (F-KTO-06)
  und Datei-Konto fehlen.
- `test_leckagescan_ohne_pin_tan_und_benutzerkennung`: Antwort ohne PIN-/TAN-/
  Login-Marker und ohne `login_name`/`pin_encrypted`.
- `test_limit_und_cursor`: Paginierung (F-MCP-11).

`tests/unit/test_sync_event_payload.py`

- `test_sync_ereignisse_tragen_ids_ohne_challenge_und_tan`: integrativer Lauf
  ueber Fake-FinTS bis `erfolgreich`; je Ereignistyp exakt die Schluessel
  `{job_id, bank_access_id}` bzw. `{job_id, bank_access_id, status}`; kein
  `challenge`/`tan`/`pin`; Marker nicht in der serialisierten Nutzlast; die
  Challenge liegt am Job (`GET /api/sync/jobs/{job_id}`), nicht im Ereignis.

## Verifikationsplan (Exit 0, exakt)

1. `uv run pytest tests/unit/test_bank_access_list.py tests/unit/test_sync_event_payload.py tests/unit/test_api_contract.py -q`
   -> **19 passed**.
2. `uv run ruff check backend tests scripts` -> **All checks passed!**
3. `uv run ruff format --check backend tests scripts` -> **251 files already formatted**.
4. `uv run mypy backend` -> **Success: no issues found in 105 source files**.

Zusatz-Regression: `uv run pytest tests/unit -q` -> **1690 passed, 1 skipped,
1 deselected** (kein Fehlschlag).

## Review-Checkliste (Auszug)

- Kein rohes SQL (N-DB-01): nur SQLAlchemy-`select`/ORM.
- Keine Secrets: nur Kennzeichen (`store_pin`/`has_stored_pin`), nie
  Chiffretext, PIN, TAN oder Benutzerkennung.
- Keine echten Bankzugriffe (D8): Fakes/frei erfundene Werte.
- Listenroute mit `limit`; Vertragstest deckt die neue Route ab; `require_user`
  ueber den Router.

## Offene Befunde

- `name` des Zugangs entspricht dem Banknamen (ein Zugang fuehrt keinen eigenen
  Namen); `name` und `bank_name` sind damit derzeit gleich. Falls ein eigener
  Zugangsname benoetigt wird, waere ein Modellfeld noetig (eigener Task).
- Die Benutzerkennung wurde bewusst **nicht** ausgeliefert (DoD: "nur wie
  bereits in `BankAccessView`" = Obergrenze; Task-Vorgabe "ohne
  Benutzerkennung"). Falls die Sync-Auswahl mehrerer Zugaenge derselben Bank die
  Kennung braucht, in T-151/T-153 entscheiden.
- T-143 (`GET /api/search/selection`), T-142 und T-146 unangetastet; nur
  `docs/api.md`/`test_api_contract.py` teilen sich Dateien mit T-143 (hunkweise,
  keine T-143-Zeile veraendert).
