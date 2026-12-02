# T-155 Evidenz: M6 Import-Assistent I (F-IMP-01/02/04)

## Umgesetzt (nur T-155-Dateien)

Neu unter `frontend/src/features/import/`:

- `wizardModel.ts` - reines Modell: Schrittfolge je Art (`wizardSteps`,
  `nextStep`/`previousStep`), Beschriftungen (`STEP_LABELS`/`KIND_LABELS`),
  Korrekturwerte (`effectiveCorrection`, `correctionQueryParams`), Rohvorschau
  (`rawPreviewRows`). Eigenes JSON ueberspringt die Zuordnung (F-IMP-04).
- `wizardModel.test.ts` - Vitest, 12 Tests (Schrittfolge je kind, Beschriftung,
  Korrekturzusammenfuehrung, Abfrageparameter, Rohvorschau).
- `useImportWizard.ts` - Zustandsmaschine + `POST /api/import/detect` als
  Roh-Upload (rohe Bytes, Korrektur als Abfrageparameter). Erneutes `detect`
  bei Korrektur; abgelaufener Token -> `expired` + Klartext + neuer Upload.
- `StepDetect.tsx` - erkannte Art, Korrekturformular (Kodierung, Trennzeichen,
  Dezimal-, Datumsformat, Kopfzeile, Vorspann), Rohvorschau.
- `StepMapping.tsx` / `StepPreview.tsx` - Einschub-Platzhalter (T-156/T-158).
- `ImportWizard.tsx` / `StepFile.tsx` - vervollstaendigt (Schrittleiste
  Datei -> Erkennung -> Zuordnung -> Vorschau -> Import; Datei waehlen,
  Groessengrenze/Klartext, Token-Ablauf).

Geaendert (T-155-DoD):

- `frontend/src/features/toolbar/menuEntries.ts` - Menuezeile "Datei
  importieren" nur in der Kontoansicht.
- `frontend/src/features/empty/EmptyTransactions.tsx` - Aktion "Datei
  importieren" im Leerzustand eines Kontos.

Neu `tests/e2e/m6/test_import_detect.py` - 3 Browser-E2E-Tests: CSV Semikolon
Windows-1252 erkannt, Korrektur Trennzeichen loest erneutes `detect` aus,
eigenes JSON springt ohne Zuordnung zur Vorschau.

## Verifikation (Verifikationsplan, beide Exit 0)

- `python scripts/validate.py frontend` -> bestanden (lint, typecheck, Vitest,
  build); Rohausgabe `T-155-frontend.txt`.
- `uv run pytest tests/e2e/m6/test_import_detect.py -m e2e -q` -> **3 passed**
  (14,32 s); Rohausgabe `T-155-e2e.txt`. Zusaetzlich vorab der planweite
  Vitest-Lauf der neuen Datei: 12 Tests gruen.

## Hinweise

- `package.json`/Lockfile, `api/types.ts`/`api/keys.ts` unangetastet.
- T-153 (`features/sync/TanDialog.tsx`) und T-154 unangetastet.
- Vor diesem Task war der planweite `validate.py frontend` rot allein durch die
  unfertige T-155-`ImportWizard.tsx` (fehlende Nachbarmodule, Typecheck prueft
  alle Dateien); mit den neuen Modulen ist der Block grün.
