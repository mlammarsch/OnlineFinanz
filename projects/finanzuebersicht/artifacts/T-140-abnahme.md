# T-140 M5-Abnahme und Aufraeumen - Evidenz

Datum: 2026-11-29. Branch `m5/develop`, Ausgangsstand Commit `9b290d6` (M5-Integration
T-118/T-127). Ausfuehrender: builder (Kilo). Risiko medium; unabhaengige verifier-Pruefung
vor dem Merge nach `main` (DoD).

## 1. Integrierter Stand

- `9b290d6` "M5 Integration: T-118 Auftragsvorschau und T-127 Kontenliste" liegt vor; die
  M5-Tasks T-116..T-139 sind umgesetzt. T-118 und T-127 waren noch `running` und wurden
  in diesem Task finalisiert (ihre Verifikationsplaene liefen gruen, Evidenz
  `artifacts/T-118-verify-1795975213.json`, `artifacts/T-127-verify-1795975294.json`).
- Nach dem Abschluss ist T-140 der einzige nicht-terminale Task: `hx.py status` =
  pending=0, running=1, done=136, cancelled=4.

## 2. Abnahmeplan, Block fuer Block (jeder Befehl < 300 s)

| Block | Befehl | Ergebnis | Laufzeit |
|---|---|---|---|
| m3 | `python scripts/validate.py m3` | bestanden (m0..m3, u. a. 1660 unit passed) | 273,2 s |
| roundtrip | `python scripts/validate.py roundtrip` | bestanden (ROUNDTRIP_OK) | 2,6 s |
| perf | `python scripts/validate.py perf` | bestanden (100.000 Buchungen) | 32,5 s |
| concurrency | `python scripts/validate.py concurrency` | bestanden (3 Laeufe gruen) | 34,5 s |
| api-e2e | `python scripts/validate.py api-e2e` | bestanden (3 Laeufe gruen in 91,8 s) | 97,5 s |
| frontend | `python scripts/validate.py frontend` | bestanden (lint/typecheck/test/build) | 28,0 s |
| e2e | `python scripts/validate.py e2e` | bestanden (70 gesammelt, Desktop+Mobil) | 177,1 s |
| m5 (monolithisch, nur DoD) | `python scripts/validate.py m5` | bestanden (m0..m5) | 673,2 s |

`hx.py task-done` fuehrt die sieben Blockbefehle erneut aus; sie sind die massgebliche
Abnahme. Protokolle: `artifacts/T-140-{m3,roundtrip,perf,concurrency,api-e2e,frontend,e2e}.txt`,
`artifacts/T-140-m5.txt`.

## 3. Review-Checkliste AGENTS.md

- **Secrets**: keine `.env`/Schluessel/Private-Key-Dateien versioniert (`git ls-files`-Scan
  ohne Treffer ausser `tests/unit/test_sync_secrets.py`); keine `BEGIN ... PRIVATE KEY`.
- **Kein rohes SQL (N-DB-01)**: `backend/` nutzt ausschliesslich SQLAlchemy-Core/ORM
  (`select(...)`, `delete(...)`, `session.execute(select(1))`). Einzige String-SQL sind
  `PRAGMA`-Aufrufe (SQLite-Verbindungsaufbau `db/engine.py`, Migrations-`PRAGMA
  foreign_keys`). Keine `SELECT`/`INSERT`/`UPDATE`-Literalstrings.
- **Keine Kategorien/Ueberweisungen**: `kategorie`/`category` erscheint nur als
  *abgelehntes* Mapping-Zielfeld (`services/mapping.py`, `services/csv_detect.py`); kein
  `transfer`. Im Frontend keine Reste.
- **FinTS nur lesend**: Block `m3` Read-only-Guard gruen (`FINTS_READONLY_OK dateien=105
  verbotene_namen=14`); keine schreibenden Geschaeftsvorfaelle.
- **Tokens/Touch (F-DES-09, F-DES-07, N-SEC-05)**: neuer Guard-Test
  `tests/unit/test_frontend_review_guard.py` - keine Hex-/rgb()-Literale und keine
  `px`-Literale in `frontend/src` ausser `styles/tokens.css` (Medienabfragen ausgenommen),
  Symbole nur aus `lucide-react`, keine `http(s)://`-Ziele ausser dem SVG-Namensraum.
  `frontend/src/styles/contrast.test.ts` prueft Tokens/Touch-Masse (F-MOB-01..04).
- **Keine Hover-only-Funktion (F-MOB-09)**: bedienbare Elemente sind im Touch-Modus
  sichtbar (z. B. Umschalter `GroupCard`, Info-Schaltflaeche `AccountsHeader`).
- **API-Vertrag / `require_user`**: alle Fachrouter tragen
  `dependencies=[Depends(require_user)]` (Konvention T-088); Vertragstest
  `tests/unit/test_api_contract.py` gruen.
- **Keine unbegrenzten Abfragen**: Seiten-, Zeitraum- und Laufzeitgrenzen
  (`export_max_rows`, Keyset-Pagination); `perf`-Block gruen.
- **E2E Desktop 1440x900 und Mobil 390x844 Touch**: `tests/e2e/conftest.py` liefert
  `desktop_page` (1440x900) und `mobile_page` (390x844, `has_touch`, `is_mobile`); Block
  `e2e` gruen.

## 4. Anforderungs-IDs (DoD)

`tests/unit/test_requirement_refs.py` um die M5-IDs erweitert (F-DES-01..11, F-UI-01..07,
F-AUF-01..03/05, F-DET-01, F-MOB-01..06/09/12/15). Da M5 ein Frontend-Milestone ist,
durchsucht der Meta-Test jetzt zusaetzlich die Vitest-Tests `frontend/src/**/*.test.ts(x)`.
Die beiden IDs ohne Frontend-Testbezug (F-DES-07 Symbole, F-DES-09 Tokens) sind ueber den
neuen Guard-Test belegt. Meta-Test gruen (im m1-unit-Block).

## 5. Abgrenzung M6/M7 (nicht vorweggenommen)

- Router kennt nur `/`, `/konten/...`, `/gruppen/...`, `/design`,
  `/einrichten/fints|offline`, `/wiederherstellen` (letztere als `SetupPlaceholder` mit
  Klartext "folgt in einer spaeteren Version", M7/M8). Kein Suchfeld, keine Filterleiste,
  keine Auswahlleiste/Batch, kein Sync-Symbol, kein TAN-Dialog, kein Import-/Export-Dialog,
  kein Konfliktdialog mit beiden Staenden, keine Kontenpflege, kein Web-App-Manifest.
- Nahtstellen nur vorbereitet und in `handoff.md` ("M6-Anschlusspunkte") dokumentiert:
  Auswahl/Batch, Suche/Filter, Sync-UI/TAN (SSE nur zur Invalidierung), Konfliktdialog
  (`ConflictError.current`).

## 6. In diesem Task behobene Aufraeum-Befunde

1. **`m0: hx.py status` Exit 1** (blockierte `m3`): `improve.md` enthielt das Zeichen
   U+2716; `hx.py status` schreibt die Improve-Queue auf die cp1252-Konsole und brach mit
   `UnicodeEncodeError` ab. Der Eintrag nennt das Zeichen jetzt als "U+2716-Kreuzsymbol";
   `hx.py status` = Exit 0. (Der zugrunde liegende Kodierungspunkt der hx/validate-Ausgabe
   bleibt als Improve-Eintrag offen.)
2. **axe-core-Verstoss auf `/` (F-DES-11)**: Die mit T-127 integrierte `GroupCard` rendert
   die Mitglieder als `<AccountCard>` (`<a>`) direkt in einem `<ul>` (Radix-Collapsible).
   axe-Regel "list" (serious). Fix: jedes Mitglied in `<li className="list-none">` gekapselt
   (`frontend/src/features/accounts/GroupCard.tsx`). Cross-Task-Regression aus der
   Integration T-133 (Designpruefung) x T-127 (Kontenliste); von der M5-Abnahme aufgedeckt.
3. **Formatdrift vierer M5-E2E-Dateien**: `ruff format --check backend tests scripts` rot
   (`test_detail_pane.py`, `test_group_view.py`, `test_orders_section.py`,
   `test_touch_navigation.py`). Formatiert; Formatcheck gruen.
4. **e2e-Block ueber dem Harness-VERIFY_TIMEOUT**: 70 E2E-Tests starten je Test einen
   Uvicorn-Prozess; ein einzelner Lauf dauerte 400,7 s (> 300 s). `check_e2e` in
   `scripts/validate.py` faehrt die Testdateien jetzt in `E2E_PARALLEL_GROUPS = 3`
   gleichzeitigen Gruppen (vorab ein sequenzieller Warmlauf fuer den einmaligen
   Frontend-Bau). Abdeckung unveraendert (70 Tests), Laufzeit 177,1 s. Nur Standardbibliothek
   (`concurrent.futures`), Stufe-Guard `test_validate_stage_m5.py` gruen.

## 7. Dokumentation und Konfiguration

- `docs/design.md` aktuell (Abschnitt 11 Kontenliste T-127, volle IBAN gemaess
  Owner-Freigabe); `docs/entwicklung.md` um den Frontend-Launch ergaenzt.
- `.vscode/launch.json` um "Frontend (npm run dev)" ergaenzt (N-OPS-01); gesichert durch
  `tests/unit/test_vscode_config.py`.
- `handoff.md` um die M6-Anschlusspunkte (Auswahl, Suche, Sync-UI, Konfliktdialog) erweitert.

## 8. Grenzen

- SPEC.md unveraendert (nicht im T-140-Scope; die vorhandene F-KTO-01-Aenderung bleibt
  uncommitted wie von der Integration vorgesehen).
- Keine Fremddateien ausserhalb M5; kein Merge nach `main` (approvalspflichtig); kein Push.

## 9. Geaenderte Dateien dieses Tasks

- `scripts/validate.py` (paralleler e2e-Block)
- `frontend/src/features/accounts/GroupCard.tsx` (axe-Fix)
- `tests/e2e/test_design_checks.py` (axe-Diagnose um node.html/failureSummary)
- `tests/e2e/test_{detail_pane,group_view,orders_section,touch_navigation}.py` (Format)
- `tests/unit/test_requirement_refs.py` (M5-IDs, Frontend-Testquellen)
- `tests/unit/test_frontend_review_guard.py` (neu: F-DES-07/09/N-SEC-05)
- `tests/unit/test_vscode_config.py` (Frontend-Launch)
- `.vscode/launch.json`, `docs/entwicklung.md`
- Harness: `status/queues/handoff/improve/knowledge/FAILURE/events`, `tasks/T-118,T-127,T-140`
- Evidenz: `artifacts/T-140-*.{md,txt}`, `artifacts/T-118-verify-*.json`,
  `artifacts/T-127-verify-*.json`, aktualisierte `M5-*.png`
