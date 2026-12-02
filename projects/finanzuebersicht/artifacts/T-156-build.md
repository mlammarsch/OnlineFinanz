# T-156 Build/Verifikation (M6 Import-Assistent II: Zuordnung und Vorlagen, F-IMP-03/05)

Risiko: low. Umsetzung im geteilten Arbeitsbaum auf `m6/develop` (kein Commit;
Koordinator integriert).

## Neu/gefuellt (eigene Import-Dateien)

- `frontend/src/features/import/mappingModel.ts`: reines Zuordnungsmodell
  (`TARGET_FIELDS` identisch zum Server, **kein** Kategorie-Zielfeld;
  `validateMapping` fuer Pflichtfelder Buchungstag/Betrag; `toMappingRequest`
  fuer Einzelbetrag und Soll/Haben samt `invert_sign`; `mappingFromTemplate` zum
  Einlesen von Vorlagen; `sourceOptions` fuer CSV-Kopfzeile bzw. `spalte_N`;
  `describeMapping` fuer den Konfliktdialog). Fremdes JSON: Punkt-Pfade werden
  unveraendert durchgereicht.
- `frontend/src/features/import/mappingModel.test.ts`: Vitest (Validierung,
  Soll/Haben, Vorzeichenumkehr, Punkt-Pfad, Vorlagen-Roundtrip).
- `frontend/src/features/import/StepMapping.tsx`: Zuordnung je Zielfeld
  (Datalist-Vorschlaege), Betragsmodus eine/ Soll-Haben, Vorzeichenumkehr,
  Pflichtfeldhinweis; bindet den TemplatePicker ein.
- `frontend/src/features/import/TemplatePicker.tsx`: Vorlagen GET
  (`?account_id=`), Anwenden, `Als Vorlage speichern` (POST) und `Vorlage
  aktualisieren` (PATCH mit `version`); 409 oeffnet den bestehenden
  `ConflictDialog` mit beiden Staenden (F-CON-02).
- `tests/e2e/m6/test_import_mapping.py`: 3 Browser-Tests (manuelle Zuordnung mit
  Pflichtfeld-Gate, Soll/Haben + Vorzeichenumkehr, Vorlage speichern/vorschlagen/
  anwenden).

## Geaendert (T-155-Dateien, nur eng notwendige Verdrahtung)

- `frontend/src/features/import/useImportWizard.ts`: Zuordnungszustand
  (`mapping`, `mappingValid`), `setMapping`, `applyTemplate`; `restart` setzt die
  Zuordnung zurueck.
- `frontend/src/features/import/ImportWizard.tsx`: reicht die Zuordnung an
  `StepMapping`; "Weiter" erst bei gueltiger Zuordnung (`mappingValid`).

Nicht angetastet: `frontend/src/api/types.ts`, `frontend/src/api/keys.ts`,
`package.json`/Lockfile, T-157-Dateien, `features/toolbar/menuEntries.ts`,
`app/providers.tsx`, Backend.

## Verifikation (Plan, beide Exit 0)

- `python scripts/validate.py frontend` = bestanden (lint, typecheck, Vitest
  22 Dateien / 190 Tests, build).
- `uv run pytest tests/e2e/m6/test_import_mapping.py -m e2e -q` = **3 passed**
  (19,36 s).
- Zusatz: `uv run ruff check`/`format --check` der neuen E2E-Datei sauber.
