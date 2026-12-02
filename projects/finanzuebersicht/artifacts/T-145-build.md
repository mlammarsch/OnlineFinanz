# T-145 Bau- und Verifikationsnachweis

Task: M6 Frontend-Grundlagen - Ansichtszustand in der URL, API-Typen und
Einschubdateien fuer Toolbar und Suche (G-007, Risiko low).

## Umfang (geaenderte/angelegte Dateien)

Angelegt:
- `frontend/src/features/view/useViewParams.ts` - Ansichtszustand (`q`, `period`,
  `from`, `to`, `checked`, `reconciled`, `with_note`, `sort`, `direction`,
  `scope`) als URL-Query; reine `parseViewState`/`serializeViewState` (Standard
  `period=365`, `sort=date`, `direction=desc`), Hook `useViewParams` (Tippen mit
  `replace`, Filterwechsel als neuer Verlaufseintrag).
- `frontend/src/features/view/useViewParams.test.ts` - Vitest der reinen
  Funktionen (Defaults, gueltige Werte, Verwerfen unbekannter Werte, Roundtrip).
- `frontend/src/features/toolbar/ListToolbar.tsx` - leerer Einschub (rendert
  `null`), gefuellt von T-147.
- `frontend/src/features/search/SearchResults.tsx` - leerer Einschub (rendert
  `null`), gefuellt von T-148.
- `tests/e2e/m6/test_view_state.py` - Browser-E2E des URL-Zustands (3 Tests).

Geaendert:
- `frontend/src/api/types.ts` - alle M6-Typen auf einmal (Suche/Selection,
  Abstimmung, Batch inkl. `BatchOutcome`, Export-Request/-Profile, Import
  detect/preview/execute/templates/runs, Sync start/job/runs, Bankzugaenge samt
  Discovery/Anlage); bestehende `android`-Typen unveraendert.
- `frontend/src/api/keys.ts` - Query-Keys fuer `search` (list/selection),
  `reconciliation` (account/group), `transactions.batch`, `exportProfiles`,
  `imports` (runs/templates/template), `sync` (job/runs), `bankAccesses`.
- `frontend/src/routes/TransactionsPane.tsx` - bindet `ListToolbar` unter dem
  Kopf ein; zeigt `SearchResults` statt der Tagesliste, sobald `q` gesetzt ist
  oder `sort`/`direction` vom Standard abweicht; Route `/suche` (scope all).
- `frontend/src/app/router.tsx` - Route `/suche` auf die Shell; `/suche`
  aktiviert den Buchungsbereich (`onSearch`).
- `frontend/src/features/transactions/useTransactionList.ts` - reicht
  `period`/`from`/`to`/`checked`/`reconciled`/`with_note`/`q` aus
  `useViewParams` durch (reine Funktion `listParamsFromView`); Query-Key und
  Anfrage tragen die Parameter.
- `frontend/src/features/transactions/useTransactionList.test.ts` - Vitest fuer
  `listParamsFromView` ergaenzt.
- `projects/finanzuebersicht/decisions.md` - Entscheidungszeile T-145.

Nicht angetastet: `package.json`/`package-lock.json` (keine Aenderung),
`frontend/src/app/providers.tsx` und `routes/DetailPane.tsx` (T-146-Stand),
keine M7-Funktion.

## Verifikationsplan (DoD)

```
python scripts/validate.py frontend
```

Ergebnis (Exit 0, `artifacts/T-145-frontend.txt`):
`node_modules vorhanden, npm ci uebersprungen; lint, typecheck, test, build
bestanden`. Vitest: **15 Dateien, 112 Tests** (vorher 14/101; +2 Datei/11 Tests
moeglich aus `useViewParams.test.ts` + `listParamsFromView`).

## Ergänzende Nachweise

- `artifacts/T-145-e2e-m6.txt`:
  `uv run pytest tests/e2e/m6/test_view_state.py -m e2e -q` = **3 passed**
  (14,8 s). Prueft Deep-Link (`period=90&checked=true` erreicht die Listen-API),
  Umschalten flach/Tagesliste und die Route `/suche`; keine fremden Anfragen,
  keine Konsolenfehler.

## Offener Befund (Integration, nicht in der DoD-Dateiliste)

Der DoD-Standardzeitraum `period=365` (F-SUC-04) blendet den Demo-Bestand aus:
`backend/finue/demo.py` legt Buchungen auf `DEMO_BASE_DATE = 2024-01-01` plus
0..364 Tage, liegt also ausserhalb der letzten 365 Tage. Die M5-Browser-E2E-Tests
oeffnen Konten ohne Zeitraumparameter und erwarten den Demo-Bestand; mit dem
neuen Standard sind die Tageslisten leer.

Nachweis: `artifacts/T-145-befund-period-demo.txt` -
`tests/e2e/test_transactions_pane.py::test_kopf_vormerkungen_und_tagesgruppen`
schlaegt fehl ("Noch keine Buchungen"); die UI zeigt den Leerzustand. Betroffen
sind alle M5-E2E-Tests, die `/konten/{id}` oder `/gruppen/{id}` ohne
`?period=all` oeffnen (u. a. `test_transactions_pane`, `test_group_view`,
`test_row_markers`, `test_m5_desktop_flow`).

Die Ursache ist der Widerspruch zwischen dem fixen Demo-Basisdatum und dem
Standardzeitraum, nicht T-145 selbst: T-147/T-148 erwarten denselben Standard
(365 fuer die Tagesliste). Die Behebung liegt ausserhalb der T-145-Dateiliste
(Demo-Basisdatum relativ zu "heute" fuehren oder die M5-E2E-Navigation um
`?period=all` ergaenzen) und ist als Improve-Eintrag erfasst; die Welle-2-/
Milestone-Integration muss sie vor der Abnahme (T-161) aufloesen.

## Hinweis zum geteilten Arbeitsbaum

`frontend/src/app/providers.tsx` und `routes/DetailPane.tsx` tragen den
integrierten T-146-Stand und wurden unangetastet gelassen. Die Verifikation lief
gegen den integrierten Baum (lint/typecheck/Vitest/build gruen).
