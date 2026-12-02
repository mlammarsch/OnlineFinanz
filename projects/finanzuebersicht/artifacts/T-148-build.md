# T-148 Evidenz - M6 Suchtreffer (flache Liste, Sortierung, Bereich, Summe)

Task: T-148 (M6 Welle 3), Risiko low, Goal G-007.
Anforderungen: F-SUC-01..06, F-UI-06, F-DET-01.

## Umfang

Neu/gefuellt unter `frontend/src/features/search/`:

| Datei | Inhalt |
|---|---|
| `useSearch.ts` | reine Funktionen `effectiveScope`/`searchParamsFromView`; `useInfiniteQuery` auf `queryKeys.search.list` (Keyset, `next_cursor`) |
| `SearchRow.tsx` | Zeile wie `TransactionRow`: Checkbox-Platz (T-150), Statusmarke, Buchungsdatum, Kontokennzeichnung (`useAccounts`), Zweck, Betrag; Klick oeffnet Detail |
| `SortMenu.tsx` | sechs Kombinationen Datum/Betrag/Gegenpartei ab/auf (F-SUC-05); Feld+Richtung atomar in die URL |
| `ScopeSwitch.tsx` | Alle Konten / Dieses Konto / Diese Gruppe (F-SUC-03) |
| `SearchResults.tsx` | Kopf mit Trefferzahl + Summe (`total_count`/`total_cents`, F-SUC-06); virtuelles Scrollen, `getItemKey`=Buchungs-ID; Leerzustand "Keine Treffer" mit "Zeitraum erweitern" (`period=all`, F-UI-06) |

`frontend/src/api/types.ts` und `api/keys.ts` unveraendert (T-145-Stand genutzt). Fremde Dateien
(T-147 `features/toolbar/ListToolbar.tsx`, T-149 `features/transactions/TransactionsHeader.tsx`)
nicht angefasst. `package.json`/Lockfile unveraendert.

Neu: `tests/e2e/m6/test_search_results.py` (Block `e2e-m6`, 7 Tests; Requirement-IDs im Namen).

## Verifikation (Verifikationsplan)

- `python scripts/validate.py frontend` -> **bestanden, Exit 0**
  (lint, typecheck, Vitest 16 Dateien/121 Tests, build). Evidenz `artifacts/T-148-frontend.txt`.
- `uv run pytest tests/e2e/m6/test_search_results.py -m e2e -q` -> **7 passed**, Exit 0
  (39 s nach Warmlauf). Evidenz `artifacts/T-148-e2e-m6.txt`.
  - `test_textsuche_und_verknuepft_f_suc_01`: UND-Verknuepfung ("Miete Suchtest" = 1, "Suchtest" = 3);
    Checkbox-Platz vorhanden.
  - `test_betragssuche_beide_vorzeichen_f_suc_02`: `48,83` = 2 Treffer, `-48,83` = 1.
  - `test_sortierwechsel_f_suc_05`: Sortiermenue wechselt Reihenfolge und URL.
  - `test_bereich_alle_konten_gegen_konto_f_suc_03`: alle Konten (3) vs. "Dieses Konto" (2).
  - `test_leerzustand_und_zeitraum_erweitern_f_ui_06`: 0 Treffer -> `period=all` -> 2 Treffer.
  - `test_summe_und_trefferzahl_wie_api_f_suc_06`: Kopf = API (`total_count` 3, `total_cents` -6894).
  - `test_klick_oeffnet_detail_f_det_01`: Zeilenklick oeffnet `/konten/{id}/buchung/{id}`.

Einzelpruefungen waehrend der Arbeit: `npx eslint src/features/search/*` Exit 0; `npm run typecheck`
Exit 0; `npm run test` 121 passed; `npm run build` Exit 0.

## Befund (dokumentiert, nicht behoben)

Der T-145-Befund bestaetigt sich: Der fixe Demo-Bestand (`backend/finue/demo.py`,
`DEMO_BASE_DATE = 2024-01-01`) liegt ausserhalb des ab M6 gueltigen Standardzeitraums
`period=365` (F-SUC-04) und ist ueber die Oberflaeche mit Standardzeitraum unsichtbar.
Die T-148-E2E umgeht das innerhalb des Tasks, ohne die Ursache zu beheben: die Fixture
importiert ueber die echte Import-Schnittstelle (F-IMP-04) Buchungen mit relativen
Buchungstagen (heute minus N Tage) und prueft den Leerzustand ueber die 2024er
Demo-Doppelbuchung mit "Zeitraum erweitern" (`period=all`). Loesung vor T-161
(Improve-Eintrag T-148; T-147/T-149 ebenfalls betroffen).

Kein Commit (Koordinator integriert).
