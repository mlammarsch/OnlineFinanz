# T-158 Build/Verifikation (M6 Import-Assistent III: Vorschau, Wiederherstellung, Import; F-IMP-06/07)

Risiko: low. Umsetzung im geteilten Arbeitsbaum auf `m6/develop` (geteilter
Arbeitsbaum; nur T-158-Dateien gestaged/committet, `handoff.md`/`improve.md`
bleiben uncommitted - Koordinator integriert).

## Neu/gefuellt (eigene Import-Dateien)

- `frontend/src/features/import/StepPreview.tsx`: Vorschau je Zeile
  (`POST /api/import/preview`) mit Status neu / bereits vorhanden /
  Verdachtsdublette und Zaehlern (F-IMP-06), Filter nach Status,
  Virtualisierung ab 40 Zeilen (`@tanstack/react-virtual`); die
  Wiederherstellungsoption erscheint nur, wenn die Datei Notiz, Kennzeichen oder
  externe Referenz traegt, und ist standardmaessig aus (F-IMP-07);
  Verdachtsdubletten sind nur ein Hinweis (Aufloesung M7).
- `frontend/src/features/import/StepResult.tsx`: fuehrt `POST /api/import/execute`
  aus und zeigt Laufstatus, Zaehler (neu/uebersprungen/Verdacht/fehlerhaft) und
  die Fehlerzeilen (F-IMP-06); "Fertig" schliesst den Assistenten.
- `tests/e2e/m6/test_import_preview.py`: 4 Browser-Tests:
  1. neue CSV - Vorschau, Zaehler, Zeilenstatus, Import, danach neu geladene
     Liste (Invalidierung, F-UI-07);
  2. Wiederholung derselben CSV - 0 neu, Zaehler "bereits vorhanden" 2, Filter
     nach Status (F-DUP-02);
  3. eigenes JSON mit Notiz/Kennzeichen - Wiederherstellungsoption erscheint,
     Standard aus, setzt vorhandene Buchung wieder her (F-IMP-07);
  4. CSV-Roundtrip Export (Standardprofil) -> Re-Import 0 neu (F-EXP-06).

## Geaendert (T-155-Dateien, nur eng notwendige Verdrahtung)

- `frontend/src/features/import/useImportWizard.ts`: nimmt `accountId` als
  Parameter; neu Vorschau-/Lauf-Zustand (`preview`, `run`), `token`,
  `loadPreview`, `executeImport`, `restoreAvailable`/`restoreExisting` samt
  `fileCarriesRestoreValues` (F-IMP-07) und die Invalidierung der vom Import
  betroffenen Abfragewurzeln ueber die geteilte `queryClient`-Instanz; `restart`
  setzt den neuen Zustand zurueck.
- `frontend/src/features/import/ImportWizard.tsx`: "Weiter" laedt beim Wechsel in
  die Vorschau die Klassifikation; bindet `StepPreview` und `StepResult` ein.

Nicht angetastet: `frontend/src/api/types.ts`, `frontend/src/api/keys.ts`,
`package.json`/Lockfile, Backend, T-157-Dateien.

## Verifikation (Plan, beide Exit 0)

- `python scripts/validate.py frontend` = bestanden (lint, typecheck, Vitest,
  build). Evidenz `artifacts/T-158-frontend.txt`.
- `uv run pytest tests/e2e/m6/test_import_preview.py -m e2e -q` = **4 passed**.
  Evidenz `artifacts/T-158-e2e.txt`.
- Zusatz: `uv run ruff check`/`format --check` der neuen E2E-Datei sauber.
