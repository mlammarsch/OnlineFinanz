# T-154 Evidenz - M6 Auswahl-Detail und Batch-Aktionen

## Umfang

- Neu `frontend/src/features/selection/batchResult.ts` (reine Logik: Blockbildung
  bis `MAX_BATCH_SIZE`=1000 = Server-Standard `api_max_batch_size`, Anfragekoerper
  je Block, Zusammenfassung, Klartext, Wiederholungsversionen) mit
  `batchResult.test.ts` (12 Tests).
- Neu `frontend/src/features/selection/useBatch.ts` (Batch in Bloecken an
  `POST /api/transactions/batch`; `note_set` mit Auswahl-Versionen, `checked`/
  `reconciled`/`note_append` ohne; Konflikte/Fehler brechen nichts ab; Neuladen
  betroffener Abfragen; `retry` auf den aktuellen Stand).
- Neu `frontend/src/features/selection/BatchActions.tsx` (F-SEL-03-Aktionen:
  Notiz setzen/anhaengen, geprueft/ungeprueft, abgestimmt/nicht abgestimmt,
  Exportieren ueber den T-152-`ExportDialog` mit `scope=selection`, Markdown
  kopieren; Ergebnisanzeige je Buchung mit Klartext und Wiederholung).
- Neu `frontend/src/features/selection/SelectionDetail.tsx` (Detailbereich der
  Auswahl: "Auswahl (n)", Summe gross; Desktop rendert `BatchActions`, Touch nur
  Hinweis auf die Leiste).
- Neu `tests/e2e/m6/test_batch_actions.py` (6 Browser-Tests, Requirement-IDs im
  Testnamen/Docstring).
- Geaendert (DoD-Integration, geteilter Arbeitsbaum): `routes/DetailPane.tsx`
  zeigt bei nicht leerer Auswahl ohne Einzelbuchung `SelectionDetail`;
  `app/router.tsx` montiert `SelectionProvider` in der Shell ueber alle drei
  Bereiche; `SelectionProvider.tsx` leitet Bereich/Betriebsart selbst aus Route
  und Ansicht ab (keine Props); `routes/TransactionsPane.tsx` ohne Provider-
  Wrapper; `SelectionBar.tsx` traegt im Touch-Modus den Ausloeser "Aktionen" fuer
  das Bottom-Sheet (F-MOB-06).

`api/types.ts`, `api/keys.ts`, `package.json`/Lockfile und die T-153-Dateien
(`features/sync/TanDialog.tsx`, `useTanPrompt.ts`) unangetastet. Keine neue
Backend-Logik; genutzt werden die bestehenden T-150/T-152-APIs.

## Verifikation (Verifikationsplan, Exit 0)

- `python scripts/validate.py frontend` - lint, typecheck, Vitest, build:
  bestanden (`artifacts/T-154-frontend.txt`).
- `uv run pytest tests/e2e/m6/test_batch_actions.py -m e2e -q` - **6 passed**
  (`artifacts/T-154-e2e.txt`).

Ergaenzend:
- Vitest der Auswahl-Logik: **2 Dateien, 23 Tests** bestanden
  (`artifacts/T-154-vitest.txt`).
- Regression `uv run pytest tests/e2e/m6 -m e2e -q` - **51 passed** (keine
  Regression durch die Provider-Verlagerung; kein Fremdbezug).

## Abgedeckte Anforderungen

F-DET-02 (Detailbereich der Auswahl), F-SEL-03 (Batch-Aktionen, Export der
Auswahl, Markdown kopieren), F-ABS-02 (Setzen/Zuruecksetzen der Kennzeichen als
Batch; vorgemerkt -> Fehler), F-CON-02 (Versionspruefung bei `note_set`,
Wiederholung auf den aktuellen Stand), F-CON-03 (Ergebnis je Buchung, Konflikte
brechen den Rest nicht ab), F-MOB-06 (Aktionen als Bottom-Sheet im Touch-Modus),
F-SEL-01 (Auswahl/Summe unveraendert), F-DES-09/F-DES-07 (nur Tokens, nur Lucide).
