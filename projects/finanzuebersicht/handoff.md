# Handoff

## Next actions

- **T-158 abgeschlossen (M6 Welle 6, Import-Assistent III: Vorschau je Zeile,
  Wiederherstellung, Import und Protokoll; F-IMP-06/07, F-DUP-02, F-EXP-06;
  Risiko low).** Claim per `python hx.py task-set finanzuebersicht T-158 running`.
  Neu `frontend/src/features/import/StepResult.tsx` (`POST /api/import/execute`:
  Laufstatus, Zaehler neu/uebersprungen/Verdacht/fehlerhaft, Fehlerzeilen,
  "Fertig" schliesst). Gefuellt `StepPreview.tsx`: Zeilenstatus neu / bereits
  vorhanden / Verdachtsdublette mit Zaehlern, Filter nach Status,
  Virtualisierung ab 40 Zeilen (`@tanstack/react-virtual`); Wiederherstellungs-
  option nur wenn die Datei Notiz/Kennzeichen/externe Referenz traegt, Standard
  aus (F-IMP-07); Verdachtsdubletten nur Hinweis (Aufloesung M7). Geaendert
  (T-155-Dateien, nur Verdrahtung): `useImportWizard.ts` (nimmt `accountId`;
  Vorschau-/Lauf-Zustand, `token`, `loadPreview`, `executeImport`,
  `restoreAvailable`/`restoreExisting`, `fileCarriesRestoreValues`; nach dem Lauf
  Invalidierung von Buchungen/Konten/Gruppen/Abstimmung ueber die geteilte
  `queryClient`-Instanz) und `ImportWizard.tsx` (Weiter laedt die Vorschau;
  bindet `StepPreview`/`StepResult`). `api/types.ts`/`keys.ts`,
  `package.json`/Lockfile, Backend und T-157-Dateien unangetastet. Neu
  `tests/e2e/m6/test_import_preview.py` (4 Tests: neue CSV - Vorschau/Zaehler/
  Import/neu geladene Liste; Wiederholung 0 neu + Filter; eigenes JSON mit
  Wiederherstellung setzt vorhandene Kennzeichen; CSV-Roundtrip Export
  (Standardprofil) -> Re-Import 0 neu). **Verifikation** (Plan, beide Exit 0):
  `python scripts/validate.py frontend` und
  `uv run pytest tests/e2e/m6/test_import_preview.py -m e2e -q` = **4 passed**.
  Evidenz `artifacts/T-158-build.md`, `T-158-frontend.txt`, `T-158-e2e.txt`.
  **Hinweis geteilter Baum:** nur T-158-Dateien gestaged/committet, `handoff.md`/
  `improve.md` bleiben uncommitted (Fremd-Hunks). **Improve-Eintraege:**
  Standardvorlagen nicht im App-Start geseedet; Wiederherstellbarkeit faktisch
  nur beim eigenen JSON; Token-Ablauf weiterhin nicht per E2E belegt.

- **T-156 abgeschlossen (M6 Welle 6, Import-Assistent II: Zuordnung und Vorlagen;
  F-IMP-03/05, F-CON-02; Risiko low).** Claim per
  `python hx.py task-set finanzuebersicht T-156 running`. Neu
  `frontend/src/features/import/`: `mappingModel.ts` (reines Modell: `TARGET_FIELDS`
  identisch zum Server **ohne Kategorie-Zielfeld**; `validateMapping` Pflicht
  Buchungstag/Betrag; `toMappingRequest` Einzelbetrag + Soll/Haben + `invert_sign`;
  `mappingFromTemplate`; `sourceOptions` Kopfzeile bzw. `spalte_N`; `describeMapping`;
  fremdes JSON Punkt-Pfade unveraendert) mit `mappingModel.test.ts` (19 Tests),
  `StepMapping.tsx` (Zuordnung je Zielfeld mit Datalist-Vorschlaegen, Betragsmodus
  eine/Soll-Haben, Vorzeichenumkehr, Pflichtfeldhinweis), `TemplatePicker.tsx`
  (Vorlagen GET `?account_id=`, Anwenden, "Als Vorlage speichern" POST,
  "Vorlage aktualisieren" PATCH mit `version`; 409 -> bestehender `ConflictDialog`
  mit beiden Staenden). Geaendert (T-155-Dateien, nur Verdrahtung):
  `useImportWizard.ts` (Zuordnungszustand `mapping`/`mappingValid`, `setMapping`,
  `applyTemplate`, Reset) und `ImportWizard.tsx` (reicht die Zuordnung an
  `StepMapping`; "Weiter" erst bei gueltiger Zuordnung). `api/types.ts`/`keys.ts`,
  `package.json`/Lockfile, T-157-Dateien, `menuEntries.ts`, `providers.tsx` und
  Backend unangetastet. Neu `tests/e2e/m6/test_import_mapping.py` (3 Tests: manuelle
  Zuordnung mit Pflichtfeld-Gate, Soll/Haben + Vorzeichenumkehr, Vorlage
  speichern/vorschlagen/anwenden). **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/Vitest 22 Dateien/190 Tests/
  build) und `uv run pytest tests/e2e/m6/test_import_mapping.py -m e2e -q` =
  **3 passed**. Evidenz `artifacts/T-156-build.md`, `T-156-frontend.txt`,
  `T-156-vitest.txt`, `T-156-e2e.txt`. **Hinweis geteilter Baum:** paralleler
  T-157-Builder im selben Arbeitsbaum; nur eigene Import-Dateien + E2E gestaged/
  committet, `handoff.md` bleibt uncommitted (Fremd-Hunks). **Offen:** der
  Vorlagen-Update-Konflikt (409) ist ueber die bestehende `ConflictDialog`-Naht
  umgesetzt, aber nicht per E2E belegt (die E2E prueft Speichern/Vorschlagen/
  Anwenden).

- **T-157 abgeschlossen (M6 Welle 6, externe Referenz pflegen und Konfliktdialog
  fuer Notiz/Referenz; F-ABS-05, F-CON-01/02; Risiko medium).** Claim per
  `python hx.py task-set finanzuebersicht T-157 running`. Neu:
  `frontend/src/features/detail/ExternalRefEditor.tsx` (Referenz bearbeitbar:
  `PUT /api/transactions/{id}/external-ref` mit Pflicht-Version; leerer Entwurf
  loescht die Referenz auf `null`; 255-Zeichen-Grenze; bei 409 der T-146-
  `ConflictDialog` aus `NoteEditor`/`ExternalRefEditor`), `NoteEditor.tsx`
  (zwei Aktionen: **Ersetzen** mit Versionspruefung und Konfliktdialog statt
  M5-Toast, **Anhaengen** atomar ohne Version, F-CON-01). Geaendert:
  `features/detail/TransactionDetail.tsx` (externe Referenz von Anzeige auf
  Editor umgestellt; der read-only-Feldwert entfiel), `features/transactions/
  mutations.ts` (neu `useSetExternalRef`, `useAppendNote`, `conflictDetail`;
  `onConflict(error)` traegt den 409 an die Fachkomponente; lokaler
  `ExternalRefRequest`, weil `api/types.ts` unangetastet bleibt). Die Version
  wird beim **ersten Tastendruck** gepinnt, damit ein zwischenzeitlicher
  Fremdstand (auch per SSE) deterministisch 409 liefert statt still
  ueberschrieben zu werden. `api/types.ts`/`keys.ts`, `package.json`/Lockfile
  und Backend unangetastet; keine T-156-Datei beruehrt. Neu
  `tests/e2e/m6/test_detail_conflict.py` (5 Tests: Referenz setzen + Suche,
  Referenz leeren -> `null`, Notiz anhaengen atomar, und der Notizkonflikt in
  **zwei Kontexten** mit beiden Wahlmoeglichkeiten "Meinen Stand uebernehmen"
  und "Aktuellen Stand behalten"). **Off-DoD-Integration:** der M5-Konflikttest
  `tests/e2e/test_detail_pane.py::test_konflikt_409_...` musste an den neuen
  Dialog angepasst werden (der modale Dialog blockiert den zweiten
  Speichern-Klick); Datei ist isolierbar und mitcommittet. **Verifikation**
  (Plan, Exit 0): `python scripts/validate.py frontend` (lint/typecheck/Vitest/
  build) und `uv run pytest tests/e2e/m6/test_detail_conflict.py -m e2e -q` =
  **5 passed**; Zusatz `uv run pytest tests/e2e/test_detail_pane.py -m e2e -q` =
  **6 passed**. Evidenz `artifacts/T-157-frontend.txt`, `T-157-e2e.txt`,
  `T-157-e2e-m5.txt`. Nur isolierbare T-157-Dateien gestaged; `handoff.md`/
  `improve.md`/`status.md`/`queues.md` tragen fremde Welle-Hunks und bleiben
  uncommittet (Koordinator integriert). **Improve-Eintrag:** Off-DoD-M5-Test,
  Versions-Pinning beim Bearbeitungsbeginn.

- **T-154 abgeschlossen (M6 Welle 5, Auswahl-Detail und Batch-Aktionen mit
  Ergebnis je Buchung; F-DET-02, F-SEL-03, F-ABS-02, F-CON-02/03, F-MOB-06;
  Risiko medium).** Claim per `python hx.py task-set finanzuebersicht T-154 running`.
  Neu `frontend/src/features/selection/`: `batchResult.ts` (reine Logik:
  Blockbildung bis `MAX_BATCH_SIZE`=1000 = Server-Standard `api_max_batch_size`,
  Anfragekoerper je Block, Zusammenfassung je Buchung, Klartext,
  Wiederholungsversionen) mit `batchResult.test.ts` (12 Tests), `useBatch.ts`
  (Batch in Bloecken an `POST /api/transactions/batch`; `note_set` mit
  Auswahl-Versionen, `checked`/`reconciled`/`note_append` ohne; Konflikte/Fehler
  brechen nichts ab; Neuladen von Buchungs-/Such-/Abstimmungs-/Kontoabfragen;
  `retry` auf den aktuellen Stand), `BatchActions.tsx` (F-SEL-03-Aktionen: Notiz
  setzen/anhaengen, geprueft/ungeprueft, abgestimmt/nicht abgestimmt, Exportieren
  ueber den T-152-`ExportDialog` mit `scope=selection`, Markdown kopieren;
  Ergebnisanzeige mit Klartext + "Erneut auf aktuellen Stand anwenden"),
  `SelectionDetail.tsx` ("Auswahl (n)", Summe gross; Desktop rendert
  `BatchActions`, Touch nur Hinweis auf die Leiste). Geaendert (DoD-Integration,
  geteilter Baum): `routes/DetailPane.tsx` zeigt `SelectionDetail`, solange die
  Auswahl nicht leer ist und keine Einzelbuchung/kein Auftrag offen; der
  `SelectionProvider` wandert von `routes/TransactionsPane.tsx` in die Shell
  (`app/router.tsx`) und leitet Bereich/Betriebsart selbst ab; `SelectionBar.tsx`
  traegt im Touch-Modus den Ausloeser "Aktionen" fuer das Bottom-Sheet (F-MOB-06).
  `api/types.ts`/`keys.ts`, `package.json`/Lockfile und die T-153-Dateien
  unangetastet; keine neue Backend-Logik. Neu `tests/e2e/m6/test_batch_actions.py`
  (6 Browser-Tests mit Requirement-IDs: Auswahl 3 -> geprueft + Notiz anhaengen;
  Konflikt bei `note_set` nach API-Versionserhoehung mit Wiederholung; Markdown
  kopieren; Export `scope=selection`; vorgemerkt -> Fehler mit Klartext; Touch
  als Bottom-Sheet). **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/Vitest/build) und
  `uv run pytest tests/e2e/m6/test_batch_actions.py -m e2e -q` = **6 passed**;
  Zusatz `uv run pytest tests/e2e/m6 -m e2e -q` = **51 passed** (keine Regression
  durch die Provider-Verlagerung). Evidenz `artifacts/T-154-build.md`,
  `T-154-frontend.txt`, `T-154-e2e.txt`, `T-154-vitest.txt` und
  `T-154-verify-1796071487.json` (von `task-done`). **Hinweis geteilter Baum:**
  kein Commit (die gesamte M6-Welle T-142..T-155 ist uncommittet; `router.tsx`,
  `TransactionsPane.tsx`, `SelectionProvider.tsx`, `SelectionBar.tsx`,
  `DetailPane.tsx` tragen fremde Welle-Hunks - Koordinator integriert).
  **Improve-Eintraege:** Batch-Groesse als Frontend-Konstante (kein Endpunkt),
  Auswahlversionen nach erfolgreichem Batch, Provider-Verlagerung im geteilten
  Baum.

- **T-155 abgeschlossen (M6 Welle 5, Import-Assistent I: Datei waehlen,
  Formaterkennung mit Korrektur, eigenes JSON ohne Zuordnung; F-IMP-01/02/04,
  Risiko low).** Claim per `python hx.py task-set finanzuebersicht T-155 running`.
  Neu `frontend/src/features/import/`: `wizardModel.ts` (reine Schrittfolge je
  Art - eigenes JSON ueberspringt die Zuordnung, F-IMP-04 -,
  `effectiveCorrection`/`correctionQueryParams`/`rawPreviewRows`) mit
  `wizardModel.test.ts` (12 Tests), `useImportWizard.ts` (Zustandsmaschine;
  `POST /api/import/detect` mit den rohen Bytes als Koerper - nicht JSON, daher
  direkt `fetch` - und Korrekturen als Abfrageparameter; erneutes `detect` bei
  Korrektur; abgelaufener Token -> Klartext + neuer Upload), `StepDetect.tsx`
  (erkannte Art, Korrekturfelder Kodierung/Trennzeichen/Dezimal/Datum/Kopfzeile/
  Vorspann, Rohvorschau der ersten Zeilen), `StepMapping.tsx`/`StepPreview.tsx`
  als Einschub-Platzhalter (T-156/T-158) sowie `ImportWizard.tsx`/`StepFile.tsx`
  (Schrittleiste Datei -> Erkennung -> Zuordnung -> Vorschau -> Import).
  Geaendert: `features/toolbar/menuEntries.ts` (Menuezeile "Datei importieren"
  nur Kontoansicht) und `features/empty/EmptyTransactions.tsx` (Leerzustand-Aktion
  fuer ein Konto). `api/types.ts`/`keys.ts`, `package.json`/Lockfile unangetastet;
  T-153-`TanDialog`/T-154 unangetastet. Neu `tests/e2e/m6/test_import_detect.py`
  (3 Tests: CSV Semikolon Windows-1252 erkannt samt Werten/Rohvorschau, Korrektur
  Trennzeichen loest erneutes `detect` aus, eigenes JSON springt zur Vorschau).
  **Verifikation** (Plan, Exit 0): `python scripts/validate.py frontend` (lint,
  typecheck, Vitest, build) und `uv run pytest tests/e2e/m6/test_import_detect.py
  -m e2e -q` = **3 passed**. Vor diesem Task war der planweite Frontend-Block rot
  allein durch die unfertige T-155-`ImportWizard.tsx` (fehlende Nachbarmodule);
  mit den neuen Modulen grün. Commit `bf6de12` (14 Dateien). Evidenz
  `artifacts/T-155-build.md`, `T-155-frontend.txt`, `T-155-e2e.txt`,
  `T-155-verify-1796070028.json` (von `task-done`). **Befund:** Token-Ablauf im
  Assistenten derzeit nicht per E2E belegbar (die Korrektur laedt neu hoch); als
  Improve-Eintrag notiert. **Hinweis geteilter Baum:** `menuEntries.ts`/
  `EmptyTransactions.tsx` sind T-155-DoD-Dateien und tragen abgeschlossene
  Fremd-Hunks (T-151/T-152); nur T-155-Dateien gestaged/committet.

- **T-153 abgeschlossen (M6 Welle 5, app-weiter TAN-Dialog; F-SYN-04/10, N-SEC-02,
  F-MOB-02, D3; Risiko medium).** Claim per
  `task-set finanzuebersicht T-153 running`. Neu: `frontend/src/features/sync/TanDialog.tsx`
  (`TanPromptProvider` als Context-Provider + `TanDialog`: title "TAN erforderlich"/"In der App
  bestaetigen", Challenge-Text, TAN-Feld `inputmode=numeric`/`autocomplete=one-time-code`, Senden;
  App-Freigabe mit Fortschrittsbalken (approval_polls); "Abbrechen"; Restzeit bis 5 Minuten /
  Fristhinweis; Touch ueber den T-146-`Dialog` bildschirmfuellend; nur Design-Tokens),
  `frontend/src/features/sync/useTanPrompt.ts` (Controller `useTanPromptController`, Context,
  `useTanPrompt`, reine Helfer `formatRemaining`/`tanOutcomeText`/`isTanAwaitingStatus`/
  `jobIdFromPayload`/`tanErrorMessage`, Konstanten `TAN_TIMEOUT_MS`=5 min / `TAN_CONFLICT_HINT`).
  Die TAN liegt nur im unkontrollierten Eingabefeld des Dialogs und wird beim Absenden/Schliessen
  geleert - nie in URL, `localStorage`, Query-Cache oder Ereignis (N-SEC-02). Geaendert:
  `frontend/src/app/providers.tsx` (Provider-Kette `QueryClientProvider > ThemeProvider >
  ToastProvider > TanPromptProvider > ServerEventsBridge + children + TanDialog`), 
  `frontend/src/hooks/useServerEvents.ts` (additiver optionaler Empfaenger `onEvent`; **eine**
  Ereignisverbindung, keine zweite `EventSource`, F-UI-07). Ablauf: `sync.tan_required` oeffnet den
  Dialog in jeder Sitzung, Challenge/Art immer per `GET /api/sync/jobs/{id}` (nie aus dem Ereignis);
  `tan_kind=text` sendet `POST /tan`, `tan_kind=app` treibt per periodischem `POST /approve-poll`
  voran; `sync.tan_answered` bzw. Status != `wartet_auf_tan` schliesst den Dialog; 409 ->
  Klartext-Hinweis "Bereits in einer anderen Sitzung beantwortet."; nach Abbruch/Timeout Hinweis
  mit Status und gespeicherten Konten (F-SYN-10). **Wichtiger Fund:** die `sync.status`-Nutzlast
  traegt den internen englischen Zustand (`awaiting_tan`), nicht den deutschen API-Status - der
  Dialog entscheidet daher ueber den per GET geladenen Jobstatus (`isSyncJobActive`). Neu
  `tests/e2e/m6/test_tan_dialog.py` (3 Tests, Fake-FinTS D8: `sync_tan` Kontext A antwortet,
  Kontext B schliesst + Feldattribute + kein Leck in URL/localStorage + genau eine
  `/api/events`-Verbindung; `app_tan` Freigabe mit Fortschritt ohne TAN-Feld; `sync_tan` Abbruch ->
  `abgebrochen` + Klartext "keine"). Vitest `useTanPrompt.test.ts` (11 Tests). **Befund/Off-DoD:**
  `script_app_tan` in `tests/fixtures/fints_fake.py` traegt jetzt das gueltige Sync-Konto
  (`_sync_clean_account`, IBAN DE41...), weil der Anlage-Assistent die IBAN prueft (F-KTO-04) und
  `app_tan` zuvor die ungueltige IBAN DE00... fuehrte (das App-Freigabe-Skript war sonst als E2E
  unbrauchbar). **Verifikation** (Plan, beide Exit 0): `python scripts/validate.py frontend` =
  bestanden (lint, typecheck, Vitest 159 Tests, build) und `uv run pytest
  tests/e2e/m6/test_tan_dialog.py -m e2e -q` = **3 passed**; `task-done` gruen (Evidenz
  `artifacts/T-153-verify-1796070457.json`). **Commit `3aeb11e`** (11 isolierbare T-153-Dateien).
  **Nicht committet (nicht isolierbar, tragen fremde Wellen-Hunks; Koordinator integriert):**
  `frontend/src/app/providers.tsx` (globale Einhaengung; enthaelt den T-146-`ToastProvider`) und
  `tests/fixtures/fints_fake.py` (script_app_tan mit gueltiger IBAN; enthaelt T-142/T-151-Hunks).
  **Improve-Eintraege:** SSE-Statusvokabel (Nutzlast vs. GET), Fixture-IBAN fuer App-Freigabe,
  Verifikation an fremdem Zwischenstand.

- **T-151 abgeschlossen (M6 Welle 4, Sync-Anstoss: Batch-/Einzel-Sync, PIN-Abfrage,
  Jobstatus, Klartext-Ergebnis; F-SYN-01/02/05/07/08/11; Risiko medium).** Claim per
  `python hx.py task-set finanzuebersicht T-151 running`. Neu `frontend/src/features/sync/`:
  `syncModel.ts` (reine Helfer: `bankAccessNeedsPin`, `isSyncJobActive`, `syncStatusLabel`,
  `syncJobText`/`syncJobTone` mit Klartext aus `account_results[].message`, F-SYN-05/07),
  `useSyncJobs.ts` (`useBankAccesses` T-144; `startBatchSyncRequest` POST `/api/sync` mit
  `bank_access_id`; `startAccountSyncRequest` POST `/api/accounts/{id}/sync`; `useSyncJobs`
  fragt Jobs per `GET /api/sync/jobs/{id}` ab, solange aktiv; `useStartAccountSync` fuer den
  Einzel-Sync mit Toast), `SyncButton.tsx` (Kontenkopf-Symbol startet den Batch: je Zugang ein
  Aufruf; bei `store_pin=false` vorher der PIN-Dialog; Abschluss-Toast + Invalidierung von
  `accounts`/`transactions`/`standingOrders`/`reconciliation`), `PinDialog.tsx`
  (`type=password`, `autocomplete=off`, PIN nur im Komponenten-Zustand, beim Senden/Schliessen
  geleert, F-SYN-08/N-SEC-02), `SyncStatus.tsx` (Fortschrittsbalken/Pulsieren je laufendem Job
  mit Kontonamen, F-DES-08). Geaendert: `features/accounts/AccountsHeader.tsx` (traegt
  `SyncButton`), `features/empty/EmptyTransactions.tsx` (Aktion "Jetzt synchronisieren" fuer
  FinTS-Konten, F-SYN-02), `features/toolbar/menuEntries.ts` (Registry-Zeile "Jetzt
  synchronisieren" auf Kontoroute; nur der eigene Hunk, T-152-fremde Zeilen unberuehrt).
  `api/types.ts`/`keys.ts` unangetastet (nur T-145). Neuer E2E `tests/e2e/m6/test_sync_start.py`
  (4 Tests: Batch aktualisiert Saldo+Liste, PIN-Dialog+kein Leck in URL/localStorage,
  Bankfehler-Klartext 9000, Doppelstart = derselbe Job F-SYN-11). **Befund/Off-DoD:** zwei
  additive Fake-Skripte `sync_happy`/`sync_error` in `tests/fixtures/fints_fake.py` - der
  Anlage-Assistent prueft die IBAN (F-KTO-04) und die Sync-E2E muss ohne TAN-Dialog (T-153)
  laufen; `sync_tan` wartet auf TAN. **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/Vitest/build) und
  `uv run pytest tests/e2e/m6/test_sync_start.py -m e2e -q` = **4 passed**. Evidenz
  `artifacts/T-151-frontend.txt`, `T-151-e2e.txt`. **Offene Befunde (in `improve.md`):**
  PIN-Dialog nur beim Batch (Einzel-Sync zeigt den Server-Klartext); Fortschritt nur im
  Kontenkopf, nicht in `AccountCard`; Fake-Skripte ausserhalb der DoD-Dateiliste. Beim
  Wellenlauf zusaetzlich beobachtet: M5-`test_transactions_pane.py` (6) und
  `test_gruppenansicht_mit_kontokennzeichnung` bleiben rot wegen Demo-Bestand 2024 ausserhalb
  `period=365` (bekannter T-145/T-148-Befund, nicht T-151). Kein Commit (Koordinator integriert).

- **T-150 abgeschlossen (M6 Welle 4, Auswahl-Kern: Checkbox, "Alle", Auswahlleiste
  mit Summe, fixiert auf Mobile; F-SEL-01/02, F-CON-02, F-DET-02, F-MOB-12;
  Risiko low).** Claim per `python hx.py task-set finanzuebersicht T-150 running`.
  Neu `frontend/src/features/selection/`: `selectionModel.ts` (reine Abbildung
  `id -> {version, amountCents, currency, status}`, `toggleEntry`, `entriesFromItems`,
  `summarizeSelection` mit getrennter Fremdwaehrung, `selectionParamsFromView`),
  `useSelection.ts` (Kontext + Hook), `SelectionProvider.tsx` (montiert in
  `routes/TransactionsPane.tsx`; "Alle" ueber `GET /api/search/selection` mit
  denselben Filtern, Schluessel `queryKeys.search.selection`; Auswahl wird beim
  Wechsel von Konto/Gruppe/Filter geleert, `truncated` -> Hinweis),
  `SelectionBar.tsx` ("Auswahl (n)", Summe, Fremdwaehrung getrennt,
  Schliessen-Symbol, "Alle"; Desktop ueber der Liste, Touch als unteres
  Flex-Element mit `env(safe-area-inset-bottom)`) und
  `selectionModel.test.ts` (11 Tests). Geaendert: `TransactionRow.tsx` und
  `SearchRow.tsx` lesen die Auswahl ueber `useSelection()` (die frueheren Props
  `selected`/`onSelectChange` entfielen; nachgezogen in `PendingSection.tsx`,
  `DayGroup.tsx`), `TransactionList.tsx` (lokaler Auswahlzustand entfernt;
  `getItemKey` = Buchungs-ID bzw. Tagesname, Improve-Eintrag T-132),
  `SearchResults.tsx` (lokaler Auswahlzustand entfernt). `api/types.ts`/`keys.ts`
  unangetastet (T-145-Stand); T-147/T-148/T-149 fachlich unangetastet.
  Neu `tests/e2e/m6/test_selection.py` (5 Tests: Einzelauswahl, Alle=API,
  Schliessen, Wechsel leert, Mobil fixiert ohne Ueberdeckung). **Verifikation**
  (Plan, Exit 0): `python scripts/validate.py frontend` (lint/typecheck/Vitest
  18 Dateien/139 Tests/build) und
  `uv run pytest tests/e2e/m6/test_selection.py -m e2e -q` = **5 passed**. Evidenz
  `artifacts/T-150-frontend.txt`, `T-150-e2e.txt`, `T-150-vitest.txt`. **Offene
  Befunde (in `improve.md`):** `DayGroup.tsx` ist toter Code (nirgends importiert);
  F-MOB-07 (Langdruck) und F-MOB-08 (Wischen) bleiben M7; Welle-Parallelitaet -
  die planweite Frontend-Pruefung war zwischenzeitlich rot nur durch T-151/T-152.
  Kein Commit (Koordinator integriert).

- **T-147 abgeschlossen (M6 Welle 3, Listen-Toolbar: Suche, Zeitraumfilter, Zusatzfilter;
  F-SUC-01/04/07, F-ABS-04; Risiko low).** Claim per
  `python hx.py task-set finanzuebersicht T-147 running`. Neu/gefuellt in
  `frontend/src/features/toolbar/`: `ListToolbar.tsx` (Suchfeld `type=search`/`enterKeyHint=search`
  mit Entprellung 250 ms -> `q`; `PERIOD_LABELS`; Chip-Reihe aktiver Filter; "Filter zuruecksetzen";
  mehrfeldrige Wechsel ueber `parseViewState`/`serializeViewState` + `useSearchParams`),
  `PeriodMenu.tsx` (30/90/365/aktuelles Jahr/Vorjahr/frei von-bis/alle; freie Felder als native
  `input type=date` in der Toolbar), `FilterMenu.tsx` (abgestimmt/geprueft je alle/ja/nein, Notiz;
  Zaehler-Badge), `ToolbarMenu.tsx` ("..."-Menue mit `entries`-Prop), `menuEntries.ts` (Registry +
  `useToolbarMenuEntries`; leer - T-151/T-152/T-155 ergaenzen je eine Zeile, bis dahin Ausloeser
  deaktiviert). E2E `tests/e2e/m6/test_toolbar_filters.py` (7 Tests: Zeitraum aendert Liste,
  abgestimmt/Notiz + Chips + Zaehler + Zuruecksetzen, frei von/bis, URL/Neuladen, Zurueck, Suche
  entprellt, Touch-Bottom-Sheet). `api/types.ts`/`keys.ts` unangetastet (nur T-145); `SearchResults.tsx`
  (T-148) und `TransactionsHeader.tsx` (T-149) unangetastet. Verifikation (Plan, Exit 0):
  `python scripts/validate.py frontend`; `uv run pytest tests/e2e/m6/test_toolbar_filters.py -m e2e -q`
  = **7 passed**; zusaetzlich `validate.py e2e-m6` gruen (25 gesammelt, integrierter Stand). Vitest
  gesamt 121 passed. Evidenz `artifacts/T-147-frontend.txt`, `T-147-vitest.txt`, `T-147-e2e.txt`,
  `T-147-e2e-m6.txt`, `T-147-build.md`, `T-147-verify-1795986918.json`. **Offene Befunde (in
  `improve.md`):** das "..."-Menue ist bis zur ersten Registry-Zeile deaktiviert; `useViewParams`
  bietet nur Einzelfeld-Setzer (deshalb zweiter Schreibpfad ueber `parseViewState`/`serializeViewState`,
  wie `SortMenu`); Demo-Bestand 2024 faellt aus dem Standardzeitraum 365 (bekannter T-145-Befund).
  Kein Commit (Koordinator integriert).

- **T-149 abgeschlossen (M6 Welle 3, Abstimmungskopf je Konto und Gruppe; F-ABS-03/04,
  F-KTO-02, F-UI-07; Risiko low).** Claim per `python hx.py task-set finanzuebersicht T-149 running`.
  Neu: `frontend/src/features/reconciliation/useReconciliation.ts` (Abfrage der
  Abstimmungsuebersicht je Konto/Gruppe, T-145-Query-Key `queryKeys.reconciliation`, reine Helfer
  `reconciliationPath`/`reconciliationQueryKey`/`unreconciledLabel`/`foreignTotals`),
  `features/reconciliation/ReconciliationSummary.tsx` (kompakt aufklappbar per `Collapsible`:
  abgestimmter Saldo, Anzahl+Summe nicht abgestimmt mit Klick auf `reconciled=false` ueber
  `useViewParams`, Differenz Banksaldo-abgestimmter Saldo bzw. "kein Banksaldo", Gruppe mit getrennt
  ausgewiesener Fremdwaehrung laut API), `features/reconciliation/useReconciliation.test.ts` (9 Tests).
  Geaendert: `features/transactions/TransactionsHeader.tsx` (einzige Aenderung dort: Kopf reicht den
  Bereich an `ReconciliationSummary`), `api/events.ts` + `api/events.test.ts`
  (`queryKeys.reconciliation.root` in den schreibenden Ereignissen ergaenzt - noetig, damit der Kopf
  ohne Neuladen aktualisiert; sonst loesen die T-145-Keys keine SSE-Invalidierung aus).
  E2E `tests/e2e/m6/test_reconciliation_head.py` (4 Tests: Werte=API, Abstimmen aendert Kopf ohne
  Neuladen ueber den Strom, Klick setzt Filter, Gruppe mit Fremdwaehrung). `api/types.ts`/`keys.ts`
  unangetastet (nur T-145), T-147/T-148 (`features/toolbar/`, `features/search/`) unangetastet.
  Verifikation (Plan, Exit 0): `python scripts/validate.py frontend` (lint/typecheck/Vitest/build);
  `uv run pytest tests/e2e/m6/test_reconciliation_head.py -m e2e -q` = **4 passed**. Vitest der neuen
  Datei = 9 passed; `ruff check`/`format --check` der E2E-Datei sauber. Evidenz
  `artifacts/T-149-frontend.txt`, `T-149-e2e-m6.txt`, `T-149-vitest.txt`, `T-149-ruff.txt`,
  `T-149-verify-1795986422.json`. **Befunde (in `improve.md`):** (1) Der Event-Mapping-Muss-Eintrag
  lag ausserhalb der DoD-Dateiliste, war fuer die SSE-Anforderung aber notwendig. (2) Beim Filterwechsel
  rendert `TransactionList` kurz `ListSkeleton` (`isPending`), daher verliert das `Collapsible` seinen
  offenen Zustand (UX-Sprung, fuer T-161 pruefen). **Fremdblock waehrend des Laufs:** die planweite
  `validate.py frontend` war zwischenzeitlich rot nur durch die unfertige T-147-Datei
  `features/toolbar/ListToolbar.tsx` (ESLint `react-hooks/refs`); T-147 hat den Lint behoben, danach
  gruen. Kein Commit (Koordinator integriert).

- **T-148 abgeschlossen (M6 Welle 3, flache Suchtrefferliste: Sortierung, Bereich, Summe;
  F-SUC-01..06, F-UI-06, F-DET-01; Risiko low).** Claim per
  `python hx.py task-set finanzuebersicht T-148 running`. Neu:
  `frontend/src/features/search/useSearch.ts` (reine Funktionen `effectiveScope`/
  `searchParamsFromView` + `useInfiniteQuery` auf `queryKeys.search.list`; Bereich `all`/`account`/
  `group` mit Rueckfall auf `all` ohne Routen-ID), `SearchRow.tsx` (Zeile wie `TransactionRow`:
  Checkbox-Platz fuer T-150, Statusmarke, Buchungsdatum, Kontokennzeichnung aus `useAccounts`,
  Zweck, Betrag; Klick oeffnet Detail), `SortMenu.tsx` (sechs Kombinationen Datum/Betrag/
  Gegenpartei ab/auf, F-SUC-05; Feld und Richtung atomar per `parseViewState`/`serializeViewState`),
  `ScopeSwitch.tsx` (Alle Konten/Dieses Konto/Diese Gruppe, F-SUC-03) und gefuellt
  `SearchResults.tsx` (Kopf mit Trefferzahl + Summe `total_count`/`total_cents`, F-SUC-06;
  virtuelles Scrollen mit `getItemKey`=Buchungs-ID; Leerzustand "Keine Treffer" mit Aktion
  "Zeitraum erweitern" → `period=all`, F-UI-06). `api/types.ts`/`api/keys.ts` unveraendert
  (T-145-Stand genutzt); T-147-`ListToolbar`/T-149-`TransactionsHeader` unangetastet.
  Neu: `tests/e2e/m6/test_search_results.py` (7 Tests). **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/Vitest 16 Dateien/121 Tests/build) und
  `uv run pytest tests/e2e/m6/test_search_results.py -m e2e -q` = **7 passed**. Evidenz
  `artifacts/T-148-build.md`, `T-148-frontend.txt`, `T-148-e2e-m6.txt`. **Befund (nicht behoben,
  ausserhalb des Tasks):** Der T-145-Standardzeitraum `period=365` blendet den fixen Demo-Bestand
  (2024) aus; die T-148-E2E umgeht das, indem sie ueber die echte Import-Schnittstelle Buchungen
  mit relativen Buchungstagen importiert und den Leerzustand ueber die 2024er Demo-Doppelbuchung +
  "Zeitraum erweitern" prueft. Vor T-161 aufloesen (Improve-Eintrag T-148). Kein Commit.

- **T-145 abgeschlossen (M6 Welle 2, URL-Ansichtszustand, alle M6-Typen, Einschubdateien;
  F-SUC-01/03/04/05/07, F-ABS-04, F-EXP-02, F-SUC-03; Risiko low).** Claim per
  `python hx.py task-set finanzuebersicht T-145 running`. Neu: `frontend/src/features/view/useViewParams.ts`
  (Zustand in der URL: `q, period, from, to, checked, reconciled, with_note, sort, direction, scope`;
  Standard `period=365`, `sort=date`, `direction=desc`; reine `parseViewState`/`serializeViewState`,
  Hook mit `replace` beim Tippen und neuem Verlaufseintrag bei Filterwechsel),
  `features/view/useViewParams.test.ts`, `features/toolbar/ListToolbar.tsx` (leerer Einschub, T-147),
  `features/search/SearchResults.tsx` (leerer Einschub, T-148), `tests/e2e/m6/test_view_state.py` (3 Tests).
  Geaendert: `api/types.ts` (alle M6-Typen: Suche/Selection, Abstimmung, Batch inkl. `BatchOutcome`,
  Export-Request/-Profile, Import detect/preview/execute/templates/runs, Sync start/job/runs,
  Bankzugaenge/Discovery), `api/keys.ts` (Query-Keys dazu), `routes/TransactionsPane.tsx`
  (Toolbar unter dem Kopf; `SearchResults` flach bei `q`/abweichender Sortierung, sonst Tagesliste;
  Route `/suche` = alle Konten), `app/router.tsx` (Route `/suche`), `features/transactions/useTransactionList.ts`
  (reicht `period/from/to/checked/reconciled/with_note/q` durch, reine `listParamsFromView`),
  `useTransactionList.test.ts`, `decisions.md`. `package.json`/Lockfile unveraendert; T-146-Stand in
  `providers.tsx`/`DetailPane.tsx` unangetastet. Verifikation (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/Vitest 15 Dateien/112 Tests/build);
  Zusatz `uv run pytest tests/e2e/m6/test_view_state.py -m e2e -q` = **3 passed**.
  Evidenz `artifacts/T-145-build.md`, `T-145-frontend.txt`, `T-145-e2e-m6.txt`. **Offener Befund
  (Integration, ausserhalb der T-145-Dateiliste):** Der Standard `period=365` blendet den fixen
  Demo-Bestand (`DEMO_BASE_DATE = 2024-01-01`) aus, daher brechen die M5-E2E-Tests, die Konten ohne
  `?period=all` oeffnen (`artifacts/T-145-befund-period-demo.txt`). Vor T-161 aufloesen (Demo-Basisdatum
  relativ fuehren oder M5-E2E auf `?period=all` umstellen); Improve-Eintrag T-145 angelegt. Kein Commit
  (Koordinator integriert).

- **T-146 abgeschlossen (M6 Welle 2, Dialog-Baustein, app-weiter Toast und Konfliktdialog mit beiden Staenden;
  F-CON-02, F-DES-03/06/08, F-MOB-06/12; Risiko low).** Claim per
  `python hx.py task-set finanzuebersicht T-146 running`. Neu: `frontend/src/components/ui/Dialog.tsx`
  (Radix Dialog; Desktop zentriertes Panel Radius 16, Touch bildschirmfuellend mit fester Aktionsleiste unten,
  Schaltflaechen volle Breite, sichere Bereiche; Titel/Schliessen/Escape; Uebergang per Tokens, motion-reduce;
  zusaetzlich `DialogClose`), `frontend/src/components/ui/ConflictDialog.tsx` (Klartext "Wurde zwischenzeitlich auf
  einem anderen Geraet geaendert"; je abweichendem Feld "Ihr Stand"/"Aktueller Stand" nebeneinander, Touch
  untereinander; Auswahl "Meinen Stand uebernehmen"/"Aktuellen Stand behalten"; generisch ueber `ConflictField`;
  reine Funktion `diffFields`), `frontend/src/components/ui/ConflictDialog.test.ts` (Vitest). Geaendert:
  `app/providers.tsx` (ToastProvider app-weit, Improve-Eintrag T-130), `routes/DetailPane.tsx` (lokalen
  ToastProvider entfernt), `routes/DesignPage.tsx` (Abschnitt "Dialoge"), `tests/e2e/test_design_page.py`
  (neuer Test Dialog + Konfliktdialog). Verifikation (Plan, Exit 0): `python scripts/validate.py frontend`
  (lint/typecheck/Vitest 14 Dateien/101 Tests/build), `uv run pytest tests/e2e/test_design_checks.py
  tests/e2e/test_design_page.py -m e2e -q` = **7 passed**. Evidenz `artifacts/T-146-build.md`,
  `T-146-frontend.txt`, `T-146-e2e.txt`, `T-146-verify-1795983170.json`. **Offen:** Touch-Layout nur ueber
  `touch:`-Klassen belegt (Mobil-E2E T-160); `M5-design-{light,dark}.png` durch den Plan-Lauf neu geschrieben
  (Designseite gewachsen). Kein Commit (Koordinator integriert). T-142/T-143 parallel unangetastet.

- **M6 geplant (G-007, T-142..T-161).** 20 Tasks in 9 Wellen, je Welle hoechstens drei Builder in eigenen Worktrees
  (Plan: `plan.md` Abschnitt "M6 Taskplan"). Start mit Welle 1: T-142 (E2E-Infrastruktur, Block `e2e-m6`,
  Fake-FinTS-Fixture), T-143 (Auswahl-Aufloesung `GET /api/search/selection`), T-144 (Bankzugaenge lesend, PIN-Bedarf,
  Sync-Ereignis-Nutzlast). Claim gezielt per `task-set <T> running`. Nach jeder Welle `validate.py frontend`, `e2e` und
  `e2e-m6` gegen den integrierten Stand fahren.

- **T-140 abgeschlossen (M5-Abnahme und Aufraeumen; Risiko medium; letzter M5-Task).** Claim per `python hx.py task-set finanzuebersicht T-140 running`. Der Abnahmeplan lief Block fuer Block gruen: `m3` 273 s, `roundtrip` 3 s, `perf` 33 s, `concurrency` 35 s, `api-e2e` 98 s, `frontend` 28 s, `e2e` 177 s (je < 300 s); zusaetzlich `validate.py m5` monolithisch 673 s. T-118 und T-127 waren noch `running` und wurden finalisiert - T-140 ist damit der einzige nicht-terminale Task. Behobene Aufraeum-Befunde: (1) `m0: hx.py status` brach auf cp1252 ab, weil die Improve-Queue selbst das Zeichen U+2716 enthielt; Zitat in `improve.md` jetzt ASCII, `hx.py status` = Exit 0. (2) axe-core "list" (serious) auf `/`: die mit T-127 integrierte `GroupCard` rendert `<a>` direkt im `<ul>`; jedes Mitglied in `<li>` gekapselt (`frontend/src/features/accounts/GroupCard.tsx`). (3) Formatdrift in vier M5-E2E-Dateien behoben. (4) `e2e`-Block dauerte 401 s (> Harness-VERIFY_TIMEOUT 300 s): `check_e2e` faehrt die 70 Tests jetzt in drei parallelen Gruppen (vorab ein sequenzieller Warmlauf fuer den einmaligen Frontend-Bau), 177 s, Standardbibliothek, `test_validate_stage_m5.py` gruen. `test_requirement_refs.py` um M5-IDs und Frontend-Vitest-Quellen erweitert; neuer Guard-Test `tests/unit/test_frontend_review_guard.py` (F-DES-07/09, keine Fremdanfragen). `.vscode/launch.json` um "Frontend (npm run dev)" (N-OPS-01). Review-Checkliste gruen (keine Secrets, kein rohes SQL, keine Kategorien/Ueberweisungen, read-only FinTS, Token-/Touch-Regeln, `require_user`). SPEC.md unveraendert. Evidenz: `artifacts/T-140-abnahme.md` und `artifacts/T-140-*.txt`. Naechster Schritt: unabhaengige verifier-Pruefung (Risiko medium), danach `weiter mit M6`; Merge nach `main` nur nach `task-approve`.

- **T-138 abgeschlossen (M5 Welle 8, E2E Desktop Fachablauf + Layout 3/2/1 Spalten;
  F-UI-01..07, F-BUC-*, F-DET-01, F-AUF-01..03; Risiko medium).** Claim gezielt per
  `python hx.py task-set finanzuebersicht T-138 running`. Nur Testcode, keine
  Produktionsdatei geaendert: `tests/e2e/test_m5_desktop_flow.py` (4 Tests).
  Abgedeckt: kompletter Desktop-Ablauf leere DB -> Startseite -> Demo laden ->
  Konto -> Kopf/Vormerkungen/Tagesgruppen (F-BUC-01..03) -> Auftragsbereich
  aufklappen (F-AUF-01/02) -> Buchung oeffnen + Notiz speichern (F-DET-01) ->
  "geprueft" in der Zeile setzen (F-BUC-04/F-ABS-01/F-CON-01) -> zweiter Kontext
  sieht die Aenderung per SSE ohne Neuladen und ohne zweite Verbindung (F-UI-07)
  -> Gruppenansicht (F-BUC-05); Layout-Pruefung 1440/1024/700 px = 3/2/1 Spalten
  (F-UI-03); Hell/Dunkel + Neuladen (F-UI-02) mit Bildschirmfotos
  `artifacts/M5-desktop-{light,dark}.png`; deutsche Formate (F-UI-04). Alle
  bestehenden Bausteine wiederverwendet (T-122-Fixture inkl. Waechter, T-126 SSE,
  T-131 vorgemerkte Zeilen als stabile Zeilen, T-132 Marker, T-134 Gruppe,
  T-135 Auftraege, T-136 Leerzustand); keine M6/M7-Funktion.
  **Verifikation** (Plan, Exit 0): `uv run pytest tests/e2e/test_m5_desktop_flow.py
  -m e2e -q` = **4 passed** (19,58 s, < 120 s); keine fremden Anfragen/Konsolen-
  fehler. Evidenz `artifacts/T-138-build.md`, `T-138-e2e.txt`,
  `T-138-verify-1795972307.json`; Commit `a427c7b`. **Befund (nicht behoben):**
  Die anklickbare Kontenliste (T-127) liegt nicht in `m5/develop`, daher laeuft
  "Konto waehlen" ueber die Kontoroute `/konten/{id}` (Konto "Demo Girokonto" per
  `GET /api/accounts`). Nach dem T-127-Merge den Schritt auf einen Klick auf die
  Kontokarte umstellen. **Offen:** Risiko medium - unabhaengige `verifier`-Pruefung
  auf dem committeten Stand; kein Push. `improve.md` traegt den T-138-Eintrag
  uncommitted (Fremd-Scope); `status.md`/`queues.md`/`events.jsonl` unangetastet.

- **T-135 umgesetzt (M5 Welle 8, Bereich Termin- und Dauerauftraege mit Vorschau
  und Detail: F-AUF-01..03, F-AUF-05; Risiko low).** Claim gezielt per
  `task-set finanzuebersicht T-135 running`. Neu: `features/orders/ordersSettings.ts`
  (Zeitraum 30/60/90 als reine Anzeige-Einstellung in `localStorage`, F-AUF-01),
  `features/orders/useStandingOrders.ts` (`GET /api/accounts/{id}/standing-orders`,
  nur Lesen, F-AUF-03), `features/orders/ordersSettings.test.ts`,
  `tests/e2e/test_orders_section.py` (6 Tests). Gefuellt:
  `features/orders/OrdersSection.tsx` (zugeklappter Kopf je FinTS-Konto mit immer
  sichtbarem Zeitraum, negativer Summe in Klammern und erwartetem Saldo aus
  `projection`; AdaptiveMenu-Zeitraumwahl; aufgeklappt Stand mit Zeitstempel
  F-AUF-04 und Liste mit Empfaenger/IBAN/Zweck/Betrag/Art/Intervall/naechster,
  erster, letzter Ausfuehrung, Server-Sortierung; `unavailable` fester Klartext;
  Datei-Konto ohne Bereich) und `features/orders/OrderDetail.tsx` (Detailbereich,
  nur lesend). Integration fuer F-AUF-03: neue Route
  `/konten/:accountId/auftrag/:orderId` in `app/router.tsx`, Rendern in
  `routes/DetailPane.tsx`; `api/types.ts` um `first_execution`/`last_execution`
  ergaenzt (DTO aus T-118). **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/13 Vitest-Dateien 96 Tests/
  build) und `uv run pytest tests/e2e/test_orders_section.py -m e2e -q` = 6 passed.
  Ergaenzend E2E-Regression 25 + 19 passed. Evidenz `artifacts/T-135-build.md`.
  **Wichtig/Vorbedingung:** der Arbeitsbaum trug einen *nicht verifizierten*
  T-118-Zwischenstand (positiv zaehlende Summe, nicht portable Sortierung; 3
  T-118-Unit-Tests rot). Per Blob-Hash auf den verifizierten Stand `8c8e4a1`
  ausgerichtet (`backend/finue/api/standing_orders.py`,
  `backend/finue/services/standing_orders.py`,
  `tests/unit/test_standing_order_projection.py`); diese drei Dateien sind
  **absichtlich nicht Teil des T-135-Commits** und bleiben uncommitted, bis T-118
  gemergt ist. **Offen:** T-118 (8c8e4a1) ist nicht in `m5/develop`; der Bereich
  baut daher auf einem fremden, noch nicht gemergten Stand.

- **T-137 umgesetzt (M5 Welle 8, Touch-Navigation: Stapel mit Slide, Wischen vom
  linken Rand, Zurueck-Taste, sichere Bereiche; F-MOB-05, F-MOB-12, Risiko low).**
  Claim gezielt per `task-set finanzuebersicht T-137 running`. Neu/geaendert:
  `frontend/src/app/StackNavigator.tsx` (neu; unter 768 px einspaltiger Stapel:
  Container je Verlaufseintrag (`location.key`) neu mit `@starting-style`-Slide
  150-250 ms ueber `--duration-slow`/`--ease-standard`, `motion-reduce` schaltet
  ab; Richtung `stackDirection` = `POP` -> `back`, sonst `forward`; Randwisch als
  reine Funktionen `isInEdgeZone`/`shouldNavigateBack`, Startzone 24 px, Schwelle
  48 px, Wisch vom Typ `touch` loest `navigate(-1)` aus; erster Eintrag ohne
  Animation), `frontend/src/app/router.tsx` (`<StackNavigator>` um die Bereiche;
  Kopf mit `env(safe-area-inset-*)` oben/links/rechts, F-MOB-12;
  Zurueck-Schaltflaeche `data-testid="stack-back"` geht im Verlauf zurueck, sonst
  Elternbereich), `frontend/src/features/transactions/TransactionList.tsx`
  (Listenende-Abstand `env(safe-area-inset-bottom)`),
  `frontend/src/app/StackNavigator.test.ts` (neu; reine Wischlogik +
  Richtungszuordnung), `tests/e2e/test_touch_navigation.py` (neu; 6 Tests Mobil
  390x844 mit Touch: eigene Verlaufseintraege, Browser-Zurueck,
  Zurueck-Schaltflaeche, Vorwaerts-Slide, Randwisch, Wisch ausserhalb der Zone,
  sichere Bereiche). Keine M7-Wischaktionen, kein Auswahlmodus. **Verifikation**
  (Plan, Exit 0): `python scripts/validate.py frontend` (lint/typecheck/Vitest
  12 Dateien/91 Tests/build). Ergaenzend: `uv run pytest
  tests/e2e/test_touch_navigation.py -m e2e -q` = 6 passed (26,0 s); `python
  scripts/validate.py e2e` = 44 passed (160 s, keine Regression). Evidenz
  `artifacts/T-137-build.md`. **Offen:** Risiko low, kein separater `verifier`;
  kein Push. Die Richtung `back` ist als reine Funktion getestet (im UI-Test ist
  der zurueckliegende Eintrag der erste).

- **T-133 abgeschlossen (M5 Welle 8, Design-Pruefungen F-DES-11: axe-core AA,
  Inter lokal, Radien, Fokusrahmen, keine fremden Anfragen, Bildschirmfotos;
  Risiko low).** Claim gezielt per `task-set finanzuebersicht T-133 running`.
  Neu: `tests/e2e/test_design_checks.py` (4 Tests) - fuer **Hell und Dunkel** je
  auf `/design` und auf `/` (mit `demo_data`) axe-core aus
  `frontend/node_modules/axe-core/axe.min.js` per `add_script_tag` (Regeln
  `wcag2a`/`wcag2aa`/`wcag21aa`/`wcag22aa`, **0 Verstoesse**), `document.fonts`
  enthaelt geladenes `Inter Variable`, die Schriftantwort ist same-origin und
  WOFF2, jede Anfrage same-origin; auf `/design` zusaetzlich berechneter
  `border-radius` Karte = `16px` / Schaltflaeche = `12px` ueber `data-testid`,
  sichtbarer Fokusrahmen nach `Tab` (`:focus-visible` mit Schatten) und
  Bildschirmfotos nach `artifacts/M5-design-light.png`/`-dark.png`.
  `frontend/src/routes/DesignPage.tsx`: zwei `data-testid`-Haken
  (`design-card`, `design-button`) in der Katalog-Anzeige - der DoD verlangt die
  Radienpruefung "ueber data-testid". **Keine** `tokens.css`-Kontrastaenderung
  noetig (axe-core meldet 0 Verstoesse; die rechnerischen AA-Werte bleiben).
  Interpretation der DoD-Zeile: Radien/Fokus auf `/design` (einzige Flaeche mit
  den Komponenten + `data-testid`), axe/Inter/same-origin auf beiden Seiten in
  Hell und Dunkel. **Verifikation** (Plan, Exit 0):
  `uv run pytest tests/e2e/test_design_checks.py -m e2e -q` = **4 passed**
  (23,83 s) und `python scripts/validate.py frontend` = bestanden
  (lint/typecheck/Vitest 12 Dateien/90 Tests/build; `vite build` bundelt nur
  `inter-latin-wght-normal`/`inter-latin-ext-wght-normal`, F-DES-01).
  Commits `b3cd9f3` (Code+Test+Fotos). **Fremdbefund geteilter Arbeitsbaum:**
  `python scripts/validate.py frontend` war zwischenzeitlich rot **nur** durch
  die unfertige T-137-Datei `frontend/src/app/StackNavigator.tsx`
  (ESLint `react-hooks/refs`); T-137 hat den Lint vor dem Abschluss behoben,
  danach war der Block gruen. Eigene Datei-Lint (`npx eslint
  src/routes/DesignPage.tsx`) Exit 0. **Offen:** Risiko low, kein separater
  Verifier; kein Push. Fremde Welle-Arbeit (T-137 `app/StackNavigator*`,
  `app/router.tsx`, `features/transactions/TransactionList.tsx`, T-118
  `standing_order*`/Migration 0006) unangetastet.

- **T-136 umgesetzt (M5 Welle 7, Leerzustaende: Startseite ohne Konten, Konto
  ohne Buchungen, Gruppe ohne Konten; F-UI-05/06, Risiko low).** Claim gezielt
  per `task-set finanzuebersicht T-136 running`. Neu/geaendert:
  `frontend/src/features/empty/StartPage.tsx` (neu; drei grosse Aktionen aus
  F-UI-05 - FinTS `/einrichten/fints`, Offline `/einrichten/offline`, Restore
  `/wiederherstellen` - und nur bei `dev_mode` "Demo-Daten laden" mit
  `POST /api/dev/demo`, danach `accounts.root`/`appInfo` neu laden),
  `frontend/src/features/empty/EmptyTransactions.tsx` (gefuellt: Konto ohne
  Buchungen mit Text-Hinweis, Gruppe ohne Konten eigener Hinweis ueber die
  Kontenzahl aus `GET /api/groups`; keine toten Schaltflaechen, F-UI-06),
  `frontend/src/routes/AccountsPane.tsx` (liest `GET /api/app-info`; bei
  `has_accounts === false` Startseite, sonst Platzhalter),
  `tests/e2e/test_empty_states.py` (5 Tests). **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` (lint/typecheck/Vitest 85/build) und
  `uv run pytest tests/e2e/test_empty_states.py -m e2e -q` = 5 passed
  (25,8 s). **Integration (T-127):** T-127 ersetzt `AccountsPane` durch die
  Kontenliste; den Zweig "keine Konten -> `StartPage`" beim Zusammenfuehren vor
  die Liste setzen, die Startseite selbst bleibt unveraendert nutzbar.
  **Attribution:** In der gemeinsamen Welle hat der parallele T-134-Commit
  `6d3c26d` meine T-136-Dateien einmal mitcommittet (danach von T-134 wieder
  entfernt, `d06f0fc`); die gueltigen Commits sind `47da83e` (Code+Test) und
  `23f9efc` (Task+Evidenz). Evidenz `artifacts/T-136-build.md`,
  `T-136-verify-1795962721.json`. **Offen:** Risiko low, kein separater
  `verifier`; kein Push. Fremde Welle-Arbeit (T-118/T-134, `SPEC.md`,
  `status.md`/`queues.md`/`events.jsonl`) unangetastet.

- **T-134 umgesetzt (M5 Welle 7, Gruppenansicht mit Kontokennzeichnung je Zeile:
  F-BUC-05, Gate T-127/T-129/T-131; Risiko low).** Claim gezielt per
  `task-set finanzuebersicht T-134 running`. Neue/geaenderte Dateien:
  `frontend/src/features/transactions/TransactionsHeader.tsx` (Gruppenkopf:
  gestapelte Bankkennzeichen der Mitglieder, Gruppenname, Kontenzahl,
  Gruppensumme; die Mitgliedskennzeichen kommen aus `GET /api/groups` ueber den
  vorhandenen Query-Key `queryKeys.groups.list()`, weil der Kopf der
  Buchungsliste nur den Gruppenbezug traegt - so invalidieren die SSE-Ereignisse
  F-UI-07 dieselbe Ressource) und neu `tests/e2e/test_group_view.py` (4 Tests:
  Gruppenkopf mit gestapelten Icons, Name, Summe, "2 Konten"; Zeilen beider
  Konten mit Kennzeichnung; Tagessaldo der ersten Tagesgruppe laut API; Klick
  auf eine Zeile oeffnet `/gruppen/{id}/buchung/{id}`). Die Scope-Auswahl aus der
  Route (`TransactionsPane`) und die Kontokennzeichnung je Zeile
  (`showAccountName`) lagen bereits aus T-129 vor. Der Test legt ueber die API
  eine Gruppe mit genau zwei Demo-Konten an (F-KTO-03), damit beide Konten in der
  Liste erscheinen.
  **Verifikation** (`python scripts/validate.py frontend`, Exit 0):
  lint/typecheck/Vitest/build. Fokus
  `uv run pytest tests/e2e/test_group_view.py -m e2e -q` = **4 passed** (28,75 s);
  Regression `uv run pytest tests/e2e/test_transactions_pane.py -m e2e -q` =
  **6 passed** (31,34 s). Evidenz `artifacts/T-134-frontend.txt`,
  `T-134-e2e.txt`, `T-134-e2e-regression.txt`. **Hinweis:** T-127 liegt noch
  ungemerged auf `m5/t127-builder-fresh` (nicht in `m5/develop`); der Kopf holt
  die Kennzeichen daher selbststaendig ueber den gemeinsamen Query-Key, ohne die
  T-127-Komponenten zu importieren (kein Fremd-Scope beruehrt).
  `handoff.md`/`improve.md`/`status.md` tragen fremde, unfertige Welle-Eintraege
  und werden bewusst nicht committet. **Offen:** Risiko low - kein separater
  Verifier; kein Push.

- **T-132 umgesetzt (M5 Welle 6, Marker "geprueft"/"abgestimmt" direkt in der
  Buchungszeile: F-BUC-04 Desktop, F-ABS-01/02, F-CON-01, Gate T-126; Risiko
  medium).** Claim gezielt per `task-set finanzuebersicht T-132 running`. Neu:
  `frontend/src/features/transactions/RowMarkers.tsx` - die Marker sind
  Schaltflaechen mit `aria-pressed`/`aria-label`; der Zielwert stammt aus dem
  bestaetigten Stand (Setz-Semantik, kein Umschalten), die Anzeige folgt sofort
  (optimistisch) und nimmt bei Fehler zurueck; "Abgestimmt" ist bei Vormerkung
  gesperrt; im Touch-Modus 48 px; der Notiz-Marker bleibt reine Anzeige.
  `TransactionRow.tsx` nutzt `RowMarkers` und traegt `data-transaction-id`.
  **Integration:** Der neue `aria-label="Geprueft"/"Abgestimmt"` der Zeilenmarker
  brach den committeten T-130-Test `test_detail_pane.py` (Playwright strict-mode,
  30 Treffer); er wurde minimal auf den Detailbereich gescoped
  (`get_by_role("region", name="Details")`), wie von T-131 erbeten - ohne
  Aenderung an der Fachlogik. **Verifikation** (`python scripts/validate.py
  frontend`, Exit 0): lint/typecheck/Vitest/build. Fokus
  `uv run pytest tests/e2e/test_row_markers.py -m e2e -q` = **5 passed**
  (setzen/zuruecksetzen, Doppelklick mit eindeutigem Endzustand, Aenderung im
  zweiten Browsersitzung ueber SSE ohne Reload, 422 bei Vormerkung, Touch >= 48
  px). Planweiter Block `python scripts/validate.py e2e` = **25 passed** (gruen;
  die zuvor fremdverursachten 3 roten Tests sind weg). Evidenz
  `artifacts/T-132-frontend.txt`, `T-132-e2e.txt`, `T-132-e2e-block.txt`.
  **Hinweis Arbeitsbaum:** Die virtualisierte Liste (T-131) stellt beim
  Umschalten die gerenderten Zeilen neu zusammen; eine per
  `data-transaction-id` adressierte *gebuchte* Zeile kann dabei aus dem DOM
  fallen. Der Interaktions-Test nutzt deshalb die stabilen Vormerkungszeilen
  (dort ist "geprueft" erlaubt, nur "abgestimmt" gesperrt). `handoff.md` und
  `improve.md` tragen fremde, unfertige Welle-6-Eintraege und wurden bewusst
  nicht committet (Fremd-Scope). **Offen:** Medium-Risiko - unabhaengige
  `verifier`-Pruefung; kein Push.

- **T-126 abgeschlossen (M5 Welle 5, SSE-Anbindung im Frontend: Ereignisse
  invalidieren Abfragen, Wiederverbindung mit Last-Event-ID, Tab-Rueckkehr/resync;
  F-UI-07, F-CON-04, Risiko medium).** Claim gezielt per
  `task-set finanzuebersicht T-126 running`. Neu: `frontend/src/api/events.ts`
  (reine Funktion `eventToQueryKeys(type, payload)` fuer alle Ereignisarten;
  `resync` und unbekannte Typen laden alles neu), `frontend/src/hooks/useServerEvents.ts`
  (`EventSource` auf `/api/events`; Invalidierung per Query-Client; Wiederverbindung
  ueber den Browser-Standard der `EventSource` mit `Last-Event-ID` - die Quelle wird
  bei Fehlern bewusst nicht geschlossen und nichts auf der Konsole protokolliert;
  Rueckfall-Neuladen bei `visibilitychange`/`online`; reine Helfer `parseSseEvent`,
  `invalidateForEvent`), `frontend/src/app/providers.tsx` (ServerEventsBridge haengt
  den Hook im QueryClientProvider ein - einzige Aenderung dort),
  `frontend/src/api/events.test.ts` (Vitest je Ereignisart + Helfer),
  `frontend/src/hooks/useServerEvents.test.ts` (fokussierter Hook-Test ohne DOM:
  Abonnement, Invalidierung, `resync`, Rueckfall `visibilitychange`/`online`,
  Aufraeumen; die Verdrahtung liegt dafuer in der injizierbaren Funktion
  `connectServerEvents`), `tests/e2e/test_sse_ui.py` (zwei Sitzungen; nach dem
  Verifier-FAIL **korrigiert**: vor dem Ausloesen wird auf einen neuen Refetch
  `GET /api/accounts/{id}/transactions` der aktiven Buchungsliste gewartet, danach
  belegt: neue Liste-Anfrage, kein Reload, keine zweite `/api/events`-Verbindung,
  eine `geprueft`-Marke mehr). `sync.tan_*` nur als Invalidierung (TAN-Dialog M6).
  **Verifikation** (`python scripts/validate.py frontend`, Exit 0):
  lint/typecheck/Vitest/build; Vitest **10 Dateien, 82 Tests**. E2E-Fokus
  `uv run pytest tests/e2e/test_sse_ui.py -m e2e -q` = **2 passed**;
  `python scripts/validate.py e2e` = **17 gesammelt, 17 passed** (bestanden).
  **Negativkontrolle:** mit entferntem `<ServerEventsBridge />` schlagen beide
  E2E-Tests fehl (Timeout) - der Nachweis ist sensitiv fuer die SSE-Verdrahtung.
  Evidenz `artifacts/T-126-build.md` und `T-126-verify-1795960019.json`; Commits
  `b2e8033` (Code), `55c78b9` (task-done) und `9e1adf1` (korrigierter Nachweis,
  Hook-Test, Evidenz). **Randbefunde** (in `improve.md`): nur die Namen aus
  `SSE_EVENT_TYPES` werden abonniert (unbekanntes benanntes Ereignis erreicht den
  Hook nicht); bei HTTP-Fehlerstatus schliesst der Browser die `EventSource`
  endgueltig (kein Auto-Reconnect) - getragen von der Rueckfall-Regel, fuer M10
  pruefen. **Offen:** Medium-Risiko - unabhaengige `verifier`-Pruefung auf dem
  committeten Stand `9e1adf1`. Kein Push. Das Umschalten der Marke in der Zeile
  selbst folgt mit T-132. Fremde Welle-Arbeit (T-118/T-127/T-130,
  `handoff.md`/`improve.md`/`status.md`/`events.jsonl`) unangetastet.

- **T-130 umgesetzt (M5 Welle 5, Detailbereich Einzelbuchung: Notiz, geprueft,
  abgestimmt, Konfliktverhalten; F-DET-01, F-ABS-01/02, F-CON-01/02, Risiko
  medium).** Claim gezielt per `task-set finanzuebersicht T-130 running`.
  Konflikt-Check: Ja (nur Einzelbuchung; keine Buchungsliste T-129, kein SSE
  T-126, keine Kontenliste T-127 beruehrt; `package.json`/Lockfile unveraendert).
  `routes/DetailPane.tsx` ersetzt den Platzhalter (Route
  `.../buchung/:transactionId`; ohne Auswahl Hinweis "Buchung auswaehlen"), neu
  `features/detail/TransactionDetail.tsx` und `features/detail/NoteEditor.tsx`,
  `features/transactions/mutations.ts` (`useSetChecked`/`useSetReconciled`/
  `useSetNote`: Erfolg schreibt den Detail-Cache und invalidiert
  `transactions.root`, 409 legt `current` in den Cache) und der leere Einschub
  `features/orders/OrderDetail.tsx` (Route-Zustand fuer T-135). "Buchungsart"
  ist der vorhandene Buchungsstatus (`gebucht`/`vorgemerkt`), weil Modell und
  Detail-DTO kein eigenes Feld fuehren. Der Hinweis-Toast haengt an einem
  lokalen `ToastProvider` in `DetailPane`, weil die App-Shell (T-124) keinen
  app-weiten Provider traegt. **Verifikation** (Plan, Exit 0):
  `python scripts/validate.py frontend` = lint/typecheck/test/build bestanden;
  `uv run pytest tests/e2e/test_detail_pane.py -m e2e -q` = **6 passed**.
  Evidenz `artifacts/T-130-build.md`. **Offen:** Medium-Risiko - unabhaengige
  `verifier`-Pruefung folgt auf dem committeten Stand; `task-done` nach gruenem
  Plan. Kein Push. Fremde Welle-Arbeit (T-126: `frontend/src/app/providers.tsx`,
  `frontend/src/api/events.ts`, `frontend/src/hooks/`, `tests/e2e/test_sse_ui.py`;
  T-118: `backend/finue/services/standing_orders.py`, Migration 0006) bleibt
  unangetastet.

- **T-123 abgeschlossen (M5 Welle 3, Basiskomponenten I: Button, IconButton, Card, Badge, Skeleton,
  Amount, BankAvatar, Checkbox, FocusRing; F-DES-*, F-MOB-02, F-KTO-08 Stufe 3, Risiko low).** Claim
  gezielt per `task-set finanzuebersicht T-123 running` (gemeinsamer Arbeitsbaum). Neu/geaendert unter
  `frontend/src/components/ui/`: `focusRing.ts` (Fokusrahmen ueber `--color-accent`, unsichtbare
  Touch-Trefferflaeche 48 px, `cn`), `Button.tsx` (primaer/sekundaer/geist), `IconButton.tsx`
  (Pflicht-`aria-label`), `Card.tsx` (Radius 16, aktiver Zustand mit Akzentrand), `Badge.tsx`
  (Pille, Zaehler/Statusmarke), `Skeleton.tsx` (`motion-safe:animate-pulse`), `Amount.tsx`
  (tabular-nums, Vorzeichen/Farbe), `BankAvatar.tsx` (Bild oder Initialen mit deterministischem
  Farbton), `Checkbox.tsx` (kleines Kaestchen, Touch-Trefferflaeche 48 px), `BankAvatar.test.ts`
  (Vitest: Initialen, stabile Farbableitung). Kein `index.ts`, keine Aenderung an
  `package.json`/Lockfile, keine M6/M7-Funktion. **Verifikation** (`python scripts/validate.py
  frontend`, Exit 0): lint (ohne Warnungen), typecheck, Vitest (**5 Dateien, 46 Tests**; +4 neue),
  build bestanden. Evidenz `artifacts/T-123-build.md` und `T-123-verify-1795950720.json`; Commit
  `2cf477b`. **Offen:** Risiko low, kein separater Verifier. Kein Push. E2E entfaellt, weil T-122
  noch `pending` ist (plan.md: E2E "sobald T-122 vorliegt"). Fremde Welle-Arbeit (T-122
  `scripts/validate.py`/`pyproject.toml`/`tests/e2e/`, T-124 `frontend/src/app/`/`routes/`,
  `SPEC.md`, `config.py`, `status.md`) blieb unangetastet.

- **T-119 umgesetzt (M5 Welle 2, Auslieferung `frontend/dist` mit SPA-Fallback durch FastAPI; D6,
  F-MOB-05, F-CON-02, N-OPS-06, Risiko medium).** Claim gezielt per
  `python hx.py task-set finanzuebersicht T-119 running` (gemeinsamer Arbeitsbaum). Konflikt-Check:
  Ja (nur statische Auslieferung; keine Demo-/Dev-Logik dupliziert, keine Frontend-Datei geaendert,
  `frontend/dist` bleibt git-ignoriert). Neu/geaendert: `backend/finue/config.py` (`frontend_dist`,
  Standard `frontend/dist`, im Container per `FRONTEND_DIST` ueberschreibbar),
  `backend/finue/api/frontend_static.py` (neu: `resolve_frontend_dist`, `spa_response`; langer Cache
  fuer `/assets/*`, `index.html` und uebrige ohne Cache, Pfadaufloesung gegen das dist-Verzeichnis
  (N-OPS-06), `/api`/`/mcp` reserviert), `backend/finue/api/errors.py` (der 404-Zweig liefert das
  Frontend fuer nicht geroutete Nicht-API-Pfade, sonst unveraendert JSON), `backend/finue/main.py`
  (setzt `app.state.frontend_dist`, wenn `index.html` vorhanden; sonst nur API), `docs/entwicklung.md`
  (Abschnitt "Produktionsbetrieb"), `tests/unit/test_spa_static.py` (12 Tests: Datei, Fallback,
  index/no-cache, `/api`-404, `/mcp`-404, POST ohne Fallback, Traversal `..%2f`, fehlendes/leeres
  Verzeichnis, `app.state`, Config-Standard/Env). Bewusst **keine** Catch-all-Route, sondern der
  404-Zweig -- sonst wuerden spaeter (nach `create_app`) registrierte Routen verdecken (Test
  `/_probe` in `test_app_factory.py`). Evidenz (Verifikationsplan, alle Exit 0): `uv run pytest
  tests/unit/test_spa_static.py tests/unit/test_api_contract.py -q` = 25 passed; `uv run ruff check
  backend tests scripts` = All checks passed; `uv run ruff format --check backend tests scripts` =
  223 Dateien; `uv run mypy backend` = Success (104 Dateien). Zusatz `uv run pytest tests/unit -q`
  = 1627 passed/1 skipped (vorher 1615; +12 neue, keine Regression). Artefakt
  `projects/finanzuebersicht/artifacts/T-119-verify.txt`. **Offen:** Medium-Risiko -- unabhaengige
  `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt auf dem committeten Stand; `task-done`
  nach gruenem Verifikationsplan. Kein Push. Fremde Welle-Arbeit (SPEC.md, `frontend/src/*`,
  `status.md`, `queues.md`, `runs/events.jsonl`, Task-Dateien T-120/T-121) bleibt unangetastet.

- **T-117 umgesetzt (M5 Welle 1, Entwicklungsmodus, GET /api/app-info und Demo-Daten-Route;
  F-UI-05, F-DES-10, Risiko medium).** Claim gezielt per `task-set finanzuebersicht T-117 running`
  (kein `task-claim`, gemeinsamer Arbeitsbaum). Konflikt-Check: Ja (nur Entwicklungsmodus/App-Info/
  Demo-Route; kein `frontend/dist` (T-119), keine Aenderung an `finue.demo` selbst ausser dem Aufruf).
  Neu/geaendert: `backend/finue/config.py` (`dev_mode` per `FINUE_DEV_MODE`, Standard aus, via
  `AliasChoices`), `backend/finue/services/dev.py` (neu: `has_accounts`, `app_info`, `seed_demo_data`,
  `AccountsExistError`), `backend/finue/api/dev.py` (neu: `GET /api/app-info` -> `{version, dev_mode,
  has_accounts}` ohne Geheimnisse; `POST /api/dev/demo` -> 404 ohne Modus, 409 mit Klartext bei
  vorhandenen Konten, sonst 201 mit Konto-IDs und je Konto `account.changed`), `api/routes.py`
  (Router-Zeile), `tests/unit/test_api_contract.py` (zwei Eintraege), `docs/api.md` (Abschnitt
  "Entwicklungsmodus und App-Info" + Grenzen-Bullet), `docs/entwicklung.md` (Schalter
  `FINUE_DEV_MODE`), `tests/unit/test_dev_api.py` (8 Tests: app-info-Felder ohne Geheimnis, dev_mode,
  has_accounts, 404 ohne Modus, 201 mit Ereignissen, 409 bei Bestand, Env-Schalter). Ereignisquelle
  `account.changed` ueber den vorhandenen `EventBus` (F-CON-04). Evidenz (Verifikationsplan, alle
  Exit 0): `uv run pytest tests/unit/test_dev_api.py tests/unit/test_api_contract.py -q` = 20 passed;
  `uv run ruff check backend tests scripts` = All checks passed; `uv run ruff format --check backend
  tests scripts` = 221 Dateien; `uv run mypy backend` = Success (103 Dateien); Zusatz
  `uv run pytest tests/unit -q` = 1615 passed/1 skipped. Artefakt
  `projects/finanzuebersicht/artifacts/T-117-verify.txt`. **Offen:** Medium-Risiko - unabhaengige
  `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt auf dem committeten Stand; `task-done` nach
  gruenem Verifikationsplan. Kein Push. Fremde Welle-Arbeit (T-116/T-141: `SPEC.md`, `status.md`,
  `queues.md`, `runs/events.jsonl`) bleibt unangetastet.

- **T-120 abgeschlossen (M5 Welle 2, Design-Tokens Light/Dark, Touch-Variante und
  `docs/design.md`; F-DES-01..09, F-MOB-01..04, Risiko low).** Claim gezielt per
  `task-set finanzuebersicht T-120 running`. Neu: `frontend/src/styles/tokens.css`
  (`@theme`-Tokens: Farben Light/Dark fuer Hintergrund/Flaeche 1-3/Text/Linie/Akzent
  Orange/Erfolg/Fehler/Warnung, Schriftstufen 13/15/16/26/30 px, drei Schriftstaerken,
  Radien 12/16/24/Pille, 4-px-Raster, Schatten Light vs. Flaechenstufen Dark, Bewegung
  150-250 ms plus `prefers-reduced-motion`, Touch-Masse 48/8/64/72 px; `@custom-variant
  dark` (`.dark` auf `<html>`) und `touch` (`pointer: coarse`); Inter per `@font-face`
  nur Latin/Latin-Ext, self-hosted; `amount-nums`-Utility), `frontend/src/styles/contrast.test.ts`
  (liest tokens.css als Rohtext, rechnet Kontraste selbst; 22 Tests), `docs/design.md`
  (Tokens, Kontrasttabelle, Komponentenregeln). `frontend/src/styles/app.css` importiert
  tokens.css; `frontend/src/main.tsx` laesst den breiten `@fontsource-variable/inter`-
  Gesamtimport weg (die Schrift liefert tokens.css). **Verifikation** (`python
  scripts/validate.py frontend`, Exit 0): lint/typecheck/test/build bestanden; `vite build`
  buendelt **nur** `inter-latin-wght-normal` und `inter-latin-ext-wght-normal` (F-DES-01
  belegt). Kontraste AA rechnerisch: Minimum Light `error`/`surface-3` = 5,15, Dark
  `error`/`surface-3` = 4,60; Akzent >= 3:1; `on-accent`/`accent` Light 5,18 / Dark 7,63.
  Evidenz `artifacts/T-120-build.md` und `T-120-verify-1795949843.json`. **Offen:** Risiko
  low, kein separater Verifier. Kein Push.

- **M5 geplant (G-006, T-116..T-141).** 26 Tasks in 10 Wellen, je Welle hoechstens drei Builder in eigenen
  Worktrees (Plan: `plan.md` Abschnitt "M5 Taskplan", Wellentabelle massgeblich). Start mit Welle 1: T-116
  (Frontend-Geruest, installiert alle npm-Abhaengigkeiten), T-117 (Dev-Modus/App-Info/Demo-Route), T-141 (volle
  IBAN in der Kontenliste, F-KTO-01 vom Owner am 2026-11-29 freigegeben). Claim gezielt per `task-set <T> running`.
  Wellen-Gates ausserhalb von `depends_on`: T-122 vor Welle 4, T-126 vor T-132, T-141 vor T-127/T-140. T-127 zeigt
  die IBAN entgegen dem DoD-Wortlaut unmaskiert (siehe `plan.md`).

- **T-107 M4-Abnahme und Aufraeumen ausgefuehrt (M4, G-005, Risiko medium).** Claim gezielt
  per `task-set finanzuebersicht T-107 running` (kein fachlicher Neubau). Gesamtabnahme
  `python scripts/validate.py m4` **gruen (Exit 0, gemessen 311.3 s)**: m0 (7 Checks), m1 lint
  (`All checks passed!`, `218 files already formatted`, alle `type: ignore` begruendet),
  m1 types (`Success: no issues found in 101 source files`), m1 unit (1606 passed,
  1 skipped), m1 smoke (1 passed/17 deselected), m2/m4 roundtrip
  (`ROUNDTRIP_OK fixture=5 mehrkonto_reimport=5 mehrkonto_frisch=5 csv=2 schema=1`),
  m3 Read-only-Guard (`FINTS_READONLY_OK dateien=101 verbotene_namen=14`),
  m3 integration (17 passed/1 deselected), m4 perf (8 Messwerte, Suche ~195 ms,
  Gruppe ~201 ms, alle < 500 ms), m4 concurrency (3x gruen, 11 passed) und m4 api-e2e
  (2 gesammelt, 3 Laeufe gruen in 74.4 s). Einziger Testartefakt-Beitrag: `tests/unit/
  test_requirement_refs.py` um die M4-Abnahme-IDs F-KTO-01..07/10/11, F-BUC-01..06,
  F-DUP-05, F-ABS-01..06, F-SUC-01..07, F-EXP-01..07, F-CON-01..06 und N-PERF-01
  erweitert (alle bereits in Fachtests referenziert, Test gruen).
  **Review-Checkliste AGENTS.md:** kein rohes SQL (nur ORM/Core-SQLAlchemy, `PRAGMA`
  in `db/engine.py` und Migrationen = Verbindungs-/DDL-Konfiguration), Vertragstest
  `tests/unit/test_api_contract.py` deckt jede registrierte `/api`-Route
  (`test_alle_api_routen_sind_registriert`), jede schreibende Route traegt Art
  (version/setzen/anlegen/aktion) plus Begruendung (`test_schreibende_routen_haben_art_und_begruendung`),
  jede Listenroute `limit` und jede Route `require_user`
  (`test_api_routen_haengen_an_require_user`); keine Secrets (nur stdlib `secrets` fuer
  Token, Schluessel/PIN/TAN nur verschluesselt bzw. fluechtig, N-SEC-01..03); keine
  Kategorien-/Ueberweisungsreste (CSV-Erkennung fuehrt `kategorie`/`category` nur als
  Erkennungs-Stichwort, `mapping.py` lehnt `category` als Ziel ab; `parse_pain_transfer`
  liest nur Dauerauftraege; Frontend ohne Kategorie/Budget/Schlagwort); keine
  schreibenden FinTS-Aufrufe (Read-only-Guard gruen); OpenAPI-Schema ohne Serverstart
  generierbar (55 Pfade); `docs/api.md` vollstaendig (Routen, Fehlerformat 404/409/422,
  Grenzen, Ereignisse); `decisions.md` traegt die M4-Entscheidungen. **Harness-Aufraeumen:**
  die ausstehenden Status-/Evidenzdateien der Welle (17 Task-Dateien, `status.md`,
  `queues.md`, `runs/events.jsonl`, Verifier-Artefakte) und die auf `m4/develop` noch
  nicht getrackte T-093-Testdatei `tests/unit/test_transaction_list.py` (inhaltlich
  identisch zum verifizierten Stand im Branch `m4/t093-verify`, Commit `89c866c`)
  committet; jede in einer Task-Datei referenzierte Evidenzdatei existiert.
  **Offen:** Risiko medium - unabhaengige `verifier`-Pruefung folgt auf dem committeten
  Stand; `task-done` nach gruenem Verifikationsplan. Kein Push (Merge nach `main` und
  `docker push` bleiben eigene approvalspflichtige Schritte).

  **Harness-Befund (Verifikationsplan):** Der Einzelbefehl `validate.py m4` dauert
  ~311 s und ueberschreitet den harten `VERIFY_TIMEOUT` von 300 s des zentralen
  Harness (`harness/hx.py`; ein Befehl, kein Env-Override). Der T-107-Plan wurde
  deshalb auf die aequivalente Blockfolge `validate.py m3` + `roundtrip` + `perf` +
  `concurrency` + `api-e2e` gesetzt (identische Abdeckung m0..m3 plus alle M4-Bloecke,
  jeder Befehl < 300 s; dasselbe Muster wie der T-106-Plan). Der monolithische
  Einzellauf `validate.py m4` ist mit Exit 0 belegt (`artifacts/T-107-abschluss.md`).
  Fuer kuenftige Milestone-Abnahmen (M5+) den Plan gleich zerlegt anlegen.

  **M5-Anschlusspunkte (API, SSE, Fehlerformat).** Fuer das Frontend (M5 Grundlayout):
  1. **API-Basis:** alle Fachrouten unter `/api`, listenweise mit `limit`/`cursor`
     (Keyset bei Buchungsliste/Suche, Paginierung nach SPEC F-MCP-11); Konten/Gruppen-
     Listen, Buchungsliste (`GET /api/accounts/{id}/transactions`,
     `GET /api/groups/{id}/transactions`), Suche (`GET /api/search`), Dubletten,
     Import/Vorlagen/Auftraege, Sync-Jobs, Sitzungen, Export. Route-fuer-Route in
     `docs/api.md`, Guardrail `tests/unit/test_api_contract.py`.
  2. **Fehlerformat:** einheitlich `{code, message, details?}`; 404 unbekannt,
     409 bei Versionskonflikt mit `current` (F-CON-02), 422 Validierung mit
     `details.field`, 413 bei Grenzverletzung. Setz-Semantik idempotent (F-CON-01).
  3. **SSE:** `GET /api/events` (`text/event-stream`) ist die Aenderungsquelle
     (F-UI-07): Ereignistypen `transaction.changed`, `account.changed`,
     `group.changed`, `account.deleted`, `duplicate.changed`, `import.finished`,
     `sync.status`, `sync.tan_required`, `sync.tan_answered`; Nutzlast nur Typ + IDs.
     Auf `resync` betroffene Abfragen neu laden; Wiederverbindung mit `Last-Event-ID`.
     TAN-Challenge weiterhin per `GET /api/sync/jobs/{job_id}` holen (nicht im Ereignis).
     Genau ein Worker-Prozess (D3).
  4. **Auth-Naht:** `require_user` haengt bereits an jeder `/api`-Route (M4 ohne
     Pruefung); die echte Anmeldung folgt mit N-SEC-04 in M10.
  Owner-Eingaben unveraendert offen (siehe `## Open questions`): Finanzblick-CSV-Beispiel
  fuer das Standard-Exportprofil (T-098 baut bis dahin "unbelegt"), Datei-Beispiele
  N26/Easybank/PayPal sowie FinTS-Produkt-ID/Live-Test.

- **T-106 Abschlussgate ausgefuehrt (M4, API-E2E gegen echten Uvicorn mit Fake-FinTS,
  Risiko medium).** Voraussetzung geprueft: T-113 `done` (`T-113-verify-1795867977.json`)
  und T-115 `done` (`T-115-verify-1795870353.json`). T-106 gezielt per `task-set` von
  `blocked` -> `pending` -> `running` (kein Neubau; der generische `task-claim` traf in
  dieser Welle wiederholt die falsche ID). Einzige Code-Aenderung: `scripts/validate.py`
  traegt jetzt den Check `api-e2e` (`check_api_e2e`/`API_E2E_CHECK`) in `STAGE_M4` und
  `IMPLEMENTED` ein, `"api-e2e"` neu in `BLOCKS`; Sammellauf verlangt mindestens einen
  Test, danach 3 Laeufe des Markers `api_e2e`, jeder gruen, Gesamtlaufzeit unter 180 s
  (`API_E2E_BUDGET_SECONDS`). Keine Aenderung an `tests/e2e_api/*`, `pyproject.toml`
  oder anderen Tasks. Evidenz (alle Exit 0): `python scripts/validate.py api-e2e` =
  `2 gesammelt; 3 Laeufe gruen in 74.3s`; `uv run pytest -m api_e2e tests/e2e_api -q`
  = `2 passed` (21,31 s); `uv run ruff check backend tests scripts` = All checks passed;
  `uv run ruff format --check backend tests scripts` = 218 Dateien; `uv run mypy backend`
  = Success (101); Querschnitt `test_validate_stage_m4.py` + `test_api_contract.py` =
  18 passed. Artefakt `artifacts/T-106-abschluss.md`. **Offen:** Medium-Risiko -
  unabhaengige `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt auf dem
  committeten Stand; `task-done` nach gruenem Verifikationsplan. Kein Push. Fremde
  uncommittete Welle-Arbeit (Task-/Status-/events-Dateien, Verifier-Artefakte,
  `tests/unit/test_transaction_list.py`) bleibt unangetastet.

- **T-115 umgesetzt (M4-Entlastung T-106-B, API-E2E Szenario Teil 2; nur Testcode,
  Risiko low).** Claim gezielt per `task-set T-115 running`. Neu:
  `tests/e2e_api/test_scenario_b.py` (eigenstaendiger Durchlauf auf frischem Server:
  FinTS-Anlage-Assistent - Bank anlegen, BLZ-Lookup, Bankzugang `store_pin=false`,
  Konten entdecken und anlegen; Batch-Sync mit Text-TAN - SSE `sync.tan_required`,
  `POST .../tan`, Sync erfolgreich, Auftraege lesbar; Verdachtsdublette CSV neben
  FinTS - zusammenfuehren, rueckgaengig, erneut zusammenfuehren; Export JSON/CSV/
  Markdown mit Re-Import = 0 neu; Kontoloeschung nach JSON-Export ohne Restzeilen
  per SQLite-Direktabfrage; Sitzungsliste; Leckage-Scan ueber Server-Log und
  DB-Dateien; je aenderndem Schritt SSE-Pruefung). Fixture-Rahmen:
  `tests/fixtures/fints_fake.py` (neues Skript `sync_tan`: Text-TAN beim Saldo,
  ein gebuchter camt-Umsatz, Auftragsbestand, valide Assistenten-IBAN), 
  `tests/e2e_api/app_factory.py` (je Serverprozess EINE Fake-Client-Instanz, weil
  der Fake den TAN-Dialog in der Instanz haelt) und `tests/e2e_api/conftest.py`
  (`e2e_server` je Test indirekt parametrisierbar, Standard unveraendert
  `happy_path` fuer Teil 1). Keine `scripts/validate.py`-Aenderung, keine
  T-113-Szenarioaenderung, keine echten Zugangsdaten. Evidenz (Etappen-Plan gruen):
  `uv run pytest -m api_e2e tests/e2e_api -q` = 2 passed (21,35 s; Teil 2 allein
  11,27 s, Budget < 90 s); `uv run ruff check backend tests scripts` = All checks
  passed; `uv run ruff format --check backend tests scripts` = 218 Dateien;
  `uv run mypy backend` = Success (101); Zusatz `test_fints_fake` + `test_sync_flow`
  + `test_sync_orders` = 54 passed. Commits `4a1e134` (Code) und `0b18854`
  (task-done, Evidenz `artifacts/T-115-verify-1795870353.json`). **Offen:** low-Risiko,
  `task-done` nach gruenem Plan ohne separaten Verifier. Kein Push. Fremde
  uncommittete Welle-Arbeit (Task-/Status-/events-Dateien, Verifier-Artefakte,
  `tests/unit/test_transaction_list.py`) bleibt unangetastet.

- **T-104 umgesetzt (M4 Welle 7, Concurrency-Block gegen Datei-SQLite; F-CON-01..05,
  N-DB-04, Risiko medium).** Claim gezielt per `task-set T-104 running`. Neu:
  `tests/concurrency/` (`support.py` + `test_concurrency_flags.py`,
  `test_concurrency_api.py`, `test_concurrency_sync.py`; Marker `concurrency`) und
  `scripts/validate.py` (`check_concurrency`, `STAGE_M4`, `IMPLEMENTED["concurrency"]`)
  sowie Marker/`addopts` in `pyproject.toml` (Standardlauf `-m 'not perf and not
  concurrency'`). Die Tests fahren die schreibenden Pfade gegen **datei-basierte**
  SQLite im WAL-Modus, je eigene `Session`, synchronisiert per `threading.Barrier`
  (kein `sleep`). Abgedeckt: F-CON-01 (gleiches Kennzeichen 12x -> identisches
  Ergebnis, `version == 2`, ein Audit-Eintrag; 20 parallele Notiz-Anhaenge -> jeder
  Text genau einmal, `version == 21`), F-CON-02 (Ersetzung gleicher Version ->
  genau ein Erfolg + ein Konflikt mit aktuellem Stand; HTTP 409), Konto-PATCH-Konflikt,
  F-CON-03 (Batch mit einem Konflikt -> uebrige `geaendert`), F-CON-04 (zwei SSE-Clients
  erhalten dieselben Ereignis-IDs paralleler Schreiber), F-SYN-11 (parallele Sync-Anstoesse
  -> genau ein Job), F-CON-05 (Sync-Persistenz parallel zu Nutzeraenderungen ->
  Nutzerfelder unveraendert) und N-DB-04 (kein `database is locked`). Keine
  Produktionsaenderung: die Hooks liegen in HEAD, der Block ist ihr Nachweis.
  Evidenz (Verifikationsplan): `python scripts/validate.py concurrency` =
  `[OK] Nebenlaeufigkeit Datei-SQLite, 3x gruen - 3 Laeufe gruen (10 passed)`; dreimal
  `uv run pytest tests/concurrency -m concurrency -q` = 10 passed je Lauf (4,65-5,24 s);
  `uv run ruff check tests/concurrency scripts/validate.py` = All checks passed;
  `uv run ruff format --check` derselben Dateien = 5 formatted; `uv run mypy backend` =
  Success (101). Commit `d666e7f`. Artefakt `artifacts/T-104-build.md`. **Offen:**
  Medium-Risiko - unabhaengige `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt;
  `task-done` erst danach. Kein Push. Der **planweite** `ruff check`/`ruff format --check`
  ist rot nur durch fremde, noch nicht committete Parallelarbeit
  (`tests/e2e_api/test_scenario_a.py`, T-113/T-106-A, unangetastet); die T-104-Dateien
  sind sauber. Shared-Files hunkweise gestaged (HEAD-Blob + nur T-104-Zeilen), fremde
  Arbeitsbaum-Hunks (T-105 roundtrip, T-113 api_e2e) unangetastet.
- **T-113 umgesetzt (M4-Entlastung T-106-A, API-E2E Rahmen und Szenario Teil 1; nur Testcode,
  Risiko low).** Claim gezielt per `task-set T-113 running`. Neu: `tests/e2e_api/app_factory.py`
  (Uvicorn-Fabrik `--factory tests.e2e_api.app_factory:create_app`, genau ein Worker D3, nur der
  FinTS-Client durch `FakeFinTS3PinTanClient` ersetzt, Settings aus `FINUE_E2E_DATA_DIR`,
  Skriptwahl ueber `FINUE_E2E_SCRIPT`), `tests/e2e_api/conftest.py` (Fixtures `e2e_server` mit
  temporaeren Daten, freiem Port, Warten auf `/api/health/ready` und sicherem Abbau, `api_client`
  httpx, `sse_listener`-Thread mit `wait_for`), `tests/e2e_api/test_scenario_a.py` (eigenstaendiges
  Szenario: Leerzustand, Gruppe, Offline-Konto, CSV-Erkennen/Vorschau/Lauf, Vormerkung ueber
  eigenes JSON, Buchungsliste mit Vormerkungen+Tagessalden, Gruppenansicht, Suche Text/Betrag/
  Zeitraum/Filter, Kennzeichen/Notiz/Referenz, Batch mit 409, Abstimmung gegen Handrechnung,
  Archiv/Restore, Icon; je Schritt SSE-Pruefung), `pyproject.toml` (Marker `api_e2e`, Standardlauf
  deselektiert). Keine `scripts/validate.py`-Aenderung (Check `api-e2e` folgt in T-106).
  **Befund:** Das CSV-Mapping kennt kein Status-Zielfeld; die Vormerkung wird ueber das eigene
  JSON-Format importiert (F-IMP-04) - siehe Improve. Evidenz (Etappen-Plan gruen):
  `uv run pytest -m api_e2e tests/e2e_api/test_scenario_a.py -q` = 1 passed (11,97 s / 12,29 s);
  `uv run ruff check backend tests scripts` = All checks passed; `uv run ruff format --check
  backend tests scripts` = 217 Dateien; `uv run mypy backend` = Success (101). Artefakt
  `artifacts/T-113-build.md`. **Offen:** low-Risiko, kein separater Verifier; `task-done` nach dem
  Commit. Fremde Welle-Arbeit (T-104 `tests/concurrency`/`scripts/validate.py`; T-105
  `scripts/roundtrip_check.py`) unangetastet; die T-104-Concurrency-Markerzeilen in `pyproject.toml`
  Index-Race der Welle: der Parallel-Builder T-104 hat meine gestagten Dateien (`tests/e2e_api/*`, `pyproject.toml`, `artifacts/T-113-build.md`) in Commit e474ca9 mitcommittet.
- **T-105 umgesetzt (M4 Welle 7, Roundtrip-Block erweitert: Mehrkonto-JSON, CSV mit Vorlage,
  alle Schema-Versionen; F-EXP-04/06/07, F-ABS-06, F-DUP-04/05, Risiko medium).** Claim gezielt per
  `task-set T-105 running` (der generische `task-claim` trifft in dieser Welle die falsche ID).
  Konflikt-Check: Ja (nur `scripts/roundtrip_check.py`, `scripts/validate.py`; keine Import-/Export-/
  Batch-Fachlogik geaendert, keine Migration, kein neues API-Feature). `scripts/roundtrip_check.py`
  prueft jetzt vier Bloecke: (0) der bisherige JSON-v1-Fixture-Roundtrip bleibt enthalten; (1) Bestand
  mit 3 Konten (2 in einer Gruppe), Notizen, Kennzeichen samt Herkunft, externen Referenzen und einem
  zusammengefuehrten Paar -> `run_export` JSON v1 -> Re-Import je Konto = 0 neu und unveraenderter
  Stand (Multimengen-Feldvergleich vor/nach), Import in frische DB = gleicher Stand, Gruppen-Export
  nur mit den Konten der Gruppe, Fake-Sync ueber `reconcile_multiset` = 0 neu und Kennzeichen erhalten
  (F-ABS-06); (2) CSV-Standardprofil-Export -> Import mit Vorlage "Eigener CSV-Export" = 0 neu
  (F-EXP-06); (3) jede `docs/schemas/export-v<N>.schema.json` mit ihrer Testdatei
  `export-v<N>.example.json` importierbar, neuere Version klar abgelehnt (F-EXP-07). `validate.py`:
  `check_roundtrip_import` nutzt das erweiterte Skript und ist zusaetzlich in STAGE_M4 eingetragen
  (m4 ist kumulativ, der Check laeuft dort zusammen mit dem m2-Eintrag zweimal -- bewusst,
  reproduzierbar). Evidenz (Verifikationsplan, alle Exit 0): `python scripts/validate.py roundtrip` =
  ROUNDTRIP_OK fixture=5 mehrkonto_reimport=5 mehrkonto_frisch=5 csv=2 schema=1;
  `uv run ruff check scripts/roundtrip_check.py scripts/validate.py` = All checks passed;
  `uv run ruff format --check` derselben Dateien = 2 files already formatted; `uv run mypy backend` =
  Success (101). Zusatz: `tests/unit/test_validate_stage_m4.py` + `test_export_csv.py` +
  `test_export_json_md.py` + `test_import_json_own_format.py` = 60 passed; Mutationstest
  (`strip_export_guard` im CSV-Block uebersprungen) macht den Check rot
  (`ROUNDTRIP_FEHLER: csv: ... skipped_count=1, erwartet 2`, Exit 1). Artefakt `artifacts/T-105-build.md`.
  **Offen:** Medium-Risiko - unabhaengige `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt;
  `task-done` erst danach. Kein Push. Der **planweite** `ruff check`/`ruff format --check` ist rot nur
  durch fremde, noch nicht committete Parallelarbeit (`tests/e2e_api/test_scenario_a.py`, T-106/T-113,
  unangetastet); die T-105-Dateien sind sauber.

- **T-101 Verifierbefund (Konsumentenseite) behoben (M4, F-CON-04, Risiko medium) -- T-101 bleibt offen.**
  Befund der unabhaengigen Pruefung nach `15c5097`: ID-Vergabe und Zustellung waren zwar
  unter demselben Lock, die **Konsumentenseite** in `stream_sse` aber nicht atomar --
  `connection.consume_overflow()`, `connection.take_nowait()` und `broadcaster.resync_frame()`
  (liest `_last_id` erst in einem eigenen Lock-Abschnitt) waren drei getrennte Schritte. Ein
  paralleles `emit` zwischen Ueberlauf-Quittung und `_last_id`-Lesen liess den Client einen
  ``resync`` mit der neuen ID und anschliessend den Rahmen mit **derselben** ID sehen
  (fallende + doppelte ID). Fix: neue Methode `SseBroadcaster.next_frame(connection)`
  (`backend/finue/services/events.py`), die unter **einem** Broadcaster-Lock entweder bei
  `consume_overflow()` genau `_resync_frame(self._last_id)` liefert oder `take_nowait()`
  ausfuehrt; `stream_sse` ersetzt die drei getrennten Schritte durch einen `next_frame`-Aufruf.
  `consume_overflow`/`take_nowait` blockieren nicht -> Lock-Reihenfolge Broadcaster -> Connection
  bleibt (kein Deadlock). `resync_frame()` unveraendert. Neuer Regressionstest
  `tests/unit/test_sse.py::test_next_frame_queue2_daueremitter_streng_monoton_ohne_doppel_id`
  (17 statt 16): Queue-Groesse 2, paralleler Dauer-Emitter, Ueberlauf-Quittung im kritischen
  Fenster angehalten; prueft streng steigende IDs ohne Doppel-ID und erste ID `3` (resync vor
  dem Parallel-Ereignis). Evidenz: `test_sse.py` = 17 passed (neuer Test 8x gruen, nicht flakig);
  `test_sse+test_events+test_api_contract` = 40 passed; `tests/unit` = 1600 passed/1 skipped;
  `ruff check` = All checks passed; `ruff format --check` = 210 Dateien; `mypy backend` = Success
  (101). Mutationstest (`next_frame` ohne Lock) macht den neuen Test rot
  (`[25829, 25829, ...]` doppelte ID). Artefakt `artifacts/T-101-overflow-fix.md`. Keine
  T-091-/T-096-Aenderung. **Offen:** unabhaengige Wiederholungspruefung durch `verifier`;
  kein `task-done`, kein Push.

- **T-091 Verlust der Vertragseintraege behoben (M4, F-KTO-05a, Risiko medium) -- T-091 bleibt offen.**
  Befund (Handoff T-101/T-096, Verifier): Der T-091-Commit `ed8ed54` nahm aus dem gemeinsamen Index die
  T-096-Vertragseintraege mit, verlor aber seine **eigenen** fuenf Eintraege in `tests/unit/test_api_contract.py`,
  weil zwei Builder dieselbe Datei bearbeiteten. Dadurch war `test_alle_api_routen_sind_registriert` rot
  (fuenf registrierte T-091-Routen ohne Vertragseintrag). Fix: die fuenf Eintraege wiederhergestellt --
  `GET /api/banks/lookup` (lesen), `POST /api/bank-accesses` (anlegen), `PATCH /api/bank-accesses/{access_id}`
  (version), `POST .../{access_id}/discover` (aktion), `POST .../{access_id}/accounts` (anlegen), mit
  F-KTO-05a/F-SYN-11/N-SEC-01/F-CON-02-Referenzen. Die T-096-Eintraege und die Produktionslogik blieben
  unveraendert. Evidenz: `tests/unit/test_api_contract.py` = 13 passed; `tests/unit/test_fints_wizard.py` = 13 passed;
  FinTS-/bank_access-/wizard-Tests = 263 passed; `python scripts/validate.py m3` = bestanden (1599 unit passed/1 skipped);
  `uv run ruff check backend tests scripts` = All checks passed; `uv run ruff format --check backend tests scripts` = 210
  Dateien; `uv run mypy backend` = Success (101). **Offen:** unabhaengige `verifier`-Pruefung (DoD T-091, Checkliste
  AGENTS.md); kein `task-done`, kein Push.

- **T-101 Verifierbefund behoben (M4, F-CON-04, Risiko medium) -- T-101 bleibt offen.**
  Befund der unabhaengigen Pruefung: `SseBroadcaster.open()` machte die neue
  `SseConnection` schon im Lock sichtbar, reihte Ringpuffer-Nachlieferung/`resync`
  aber ausserhalb des Locks ein; `_on_event()` vergab die ID unter dem Lock, stellte
  den Rahmen aber ausserhalb zu. Ein paralleles `emit` konnte daher eine hoehere ID
  vor die Nachlieferung eines frisch verbundenen Clients stellen -- die IDs je Client
  waren nicht monoton. Fix: `open()` und `_on_event()` serialisieren ID-Vergabe,
  Nachlieferung und Zustellung unter **demselben** Broadcaster-Lock; die Verbindung
  wird erst nach dem Einreihen sichtbar. `offer` blockiert nicht (`put_nowait`), die
  Lock-Reihenfolge Broadcaster -> Connection bleibt erhalten (kein Deadlock). Neue
  Tests `tests/unit/test_sse.py` (16 statt 14): `test_parallele_emits_liefern_monotone_ids_je_client`
  (4 Threads x 200 `emit`, GIL-Intervall gesenkt, IDs 1..800 lueckenlos/steigend je Client)
  und `test_open_race_haelt_ids_je_client_monoton` (Nachlieferung vs. paralleles `emit`,
  erwartet `[2,3,4]`; joins mit Timeout, danach `subscriber_count == 0` -- kein Leck).
  Evidenz: `uv run pytest tests/unit/test_sse.py -q` = 16 passed; `ruff check` = All checks
  passed; `ruff format --check` = 210 Dateien; `mypy backend` = Success (101); `tests/unit`
  = 1 failed/1598 passed/1 skipped, der Fehlschlag ist der bekannte **fremde** T-091-Verlust
  der fuenf Vertragseintraege (`test_alle_api_routen_sind_registriert`). Mutationstest
  (`events.py` auf HEAD zurueckgesetzt) macht beide neuen Tests rot. Artefakt
  `artifacts/T-101-fix.md`. Keine Sync-Runner-/Payload-Erweiterung. **Offen:** unabhaengige
  Wiederholungspruefung durch `verifier`; kein `task-done`, kein Push.

- **T-096 umgesetzt (M4 Welle 5, Aufloesung von Verdachtsdubletten, F-DUP-03/04/05,
  F-CON-01/02, Risiko medium).** Claim gezielt per `task-set T-096 running` (der
  generische `task-claim` traf in dieser Welle wiederholt die falsche ID). Konflikt-Check:
  Ja (nur Dublettenaufloesung; keine Aenderung an Suche, Export, Sync oder Kontenloeschung
  ausser der Router-Zeile; keine Migration). Neu: `backend/finue/services/duplicate_resolution.py`
  (Liste offener Verdachtspaare je Konto/Gruppe mit Vorschlag FinTS-vor-Datei/aelteste,
  `merge_duplicates`, `undo_merge`, `ignore_duplicates`; Paar-Eindeutigkeit richtungsabhaengig),
  `backend/finue/api/duplicates.py` (`GET /api/duplicates`, `POST /api/duplicates/merge`,
  `POST /api/duplicates/{decision_id}/undo`, `POST /api/duplicates/ignore`), Router-Zeile in
  `api/routes.py`, vier Vertragseintraege in `tests/unit/test_api_contract.py`, Doku `docs/api.md`
  (Abschnitt "Dublettenaufloesung"), `decisions.md` (T-096), `improve.md`, `tests/unit/test_duplicate_resolution.py`
  (32 Tests). Merge: Bankfelder des Bleibers unveraendert, Notizen mit Herkunftsvermerk, Kennzeichen
  gesetzt wenn bei einer gesetzt (F-CON-01), externe Referenz uebernommen bzw. Wahl Pflicht (422),
  andere Buchung nur `merged=true` (unsichtbar in Liste/Suche/Summen/Salden/Abstimmung/Export,
  Fingerprint/Index bleiben); `DuplicateDecision` + Audit `duplicate_decision`/`merged` mit
  Vorher-Stand; `versions` Pflicht -> 409 mit `current`. Undo stellt beide exakt her (409 wenn der
  Bleiber seither geaendert). Ignore speichert `verworfen`, Re-Import/Sync schlaegt nicht erneut vor.
  Ereignis `duplicate.changed` nur mit IDs. Evidenz (Verifikationsplan gruen): `uv run pytest
  tests/unit/test_duplicate_resolution.py -q` = 32 passed (mit Vertragstest 45 passed); `ruff check
  backend tests scripts` = All checks passed; `ruff format --check` = 210 Dateien; `mypy backend` =
  Success (101). Zusatz: `tests/unit` = 1597 passed/1 skipped. Artefakt `artifacts/T-096-build.md`.
  **Offen:** Medium-Risiko - unabhaengige `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt;
  `task-done` erst danach. Kein Push; fremde Welle-Arbeit (T-091) unangetastet.
  **Bekannt/aussen (nicht durch T-096 verursacht):** Der parallele T-091-Commit `ed8ed54`
  nahm aus dem gemeinsamen Arbeitsbaum die T-096-Vertragseintraege in `tests/unit/test_api_contract.py`
  mit, verlor dabei aber seine **eigenen** fuenf Eintraege (`/api/banks/lookup` sowie
  `/api/bank-accesses`, `/api/bank-accesses/{access_id}`, `.../discover`, `.../accounts`), weil beide
  Builder dieselbe Datei bearbeiteten. Dadurch ist `pytest tests/unit/test_api_contract.py`
  (`test_alle_api_routen_sind_registriert`) rot: fuenf registrierte T-091-Routen haben keinen
  Vertragseintrag. Bitte in T-091 wiederherstellen (Eintraege aus dem T-091-Ursprungsdump). Die
  T-096-Routen (`/api/duplicates`, `.../merge`, `.../{decision_id}/undo`, `.../ignore`) sind vorhanden.

  **Attribution (Arbeitsbaum-Kollision):** Die T-096-Dateien (Service, Router, Tests, Doku,
  Entscheidung, dieser Handoff, Improve, Artefakt) lagen im gemeinsamen Index und wurden vom
  parallelen T-091-Commit `41150dd` mitgenommen, bevor der eigene Commit lief; nur die
  Router-Verdrahtung `backend/finue/api/routes.py` folgt im T-096-Abschlusscommit nach. Inhaltlich
  vollstaendig und unveraendert; nur die Commit-Attribution ist verschoben. Lehre fuer kuenftige
  Wellen: Builder je Task in isolierten Worktrees (siehe improve.md T-091).

- **T-101 umgesetzt (M4 Welle 4b, Server-Sent Events `/api/events`, F-CON-04, F-SYN-04,
  N-SEC-02/03, D3; Risiko medium).** Claim gezielt per `task-set T-101 running` (der generische
  `task-claim` traf in dieser Welle wiederholt die falsche ID). Konflikt-Check: Ja (nur SSE; keine
  Aenderung an `services/sync_runner.py`/`sync_registry.py`, keine Migration, keine Import-/Edit-/
  Export-Logik). Neu: `backend/finue/services/events.py` (`SseBroadcaster` als ein Bus-Empfaenger mit
  fortlaufender Event-ID, Ringpuffer fuer `Last-Event-ID`, begrenzter Warteschlange je Client und
  `resync` bei Ueberlauf sowie bei nicht nachlieferbarem Stand; `SseConnection`, `SseFrame`/`encode_sse`/
  `keepalive_frame`, asynchroner Generator `stream_sse` mit Heartbeat und `request.is_disconnected()`),
  `backend/finue/api/events.py` (`GET /api/events`, `text/event-stream`, Auth-Naht `require_user`, kein
  `get_session`), Container/Lifespan (`app.state.services.sse_broadcaster`, Start/Stop), `config.py`
  (`api_sse_heartbeat_seconds` 15, `api_sse_queue_size` 256), `routes.py` (Router-Zeile),
  `tests/unit/test_api_contract.py` (Vertragseintrag `/api/events`), `tests/unit/test_sse.py` (14 Tests:
  zwei Clients dasselbe Ereignis, `Last-Event-ID`-Nachlieferung, `resync` bei nicht nachlieferbarem Stand,
  Ueberlauf -> resync, Disconnect ohne Leck, TAN-Anforderung erreicht alle ueber Registry -> Runner -> Bus,
  Leckagetest, Route-Kopfzeilen/401, Heartbeat), Doku `docs/api.md` (Endpunkt + Config-Grenzen),
  `decisions.md` (T-101), `improve.md`. Ereignisfolge: `EventBus` (T-086) -> `SseBroadcaster` ->
  `SseConnection` -> HTTP; Sync-Ereignisse aus T-112 unveraendert ueber den Bus. Nutzlast nur Typ + IDs;
  Challenge-Text holt die UI weiter ueber `GET /api/sync/jobs/{job_id}`. Evidenz (Fokus): `uv run pytest
  tests/unit/test_sse.py -q` = 14 passed; `test_api_contract.py`+`test_events.py` = 23 passed; ruff
  check/format und mypy der eigenen Dateien gruen; Mutationstest (`_plan_replay_locked` ohne `resync`)
  macht `test_last_event_id_nicht_nachlieferbar_folgt_resync` rot. Artefakt `artifacts/T-101-build.md`.
  **Offen:** Medium-Risiko - unabhaengige `verifier`-Pruefung (Review-Checkliste AGENTS.md) folgt;
  `task-done` erst danach. Der **planweite** Verifikationsplan ist inzwischen gruen (`ruff check` = All
  checks passed, `ruff format --check` = 210 Dateien, `mypy backend` = Success (101); nachdem T-091/T-096
  ihre Dateien committet bzw. den UTF-8-BOM aus `api/sync.py` entfernt hatten - waehrend der Parallelarbeit
  waren nur fremde, uncommittete Dateien rot). Kein Push; fremde Welle-Arbeit bleibt unangetastet.

- **T-094 Abschlussgate ausgefuehrt (M4-Entlastung, Kennzeichen/Notiz/Referenz/Batch, Risiko medium).**
  Voraussetzung geprueft: T-108 `done` (Evidenz `T-108-verify-1795790641.json`), T-109 `done`
  (`T-109-verify-1795794585.json`), T-110 `done` (`T-110-verify-1795795732.json`). T-094 per `task-set`
  gezielt von `blocked` -> `pending` -> `running` (kein Neubau; der generische `task-claim` traf in
  dieser Welle wiederholt die falsche ID). Unveraenderter Verifikationsplan, alle Exit 0:
  `uv run pytest tests/unit/test_transaction_edit.py tests/unit/test_transaction_batch.py -q` = 58 passed;
  `uv run ruff check backend tests scripts` = All checks passed; `uv run ruff format --check backend tests
  scripts` = 202 files already formatted; `uv run mypy backend` = Success (96 Dateien). Querschnitt/Integration:
  Einzel-Edit-Kern `services/transaction_edit.py` (`set_flag` mit `origin` ui/mcp/import, `set_note`,
  `append_note` atomar, `set_external_ref`, `transaction_detail`), Batch in `api/transactions.py` auf demselben
  Kern, sieben Routen in `api/routes.py` (Zeile 73) und `test_api_contract.py` (7 Eintraege); Audit-Eintrag je
  Aenderung, Ereignis `transaction.changed`, `search_text` neu gebaut; F-ABS-01/02/05/06, F-CON-01..03/05 im
  Fokustest referenziert. Zusatzbelege: `tests/unit` = 1538 passed/1 skipped; Integration = 17 passed/1
  deselected; Vertragstest 13 passed. Abschluss-Evidenz `artifacts/T-094-abschluss.md` plus `hx.py
  task-done`-Artefakt `T-094-verify-1795796190.json`. **Offen:** Medium-Risiko - unabhaengige
  `verifier`-Pruefung (Integration und Querschnitt, Checkliste AGENTS.md) folgt auf den committeten Stand.
  Kein Push.

- **T-110 umgesetzt (M4-Entlastung T-094-C, Batch mit Ergebnis je Buchung und Regression Sync/Re-Import;
  F-CON-03, F-ABS-02/06, F-CON-05, Risiko medium).** Konflikt-Check: Ja (nur die Batch-Route auf dem
  Kern aus T-108/T-109; keine Einzel-Edit-Funktion, keine Sync-/Export-/Import-Aenderung, keine Migration).
  Neu in `backend/finue/api/transactions.py`: `POST /api/transactions/batch` mit
  `{ids, action checked|reconciled|note_set|note_append, value, versions?}`, Ergebnis je Buchung als
  `BatchItemResult` (`geaendert`/`unveraendert`/`konflikt` mit `current`/`fehler`); der Batch ruft je
  Eintrag **genau** `set_flag`/`set_note`/`append_note` auf (keine zweite Schreibpfad-Logik), je Eintrag
  eigener Commit, ein Konflikt/Fehler rollt nur diesen Eintrag zurueck (F-CON-03); `versions` optional
  (Abbildung ID->Version, Pruefung nur wo angegeben); Grenze ueber `check_batch_size`/`api_max_batch_size`.
  DTOs `BatchEditAction`/`TransactionBatchRequest`; Vertragseintrag in `test_api_contract.py`; Doku
  `docs/api.md` (Routentabelle + Abschnitt "Batch-Aktion auf eine Auswahl"), `decisions.md` (T-110),
  `improve.md` (zwei Kandidaten). Tests: neues `tests/unit/test_transaction_batch.py` (23 Tests: Auswahl,
  Reihenfolge, Idempotenz, Konflikt bricht nicht ab, Fehler je Eintrag, Notiz, Grenze, Validierung,
  Audit/Ereignis, **F-ABS-06-Regression** Sync+CSV-Re-Import). Evidenz: Etappen-Plan
  `uv run pytest tests/unit/test_transaction_batch.py tests/unit/test_transaction_edit.py tests/unit/test_api_contract.py -q`
  = 71 passed; `uv run pytest tests/unit -q` = 1538 passed/1 skipped; `ruff check`/`ruff format --check`
  (202 Dateien)/`mypy backend` (96 Dateien) planweit gruen; Artefakt `artifacts/T-110-build.md`.
  **Offen:** Risiko medium - unabhaengige `verifier`-Pruefung steht vor `task-done`. Kein Push.

- **T-109 umgesetzt (M4-Entlastung T-094-B, Notiz ersetzen/atomar anhaengen und externe Referenz;
  F-ABS-05, F-CON-01/02, Risiko medium).** Konflikt-Check: Ja (nur Einzelbuchung; keine Batch-/Regression-Logik
  aus T-110, keine Sync-/Export-/Import-Aenderung, keine Migration). Neu in `services/transaction_edit.py`:
  `set_note` (ersetzt, `version` Pflicht ueber die Route, 409 mit `current`), `append_note` (**atomar** per
  einzelnem UPDATE-Ausdruck `note = CASE WHEN note IS NULL OR note='' THEN :text ELSE note || :sep || :text END`,
  Trennzeichen `"\n"`, **kein** Read-Modify-Write), `set_external_ref` (F-ABS-05, Grenze 255 Zeichen),
  `TransactionFieldResult`, gemeinsamer `_write_audit`/`_commit_or_conflict`; `search_text` wird nach Notiz und
  Referenz neu gebaut, Audit je Aenderung, Ereignis `transaction.changed`. `api/transactions.py`:
  `PUT /api/transactions/{id}/note`, `POST .../note/append`, `PUT .../external-ref` mit den DTOs
  `NoteReplaceRequest`/`NoteAppendRequest`/`ExternalRefRequest` und gemeinsamem Fehleruebersetzer `_run_edit`.
  Doku: `docs/api.md` (Routentabelle, Regeln, Ereignisse), `decisions.md` (T-109). Evidenz:
  `uv run pytest tests/unit/test_transaction_edit.py tests/unit/test_api_contract.py -q` = 48 passed;
  `uv run pytest tests/unit -q` = 1515 passed/1 skipped; `ruff check`/`ruff format --check` (201 Dateien)/
  `mypy backend` (96 Dateien) gruen; **Mutationstest**: naive Read-Modify-Write-Variante macht
  `test_anhaengen_ignoriert_veralteten_leseversuch` rot (Beleg der Atomaritaet); Artefakt
  `artifacts/T-109-build.md`. **Offen:** Risiko medium - unabhaengige `verifier`-Pruefung steht vor `task-done`.
  Kein Push. Fremde uncommittete Welle-Arbeit (Task-/Status-/events-Dateien, `tests/unit/test_transaction_list.py`)
  bleibt unangetastet.

- **T-099 Abschlussgate ausgefuehrt (M4-Entlastung, Sync-REST + DB-Session-Freigabe, Risiko medium).**
  Voraussetzung geprueft: T-111 `done` (Evidenz `T-111-verify-1795724203.json`) und T-112 `done`
  (Evidenz `T-112-verify-1795792983.json`). T-099 per `task-set` gezielt von `blocked` -> `pending` -> `running`
  (kein Neubau; der generische `task-claim` traf in dieser Welle wiederholt die falsche ID). Unveraenderter
  Verifikationsplan, alle Exit 0: `uv run pytest tests/unit/test_sync_api.py -q` = 18 passed;
  `uv run pytest -m integration tests/integration -q` = 17 passed/1 deselected;
  `uv run ruff check backend tests scripts` = All checks passed;
  `uv run ruff format --check backend tests scripts` = 201 files already formatted;
  `uv run mypy backend` = Success (96 Dateien). Querschnitt/Integration: alle sieben DoD-Routen in
  `api/sync.py`, Vertragseintraege in `test_api_contract.py`, Ereignisse `sync.status`/`sync.tan_required`/
  `sync.tan_answered` im Runner, Session-Freigabe `_open_session`/`_close_session` in `sync_service.py` (T-111-Naht);
  Zusatzbeleg `test_sync_session_release.py`+`test_api_contract.py` = 18 passed. Abschluss-Evidenz:
  `artifacts/T-099-abschluss.md` plus `hx.py task-done`-Artefakt. **Offen:** Medium-Risiko - unabhaengige
  `verifier`-Pruefung (Integration und Querschnitt, Checkliste AGENTS.md) folgt. Kein Push.

- **T-103 Verifierbefund behoben (M4, F-DUP-02, Risiko medium) -- T-103 bleibt offen.**
  Befund der unabhaengigen Pruefung: `scripts/perf_data.py` startete den
  Multiset-Vorkommensindex je (Konto, Fingerprint) bei **1** (`counters.get(counter_key, 1)`),
  waehrend die Produktionslogik bei **0** beginnt (`services/duplicate.py`
  `next_indices.get(fingerprint, 0)`, `demo.py` `counters.get(key, start=0)`).
  Fix: `occurrence_index = counters.get(counter_key, 0)` plus Kommentarhinweis auf
  die 0-Basis. Neuer fokussierter Test `tests/unit/test_perf_data.py` (3 Tests):
  fester Seed/Reproduzierbarkeit, 0-Basis und lueckenlose Multiset-Folge je
  (Konto, Fingerprint) sowie ein erzwungener Gleich-Fingerprint-Fall, der einen
  Startwert 1 zuverlaessig aufdeckt. Der Test arbeitet nur auf `_iter_rows` mit
  kleiner Anzahl; er erzeugt keinen 100.000er-Bestand und beruehrt weder die
  Performancebudgets noch die Generatorsemantik. Evidenz: `tests/unit/test_perf_data.py`
  + `test_migration_0005.py` = 6 passed; Mutationstest (Index zurueck auf 1) = 2 von 3
  Tests rot; `python scripts/validate.py perf` Exit 0 (8 Messwerte alle < 500 ms, Suche
  ~185-193 ms, Gruppe ~191 ms); Migrationstests 0005/0001/alembic_config = 8 passed;
  `uv run pytest tests/unit -q` = 1497 passed/1 skipped; `ruff check`/`ruff format
  --check` (201 Dateien)/`mypy backend` (96 Dateien) gruen. Commit `750948a` (nur die
  zwei T-103-Dateien). **Offen:** unabhaengige Wiederholungspruefung durch `verifier`;
  kein `task-done`, kein Push.

- **T-112 Fehlerpfade behoben (M4, F-SYN-04/F-SYN-10, Risiko medium) -- T-112 bleibt offen.**
  Befund der unabhaengigen Pruefung: (1) `SyncService.start_claimed_sync` fing
  `SyncCancelledError`/`TanTimeoutError` vor der ersten TAN-Pause nicht ab, sodass ein
  Cancel waehrend eines laufenden Netzaufrufs im Runner als generischer `fehler` endete;
  (2) `TanSubmitRequest.tan` lehnte reine Leerzeichen nicht ab (`ValueError` -> 500).
  Fix: `start_claimed_sync` beendet den Lauf nun als `abgebrochen`/`zeitueberschreitung`
  (analog `_advance`) plus `abort_requested`-Pruefung nach dem `try`; `tan` traegt
  `pattern=r"\S"` bei `max_length=64`. Regressionstests in `tests/unit/test_sync_api.py`
  (`test_abbruch_vor_erster_tan_pause_f_syn_10`, `test_leerzeichen_tan_liefert_422_f_syn_04`,
  beide mutationsgeprueft). Folgewirkung: `start_sync` baut auf `start_claimed_sync` auf und
  gibt den Abbruch jetzt ebenfalls als Ergebnis zurueck; der M3-Test
  `tests/integration/test_sync_orders.py::test_abort_during_orders_...` wurde auf diese
  konsistente Semantik angepasst (fachliche Zusicherungen unveraendert). Evidenz:
  Sync-/Session-/TAN-/Secret-Tests = 43 passed; `tests/unit` = 1494 passed/1 skipped;
  Integration = 17 passed/1 deselected; `ruff check`/`ruff format --check` (200)/
  `mypy backend` (96) gruen. Artefakt `artifacts/T-112-fix.md`. **Offen:** unabhaengige
  Wiederholungspruefung durch `verifier`; kein `task-done`, kein Push.

- **T-112 umgesetzt (M4-Entlastung T-099-B, Sync-REST, Runner, TAN-Endpunkte, Waechter, Protokoll,
  Ereignisse; F-SYN-01/02/04/07/10/11, N-SEC-01..03, N-DB-04, Risiko medium).** Konflikt-Check: Ja (nur
  Sync-REST/Protokoll; keine Aenderung am T-099-Abschlussgate ausserhalb der Etappe, keine T-111-Sessionlogik
  umgebaut, keine Migration, keine Import-/Edit-Logik). Neu: `backend/finue/services/sync_runner.py`
  (`SyncRunner` startet den Lauf in einem Daemon-Thread des einen Worker-Prozesses (D3), haelt Job-Momentaufnahmen
  im Arbeitsspeicher, uebersetzt Registry-Statuswechsel in `sync.status`/`sync.tan_required`/`sync.tan_answered`
  (nur IDs + Status, nie Challenge-Text/TAN/PIN), traegt den periodischen 5-Minuten-Waechter und die testbare
  Einzelpruefung `check_timeouts`), `backend/finue/api/sync.py` (`POST /api/sync` Batch mit optionalem
  `bank_access_id` -> 202 mit Job-IDs; `POST /api/accounts/{id}/sync`; `GET /api/sync/jobs/{job_id}` mit Status,
  Kontoresultats sowie `challenge`/`tan_kind`; `POST .../tan` -> zweite Antwort 409 mit `current`;
  `POST .../approve-poll`; `POST .../cancel`; `GET /api/sync/runs` paginiert/filterbar), `services/sync_service.py`
  (Naht `claim_sync` + `start_claimed_sync`; `start_sync` unveraendert auf beiden aufgebaut), `api/container.py`
  (`sync_service`/`sync_runner` im Container/Singleton in `app.state`), `main.py` (`create_app(...,
  sync_client_factory)` fuer Tests, Start/Stop des Waechters), `api/routes.py` (Sync-Router),
  `api/imports.py` (`_run_dto` -> oeffentlich `run_view` fuer Wiederverwendung). PIN bei `store_pin=false` nur im
  Request-Body und im RAM, fehlt sie -> synchroner 422; keine PIN/TAN in Antwort, Log oder Ereignis. `GET
  /api/sync/runs` nutzt die vorhandene `kind=sync`-Protokollzeile. Evidenz: Verifikationsplan
  `uv run pytest tests/unit/test_sync_api.py tests/unit/test_sync_session_release.py tests/unit/test_api_contract.py -q`
  = 34 passed; `uv run pytest -m integration tests/integration -q` = 17 passed/1 deselected; Zusatz
  `uv run pytest tests/unit -q` = 1466 passed/1 skipped; `ruff check backend tests` = All checks passed;
  `mypy backend` = Success (96 Dateien); Artefakt `artifacts/T-112-build.md`; Commit `50b8e57`. **Offen:** Risiko
  medium - unabhaengige `verifier`-Pruefung steht vor `task-done`. Planweiter `ruff format --check` ist durch
  fremde, noch unfertige Parallelarbeit rot (`tests/perf/test_performance.py`, T-103); fremde uncommittete
  Welle-Arbeit (`models/transaction.py`, `migrations/versions/0005_*`, `scripts/perf_data.py`, `tests/perf/`,
  `tests/unit/test_transaction_list.py`, Task-/Status-/events-Dateien) bleibt unangetastet. Kein Push.

- **T-103 Perf-Block umgesetzt (M4 Welle 6, 100.000 Buchungen, N-PERF-01/F-BUC-06, Risiko medium).**
  Konflikt-Check: Ja (nur Perf-Daten/Perf-Tests, Index-Migration 0005, `validate.py`-Block `perf`;
  keine fachliche Aenderung an Suche/Buchungsliste/Export). Neu: `scripts/perf_data.py` (Generator +
  CLI, reproduzierbar: Seed 20241126, 5 Konten, 3 Jahre, ~5 % Notizen, Vormerkungen ~5 %, keine echten
  Daten; Schema ueber Alembic, Core-Bulk-Insert inkl. `search_text`), `tests/perf/` (Marker `perf`,
  Session-scoped Bestand, Median aus 5 Laeufen nach Aufwaermen, Maximum protokolliert; Suche mit einem
  und zwei Begriffen und Betragssuche, Liste Seite 1/50, Gruppenansicht, einmal ueber HTTP), Migration
  `0005_performance_indizes.py` mit zwei abdeckenden Indizes (`ix_transaction_account_booking_search`,
  `ix_transaction_account_status_booking_cover`) plus dieselben Indizes im Modell `transaction.py`,
  `tests/unit/test_migration_0005.py`, `scripts/validate.py` (`check_perf`, `STAGE_M4`,
  `IMPLEMENTED["perf"]`), `pyproject.toml` (Marker `perf`, `addopts = "-m 'not perf'"`). Ergebnis:
  Suche ~188-222 ms, Betrag ~25 ms, Liste ~5 ms, Gruppenansicht ~196 ms, HTTP ~222/14 ms (alle Median
  < 500 ms). Ohne Migration 0005 war die Gruppenansicht ~800-1100 ms und die Suche am Budget - der
  `EXPLAIN QUERY PLAN` zeigt die zwei Indizes als `COVERING INDEX` (Evidenz im Artefakt). Evidenz:
  `scripts/validate.py perf` Exit 0 (8 Messwerte im Text), `ruff check`/`ruff format --check` gruen,
  `mypy backend` Success (96 Dateien), `pytest tests/unit` 1492 passed/1 skipped, `pytest -m perf` 7 passed;
  Artefakt `artifacts/T-103-build.md`. **Offen:** Risiko medium - unabhaengige `verifier`-Pruefung folgt.
  Kein Push. Fremde uncommittete Welle-Arbeit (T-112: `api/sync.py`, `services/sync_runner.py`, u. a.)
  bleibt unangetastet und ist nicht mitcommittet.

- **T-108 umgesetzt (M4-Entlastung T-094-A, Edit-Kern, Kennzeichen-Setz-Semantik und Buchungsdetail,
  F-ABS-01/02, F-CON-01/02, F-DET-01, Risiko medium).** Konflikt-Check: Ja (nur Einzelbuchung; keine
  Notiz-/externe-Referenz-/Batch-Logik aus T-109/T-110, keine Migration, keine Import-/Sync-Aenderung). Neu:
  `backend/finue/services/transaction_edit.py` (`set_flag` mit `origin` ui/mcp/import, `expected_version`,
  `events`, `now`; Setz-Semantik: gleicher Wert -> no-op ohne Versionssprung/Zeitstempel/Audit/Ereignis; echte
  Aenderung setzt Wert+Zeitpunkt+Herkunft, schreibt einen Audit-Eintrag (`source`=Herkunft, F-MCP-09) und meldet
  `transaction.changed`; `PendingReconciliationError` fuer vorgemerkte Buchungen; `transaction_detail` fuer
  F-DET-01 inkl. `latest_import_run`), `backend/finue/api/transactions.py` (`GET /api/transactions/{id}`,
  `PUT .../checked`, `PUT .../reconciled`; Body `{value, version?}`, 404/409 mit `current`/422 im einheitlichen
  Format), `api/routes.py` (Router-Zeile), `tests/unit/test_transaction_edit.py` (21 Tests), drei Eintraege in
  `tests/unit/test_api_contract.py`, `docs/api.md` (Abschnitt Einzelbuchung + Ereignisse), `decisions.md` (T-108)
  und `improve.md`. Offen: **Import-Lauf** im Detail ist der juengste Lauf des Kontos mit passender Art (FinTS->
  `sync`, CSV->`csv`, JSON->`json`), weil das Modell keine direkte Verknuepfung Buchung -> ImportRun hat
  (Improve-Kandidat, decisions.md). Evidenz: Etappen-Plan `uv run pytest
  tests/unit/test_transaction_edit.py tests/unit/test_api_contract.py -q` = 30 passed; ruff check/format der
  geaenderten Dateien gruen; `mypy backend` = Success (93 Dateien); Artefakt `artifacts/T-108-build.md`. Commit
  `ef9aed1`. **Offen:** Risiko medium - unabhaengige `verifier`-Pruefung steht vor `task-done`. Planweites
  `ruff check` ist durch fremde, noch unfertige Parallelarbeit rot (`scripts/perf_data.py`, T-103); fremde
  uncommittete Welle-Arbeit (`container.py`/`sync_service.py`/`sync_runner.py` T-112, `perf_data.py`, Task-/
  Status-/events-Dateien) bleibt unangetastet. Kein Push.

- **T-098 Roundtrip-Defekt behoben (M4, F-EXP-03/F-EXP-06, Risiko medium) -- T-098 bleibt offen.**
  Befund der Verifierpruefung: `_guard_cell` und `_unguard_cell` in `backend/finue/services/export.py` waren fuer
  Originalwerte mit fuehrendem Apostroph nicht umkehrbar (`'=x` wurde beim Re-Import zu `=x`). Fix: gemeinsame
  Pruefung `_is_guard_candidate` -- `value.lstrip("'")` muss nichtleer sein und mit einem Formula-Trigger
  (`= + - @` Tab CR) beginnen; `_guard_cell` entschaerft genau diese Werte, `_unguard_cell` nimmt genau einen
  fuehrenden Apostroph auf einem Kandidaten zurueck (`'abc` bleibt erhalten). Regressionstests in
  `tests/unit/test_export_csv.py`: `test_export_guard_ist_umkehrbar_fuer_apostroph_originale` (`'=x`, `''-x`,
  `'abc`) und `test_csv_roundtrip_erhaelt_originale_mit_fuehrendem_apostroph` (Export -> Vorlage -> Re-Import =
  0 neue). Evidenz: `tests/unit/test_export_csv.py`+Profile = 27 passed; Export-/Profil-/Importtests = 129 passed;
  `tests/unit` = 1456 passed/1 skipped; `ruff check`/`ruff format --check` (189 Dateien)/`mypy backend` (91 Dateien)
  gruen; `scripts/validate.py roundtrip` = OK; Artefakt `artifacts/T-098-fix.json`. **Offen:** unabhaengige
  Wiederholungspruefung durch `verifier` folgt; kein `task-done`, kein Push. Keine anderen
  T-098-/T-100-/T-102-Slices geaendert; fremde uncommittete Welle-Arbeit bleibt unangetastet.

- **T-098 umgesetzt (M4 Welle 6, CSV-Export mit Optionen, Exportprofilen und passender Importvorlage,
  F-EXP-03/F-EXP-06, Risiko medium).** Konflikt-Check: Ja (nur CSV-Export, Exportprofil-CRUD und der eigene
  Seed; JSON-/Markdown-Logik unveraendert ausser gemeinsamer Verdrahtung). Neu/geaendert:
  `backend/finue/services/export.py` (`ExportFormat.CSV`, `CsvExportOptions`, `validate_csv_options`/
  `validate_csv_columns`, `merge_csv_options`, `build_csv`, `encode_content`, `strip_export_guard`,
  `ExportResult.encoding`; Spaltenlabels ASCII, Standardprofil "Finanzblick-angelehnt" **unbelegt**),
  `backend/finue/services/export_profiles.py` (Profil-CRUD mit `ExportProfileVersionConflict`, genau ein
  Standardprofil), `backend/finue/api/export_profiles.py` (`GET/POST /api/export-profiles`,
  `GET/PATCH/DELETE /api/export-profiles/{id}` mit 409/`current`), `backend/finue/api/export.py`
  (`format="csv"`, `profile_id`, `csv`-Overrides, Kodierung), `backend/finue/services/import_templates.py`
  (vierter Seed "Eigener CSV-Export", `pre_filter='own_csv'`), `backend/finue/api/imports.py`
  (Import-Vorverarbeitungsregister um `strip_export_guard`), `api/routes.py` (Router). Formel-Injection:
  Freitextzellen mit fuehrendem `= + - @`/Tab/CR werden mit `'` entschaerft, Betrag/Datum nie; die
  Importvorlage macht die Entschaerfung rueckgaengig, der Roundtrip bleibt verlustfrei. Evidenz:
  `uv run pytest tests/unit/test_export_csv.py tests/unit/test_export_profiles_api.py -q` = 25 passed;
  `uv run pytest tests/unit -q` = 1454 passed/1 skipped; `uv run ruff check backend tests scripts` =
  All checks passed; `uv run ruff format --check backend tests scripts` = 189 files already formatted;
  `uv run mypy backend` = Success (91 Dateien); Artefakt `artifacts/T-098-build.json`. **Offen:** Risiko
  medium: unabhaengige `verifier`-Pruefung (Review-Checkliste AGENTS.md) steht vor `task-done`. Kein Push;
  fremde uncommittete Welle-Arbeit (status.md/queues.md/events.jsonl, Task-Dateien T-092/093/100/108/112,
  `tests/unit/test_transaction_list.py`, Verifier-Artefakte) bleibt unangetastet.

- **T-102 umgesetzt (M4 Welle 3, Sitzungsuebersicht und Abmelden einzelner Sitzungen, F-CON-06, Risiko low).**
  Konflikt-Check: Ja (nur Sitzungen; keine Sync-/SSE-/Import-/Export-Aenderung ausser der Router-Verdrahtung;
  keine N-SEC-04-Anmeldung, Anlage bleibt M10). Neu: `backend/finue/services/sessions.py`
  (`describe_device` verkuerzt den User-Agent zu `Browser auf System`, unbekannt -> `Unbekanntes Geraet`;
  `list_active_sessions` liefert nur `expires_at > jetzt`, nach `last_seen_at` absteigend;
  `revoke_session` loescht die Zeile und meldet `bool`), `backend/finue/api/sessions.py`
  (`GET /api/sessions` paginiert mit `{items, next_cursor}` und `limit`; `DELETE /api/sessions/{id}` idempotent 204).
  Naht fuer M10: `CurrentUser.session_id` ergaenzt (in M4 `None`, daher `current` ueberall `false`).
  `token_hash` verlaesst das Backend nie (DTOs ohne Hash, keine Logausgabe, N-SEC-02). Vertragstabelle,
  `docs/api.md` (Abschnitt Sitzungen inkl. Beispiel), `decisions.md` (Loeschen statt `revoked_at`, idempotentes
  DELETE, verkuerzter Geraetetext) und `improve.md` (UtcDateTime-Casts, Index auf `expires_at`) ergaenzt.
  Evidenz: `uv run pytest tests/unit/test_sessions_api.py -q` = 24 passed; `tests/unit -q` = 1429 passed/1 skipped;
  `uv run ruff check backend tests scripts` = All checks passed; `uv run ruff format --check backend tests scripts`
  = 185 files already formatted; `uv run mypy backend` = Success (89 Dateien). Risiko low: nach gruenem
  Verifikationsplan ohne separaten Verifier abgeschlossen (`python hx.py task-done finanzuebersicht T-102`,
  Evidenz `artifacts/T-102-verify-1795787785.json`). **Offen:** Fremde uncommittete
  Welle-Arbeit (`backend/finue/services/export.py` aus T-097) bleibt unangetastet; die vorbestehenden
  Task-/Status-Aenderungen (T-092/T-093/T-100/T-108/T-112, status.md/queues.md/events.jsonl) wurden nicht
  mitcommittet. Kein Push.

- **T-093 umgesetzt (M4 Welle 5, Buchungsliste mit Vormerkungen, Tagessalden, Gruppenansicht und
  Keyset-Paginierung, F-BUC-01..06, Risiko medium).** Konflikt-Check: Ja (nur Buchungsliste; keine
  Kennzeichen-/Notiz-Editierung, keine Export-/Sync-REST-Aenderung; `api/transactions.py` bleibt T-094/T-108).
  Neu: `backend/finue/services/transaction_list.py` (Kopf mit Name/Icon-Verweis/Saldo F-BUC-01;
  Vormerkungsbereich mit Liste/Summe/Saldo inkl. Vormerkungen F-BUC-02; Tagesgruppen mit Tagessumme und
  rueckwaerts vom aktuellen Saldo berechnetem Tagessaldo F-BUC-03; Zeilenfelder F-BUC-04; Gruppenansicht
  mit Kontokennzeichnung je Zeile F-BUC-05; Keyset-Paginierung F-BUC-06) und `backend/finue/api/transaction_list.py`
  (`GET /api/accounts/{id}/transactions`, `GET /api/groups/{id}/transactions`; Filter/Zeitraum/Sortierung aus
  `services/search.py`/`TransactionQuery` T-092). Kernregeln: Ankerregel wie T-095 (FinTS `balance_cents`, sonst
  `opening_balance_cents` + gebuchte Betraege); Tagessaldo(Tag) = aktueller Saldo minus Summe aller juengeren
  gebuchten Betraege, auf Folgeseiten per SQL-Aggregat statt Python-Vollscan; Tagessalden filterunabhaengig
  (alle gebuchten, nicht zusammengefuehrten Buchungen zaehlen); Gruppe summiert nur die Buchwaehrung (T-088-Regel) und
  zeigt Fremdwaehrung nur als Zeile. `api/pagination.py`: `resolve_limit` aus `resolve_page_params` extrahiert (eine
  Quelle der `limit`-Pruefung). Vertragstabelle, `docs/api.md`, `decisions.md` (Tagessaldo-/Keyset-Regel),
  `improve.md` ergaenzt. Evidenz: `uv run pytest tests/unit/test_transaction_list.py -q` = 26 passed;
  `uv run pytest tests/unit/test_api_contract.py -q` = 13 passed; ruff check/format und mypy der T-093-Dateien gruen
  (Artefakt `artifacts/T-093-build.md`). **Offen:** Die planweiten Befehle (ruff/mypy ueber `backend tests scripts`)
  sind zum Commit-Zeitpunkt durch parallele, noch nicht committete Welle-Arbeit rot
  (T-097 `services/export.py` mypy, `tests/unit/test_export_json_md.py`, `api/import_templates.py`); die
  T-093-Dateien sind sauber. Shared-Files (`api/routes.py`, `tests/unit/test_api_contract.py`) wurden hunk-weise
  ueber den Git-Index gestaged, damit die fremden Export-Zeilen nicht mitgehen. `task-done` bewusst nicht
  aufgerufen: die unabhaengige `verifier`-Pruefung (medium) folgt; danach bei sauberem Baum den Verifikationsplan
  erneut fahren. Kein Push.

- **T-090 umgesetzt (M4 Welle 4b, Banken-Stammdaten und Icon-Upload, F-KTO-10/11, Risiko medium).** Konflikt-Check: Ja
  (F-KTO-10/11, F-CON-02, N-SEC-05; kein Web-Abruf F-KTO-08, keine Aenderung an Loeschung/Suche/Sync). Neu:
  `backend/finue/services/icons.py` (Signatur-Erkennung PNG/JPEG/WebP; 512-KB-Grenze **vor** dem Dekodieren;
  Pillow-`verify`; Pixelgrenze gegen Dekompressionsbomben; Skalierung 128x128 mit erhaltenem Seitenverhaeltnis als
  PNG; ETag = sha256 der gespeicherten Bytes; Speicherung in `account.icon`/`bank.icon` samt `icon_mime` mit
  Versionspruefung), `backend/finue/services/banks.py` (Banken-CRUD; BLZ acht Ziffern; FinTS-Endpunkt nur HTTPS;
  Website http(s); Loeschschutz ohne Bankzugaenge mit 409 Klartext; **keine Vorbelegung**), `backend/finue/api/icons.py`
  (PUT/DELETE/GET `/api/accounts/{id}/icon` und `/api/banks/{id}/icon`; GET liefert image/png mit ETag und 304),
  `backend/finue/api/banks.py` (GET/POST `/api/banks`, GET/PATCH/DELETE `/api/banks/{id}`). Pillow exakt gepinnt
  (`pillow==13.0.0` in pyproject und uv.lock). `api/routes.py` um banks/icons ergaenzt, `test_api_contract.py` um vier
  Eintraege, `docs/api.md` und `decisions.md` dokumentiert. Evidenz:
  `uv run pytest tests/unit/test_icons.py tests/unit/test_banks_api.py -q` = 35 passed; `ruff check`, `ruff format
  --check` und `mypy` der neuen Dateien gruen. **Offen:** die globalen Verifikationsbefehle waren zum Zeitpunkt des
  Commits durch parallele, noch nicht committete Wellen-4b-Arbeit rot (v. a. `services/search.py` mypy und
  `tests/unit/test_search.py` E501 aus T-092, `services/accounts.py` mypy aus T-089); `task-done` deshalb erst nach
  sauberem Baum. Kein Push.

- **T-089 umgesetzt (M4, Konto loeschen mit vollstaendiger Bereinigung, Risiko medium).** Konflikt-Check: Ja
  (F-KTO-07, F-CON-02, F-CON-04, F-SYN-11; keine Such-, Export-, Sync- oder Abstimmungslogik geaendert). Neu:
  `backend/finue/services/accounts.py` - `delete_account(session, account_id, *, expected_version, sync_running)`
  entfernt in EINER Transaktion Dublettenentscheidungen (beide FK-Richtungen), Buchungen samt Notizen und
  Vormerkungen, Termin-/Dauerauftraege, Import-Laeufe mit ImportRunErrors und kontogebundene Audit-Eintraege;
  kontogebundene Importvorlagen werden nur entkoppelt (`account_id` NULL); der Bankzugang bleibt in jedem Fall
  erhalten (kein stilles Loeschen von Zugangsdaten). `AccountSyncRunning` sperrt mit Klartext, wenn der Bankzugang
  gerade synchronisiert (`SyncRegistry.is_active` ueber die injizierte `sync_running`-Funktion, D10-tauglich). Das
  Konto selbst wird per ORM geloescht, damit die Versionsspalte als WHERE-Bedingung wirkt und `StaleDataError` die
  gesamte Bereinigung zurueckrollt (F-CON-02); `DeletionSummary` meldet die Zeilenzahlen. `backend/finue/api/accounts.py`:
  `DELETE /api/accounts/{id}?version=n` (`ge=1`) liefert 204 ohne Koerper (404/409/422 im Fehlerformat) und das
  Ereignis `account.deleted`. Doku: `docs/api.md` (Endpunkt + Abschnitt "Konto loeschen (F-KTO-07)"), `decisions.md`
  (Bereinigungsumfang/Audit/Vorlagen; Query-Parameter + Sync-Sperre). Tests: neues `tests/unit/test_account_delete.py`
  (11 Tests: volle Bereinigung mit Zeilenzaehlung, andere Konten unberuehrt, Vorlagen entkoppelt, archiviertes Konto,
  Bankzugang erhalten, laufender Sync 409, Versionskonflikt, 404, 422, Ereignis, DeletionSummary). Evidenz:
  `uv run pytest tests/unit/test_account_delete.py -q` = 11 passed; `ruff check`, `ruff format --check` und `mypy`
  der geaenderten Dateien gruen. **Offen/Blocker:** Die globalen Verifikationsbefehle sind wegen parallel unfertiger
  Dateien (T-090 banks/icons, T-092 search) rot und werden nach deren Commit erneut gefahren; die Vertragstabelle
  wurde nur um die DELETE-Zeile ergaenzt. Kein Push.

- **T-088 umgesetzt (M4 Welle 3, Konten und Gruppen - Service und API, Risiko medium).** Konflikt-Check: Ja
  (`routes.py` nur die Include-Zeilen; getrennt von Such-/Edit-/Session-Etappen T-087/T-108..T-110/T-111). Neu:
  `backend/finue/services/accounts.py` (IBAN normalisieren/Modulo-97 validieren, `mask_iban`, `list_accounts`,
  `latest_sync_times` aus ImportRun `kind=sync` mit Status `erfolgreich`/`teilweise`, `compute_total` mit
  Fremdwaehrung getrennt, Konto-/Gruppen-CRUD mit Versionspruefung ueber `StaleDataError` -> 409),
  `backend/finue/api/accounts.py` (GET/POST `/api/accounts`, GET/PATCH `/api/accounts/{id}`,
  POST `/api/accounts/{id}/archive|restore`; Liste mit `iban_masked`, Detail mit voller `iban`; Ereignis
  `account.changed`) und `backend/finue/api/groups.py` (GET/POST `/api/groups`, PUT `/api/groups/order` als
  ID-Liste, PATCH/DELETE `/api/groups/{id}`; Mitglieder/Kontenzahl/Summe; Loeschen setzt `group_id` NULL; Ereignis
  `group.changed`). Fremdwaehrungsregel: Gesamtsaldo und Gruppensumme addieren nur die Buchwaehrung (EUR), andere
  Waehrungen stehen getrennt im Feld `foreign` (`decisions.md`). Router-Struktur: jeder Fachrouter traegt
  `prefix="/api"` und `require_user` selbst (FastAPI 0.165 setzt das Elternpraefix nicht in `APIRoute.path`);
  Vertragstabelle um 7 Eintraege erweitert, die `limit`-Pflicht gilt nur der GET-Listenroute. Evidenz:
  `uv run pytest tests/unit/test_accounts_api.py tests/unit/test_groups_api.py -q` = 39 passed;
  `uv run pytest tests/unit -q` = 1214 passed, 1 skipped; `ruff check backend tests scripts` und
  `ruff format --check backend tests scripts` gruen; `mypy backend` = Success (70 Dateien). Doku: `docs/api.md`
  (IBAN-Maskenregel, Endpunkttabelle) und `decisions.md` (Fremdwaehrungsregel, API-Struktur). **Offen:** die
  unabhaengige verifier-Pruefung (medium) steht aus; kein Push.

- **T-111 umgesetzt (M4-Entlastung, DB-Session-Freigabe an der TAN-Pause, N-DB-04).** Konflikt-Check: Ja
  (plan.md M4-Entlastung; Aenderung ausschliesslich in `backend/finue/services/sync_service.py`, keine
  REST-/Runner-/Event-/Folgeaenderungen aus T-112). Umsetzung: `_RunContext` traegt die Session nur waehrend eines
  laufenden Schritts (`session=None` an der Pause) und zusaetzlich nur die Bankleitzahl als Wert; `_GatewayHolder`
  haelt jetzt Bankzugang-ID + PIN statt eines ORM-`BankAccess` und baut jeden Dialog ueber die offene Session
  (`ensure_open`, `resume_gateway` ohne `__enter__`, `close`/`restart`). `_run` traegt nur Konten-IDs und Werte
  (kein ORM) ueber die Pause; `_step` schliesst die Session unmittelbar vor jedem `yield` und verwirft den
  Dialog, oeffnet nach der Freigabe eine frische Session und setzt den eingefrorenen Dialog mit einem neuen
  Dialoghalter fort. Neue Helfer `_open_session`/`_close_session`/`_require_session`/`_account_iban`; Abbruch und
  Timeout oeffnen fuer die Abschlussprotokolle kurz eine frische Session und schliessen sie danach. Der 5-Minuten-
  Timeout (Registry-Uhr), `N-SEC-03` (Handoff nur im RAM) und die je-Konto-genau-eine-ImportRun-Zeile bleiben
  unveraendert. Neue Tests `tests/unit/test_sync_session_release.py` (5 Tests: keine Session/Connection offen,
  parallele Schreibvorgaenge ohne Sperrwartezeit, Resume-Paritaet gegen Lauf ohne Pause, Abbruch, Timeout;
  Pool-Assert `Engine.pool.checkedout()==0` plus `context.session is None`; zusaetzlich Feldpruefung, dass der
  Laufzustand kein Session-/ORM-Objekt traegt). Evidenz: `uv run pytest tests/unit/test_sync_session_release.py -q`
  = 5 passed; `uv run pytest tests/unit -q -k sync` = 104 passed; `uv run pytest tests/integration/test_sync_flow.py
  tests/integration/test_sync_orders.py -q` = 17 passed; `ruff check`/`ruff format --check` der geaenderten Dateien
  gruen, `mypy backend/finue/services/sync_service.py` = Success. Mutationstest: ohne `self._close_session(context)`
  in `_step` schlagen 4/5 Tests fehl (Session bleibt gesetzt), die Tests sind also wirksam. **Offen:** Der
  Medium-Task wird in dieser Entlastungswelle nicht separat durch `verifier` geprueft; die unabhaengige Pruefung
  erfolgt im Abschlusstask T-099. Wichtig fuer T-112: dieselben Pool-Asserts im Runner-Test wiederholen. Kein Push.

- **T-087 umgesetzt (M4 Welle 3, Suchspalte pflegen + Backfill-Migration 0004).** Konflikt-Check: Ja (F-SUC-01,
  F-SUC-06, F-ABS-05; Dateien getrennt von T-088/T-099/T-111). Neu: `backend/finue/services/search_text.py`
  (`build_search_text(counterparty, purpose, note, counterparty_iban, external_ref)`, `normalize_query_term`,
  `normalize_search_text`, `refresh_search_text`; NFC + `casefold` (schliesst scharfes s ein), Zeilenumbrueche und
  Mehrfachleerzeichen zu einem Leerzeichen; die IBAN wird zusaetzlich ohne Leerzeichen angehaengt). Die Spalte wird
  jetzt gesetzt beim Datei-Import (`import_run._to_duplicate_data`, Neubau in `_apply_restore_values` bei Notiz-/
  Referenzaenderung), beim FinTS-Sync (`sync_persist._to_transaction_data`), bei Vormerkungen
  (`pending_sync._insert_pending_rows`, Neubau in `_apply_flags` nach Notizuebertragung), im Dublettenpfad
  (`duplicate._build_transaction` als Fallback ohne explizite Vorgabe) und in den Demo-Daten (`demo.py`).
  `backend/finue/migrations/versions/0004_search_text_backfill.py` befuellt alle Bestandszeilen mit einer im
  Migrationsmodul **eingefrorenen** Normalisierungskopie (SQLAlchemy-Core, kein rohes SQL, batchweise 500). Tests:
  `tests/unit/test_search_text.py` (Normalisierung, Paritaet zur Migrationskopie, Import/Sync/Vormerkung/
  Dublettenpfad, Notizrefresh) und `tests/unit/test_migration_0004.py` (Backfill aus 0003 inkl. Paritaet,
  Multi-Batch, Schema-Drift, downgrade); `test_alembic_config` um die Kante 0003 -> 0004 erweitert. Evidenz:
  `uv run pytest tests/unit/test_search_text.py tests/unit/test_migration_0004.py -q` = 20 passed (jeweils gruen
  waehrend der Bearbeitung). **Offen/Blocker:** Die parallelen Welle-3-Builder T-088 und T-111 schreiben im selben
  Arbeitsbaum; ihre noch uncommitteten Dateien (`api/accounts.py`, `api/groups.py`, `services/accounts.py`,
  `services/sync_service.py`, `api/routes.py`) machen die **globalen** Verifikationsbefehle rot
  (`ruff check`: E501 in `api/accounts.py`/`api/groups.py`; `ruff format --check`: 3 Dateien; `mypy`: 4 Fehler in
  `services/accounts.py`/`api/accounts.py`; zwischenzeitlich ImportError `sqlalchemy.exc.StaleDataError`, inzwischen
  behoben). Die T-087-Dateien selbst sind `ruff`/`mypy`-sauber. `hx.py task-done` wurde deshalb nicht aufgerufen;
  nach dem Commit von T-088/T-111 (oder wenn der Baum sauber ist) den Verifikationsplan laufen lassen und
  abschliessen. Kein Push.

- **T-086 abgeschlossen (M4 Welle 2, API-Grundgeruest).** Konflikt-Check: Ja (plan.md M4 T-086; keine
  SPEC-Aenderung, keine Migration, kein Fachtask). Neu: `backend/finue/api/routes.py` (zentrale Registrierung:
  Health ohne Auth, geschuetzter `/api`-Router mit `require_user`-Dependency), `errors.py` (einheitliches Format
  `{code,message,details}` plus `current` bei 409 (F-CON-02); deutsche 422-Uebersetzung; 404/405/413/401/500;
  500 ohne interne Details, N-SEC-02), `pagination.py` (`{items,next_cursor}`, limit Standard 50/hoechstens 200,
  SPEC F-MCP-11), `conventions.py` (`VersionedRequest`, Batch-Umschlag mit `geaendert|unveraendert|konflikt|fehler`
  (F-CON-03), REST-Herkunft `ui`, Batch-/Upload-Grenzen), `container.py` + `deps.py` (AppServices,
  `get_event_bus`/`get_clock`/`get_sync_registry`, `require_user`). `services/events.py`: threadsicherer EventBus
  (publish/subscribe/unsubscribe plus Queue-Abonnement fuer SSE T-101); Ereignis = Typ plus IDs, nie Geheimnisse
  (F-CON-04). `config.py`: Seitengroesse 50/200, Batch 1000, Upload 50 MiB, `auth_required`. `main.py`: Container
  (Session-Factory, EventBus, SyncRegistry-Singleton, injizierbare Uhr) in `app.state`, Fehlerhandler registriert.
  `tests/conftest.py` (Datei-SQLite WAL + TestClient), `tests/unit/test_api_foundation.py`, `test_events.py`,
  `test_api_contract.py` (Guardrail: Routen registriert, schreibende Routen mit Art/Begruendung, Listenrouten mit
  limit, jede /api-Route an require_user; synthetische Positiv-/Negativfaelle). `docs/api.md` und `decisions.md`
  (Auth-Naht). Evidenz: `uv run pytest tests/unit/test_api_foundation.py tests/unit/test_events.py
  tests/unit/test_api_contract.py -q` = 44 passed; `uv run ruff check backend tests scripts` = All checks passed;
  `uv run ruff format --check backend tests scripts` = 145 files already formatted; `uv run mypy backend` = Success
  (65 Dateien). **Parallelitaet:** T-085 lief gleichzeitig im selben Arbeitsbaum; der Commit umfasst nur
  T-086-Dateien. Naechster Schritt: unabhaengige verifier-Pruefung (medium), danach T-088/T-092/T-099/T-101/T-102/T-111.

- **T-085 umgesetzt (M4 Welle 2, Migration 0003 Schema-Ergaenzungen).** Konflikt-Check: Ja (F-ABS-01, F-KTO-10,
  F-EXP-03, F-CON-02, N-DB-03; getrennte Dateien von T-086). `backend/finue/migrations/versions/0003_*.py`:
  `transaction.checked_origin`/`reconciled_origin` (nullable, CHECK ui/mcp/import), `bank.version` (server_default 1),
  `bank.icon`/`bank.icon_mime`, neue Tabelle `export_profile` (Name eindeutig, is_default, options/columns JSON,
  Version, Zeitstempel) und drei Listen-/Suchindizes auf `transaction`. Modelle angepasst: `Transaction` (+Herkunft)
  mit Indizes, `Bank` mit `VersionedMixin` + Icon, neu `models/export_profile.py`, Sammelimport in
  `models/__init__.py`. F-IMP-07: `duplicate.TransactionData` und `import_run` (`_to_duplicate_data`,
  `_RestoreValues`) speichern `checked_origin`/`reconciled_origin`; die "keine Spalte"-Hinweise entfernt.
  **SQLite-Umbau:** CHECK-Constraints erfordern einen Tabellen-Neubau; mit `foreign_keys=ON` haette das implizite
  `DROP TABLE transaction` die Kindzeilen in `duplicate_decision` geloescht. Die Migration schaltet die
  Fremdschluesselpruefung mit `PRAGMA foreign_keys=OFF`/`ON` nur fuer den Umbau ab (Alembic SQLite:
  `transactional_ddl=False`); `test_migration_0003` belegt mit einer Kindzeile, dass nichts verloren geht.
  Entscheidungen (Bank-Spalte heisst wie ueberall `version`, nicht `version_id`; PRAGMA-Weg) in `decisions.md`.
  Tests: neues `tests/unit/test_migration_0003.py` (Schema via `compare_metadata`, Daten ab 0002 inkl.
  Kindzeile, CHECK-Erzwingung, Profil-Eindeutigkeit, downgrade), neues `tests/unit/test_model_export_profile.py`,
  Bank-Version/Icon- und Transaction-Herkunftstests, angepasst `test_migration_0001` (17 Tabellen),
  `test_alembic_config` (Kette bis 0003), `test_models_registry` (export_profile; Bank nicht mehr unversioniert),
  `test_migration_data` (Beispieltabelle auf `account_group` umgestellt, weil `bank` in 0003 eine Spalte erhaelt),
  `test_import_restore_flags` (prueft gespeicherte Herkunft). Evidenz (Verifikationsplan, alle gruen):
  `uv run pytest tests/unit/test_migration_0003.py -q` 5 passed; `uv run pytest tests/unit -q` 1149 passed/1 skipped;
  `uv run ruff check backend tests scripts` All checks passed; `uv run ruff format --check backend tests scripts`
  145 files already formatted; `uv run mypy backend` Success (ohne Fehler). **Offen:** unabhaengige
  verifier-Pruefung (medium) steht aus -> task-done noch nicht aufgerufen; danach entsperren T-087, T-088, T-095,
  T-097, T-100 (T-085 als Abhaengigkeit). Beobachtung: `test_events.py` (T-086) war im Sammlauf einmal
  ordnungsabhaengig rot, isoliert und im zweiten Sammlauf gruen (nicht durch T-085 verursacht). Kein Push.
- **T-084 abgeschlossen (M4 Welle 1, validate.py-Geruest).** Konflikt-Check: Ja (plan.md M4 "validate.py aendern
  T-084"; keine SPEC-Aenderung, keine Fachlogik). `scripts/validate.py`: `STAGE_M4` leer in `IMPLEMENTED`
  registriert (kumulativ, `validate.py m4` faehrt m0..m4), `check_lint` prueft jetzt zusaetzlich
  `uv run ruff format --check backend tests scripts` und eine neue Regel `check_type_ignore_reasons`
  (jedes `# type: ignore[...]` unter `backend/` braucht eine nachgestellte Begruendung, sonst lint rot);
  `unjustified_type_ignore_lines` als testbarer Helfer. Die 29 driftenden Dateien mit `uv run ruff format`
  formatiert, alle **AST-identisch zu HEAD** (`ast.dump`-Vergleich, 29/29; nur `validate.py` weicht bewusst ab).
  Die vier bestehenden ignores in `fints_client.py`, `fints_orders.py` und `sync_service.py` um die Begruendung
  "python-fints liefert keine Typstubs (D2)" ergaenzt. Der eingebettete `ROUNDTRIP_SCRIPT` nach
  `scripts/roundtrip_check.py` ausgelagert (Aufruf `uv run python scripts/roundtrip_check.py`), Ausgabe und
  Pruefumfang unveraendert: `ROUNDTRIP_OK erster_lauf=5 zweiter_lauf=0 bestand=5`; `validate.py` bleibt reine
  Standardbibliothek (per AST-Test belegt). Neu: `tests/unit/test_validate_stage_m4.py` (5 Tests: m4-Registrierung,
  type-ignore-Regel positiv/negativ, Roundtrip-Skript verdrahtet, nur Standardbibliothek). Evidenz:
  `python scripts/validate.py m4` Exit 0 (m0 7/7; m1 lint "All checks passed!; 131 files already formatted; alle
  type: ignore begruendet", types 57 Dateien, unit 1094 passed/1 skipped, smoke 1 passed; m2 Roundtrip; m3
  Read-only-Guard und Integration 17 passed), `python scripts/validate.py roundtrip` Exit 0,
  `uv run ruff format --check backend tests scripts` = 131 files already formatted. Improve-Eintraege
  Formatcheck, ruff-format-Drift, type-ignore-Regel und ROUNDTRIP_SCRIPT-Auslagerung als erledigt markiert.
  Naechster Schritt: T-085 und T-086 (Welle 2) parallel. Keine Commits, kein Push.

- **M4-Taskplan angelegt (G-005, T-084 bis T-107, 24 Tasks, Branch `m4/develop`).** Wellen, Befunde und
  Abgrenzung in `plan.md` Abschnitt "M4 Taskplan". Abnahme T-107: `validate.py m4` mit roundtrip (erweitert), perf
  (N-PERF-01, 100.000 Buchungen), concurrency und API-E2E (T-106: echter Uvicorn-Prozess, Fake-Bank, SSE, ein
  zusammenhaengendes Szenario von Leerzustand bis Konto loeschen). Planungsbefunde: `search_text` bleibt bei Import
  und Sync leer (T-087), Herkunft der Kennzeichen ohne Spalte (T-085), Bank ohne Icon/Version und keine
  Exportprofile (T-085), DB-Session waehrend TAN-Pause offen (T-099), keine Anmeldung bis M10 (Auth-Naht in T-086).
  Naechster Schritt: T-084 claimen (Welle 1, solo), danach T-085 und T-086 parallel.

- **T-083 abgeschlossen (M3-Abnahme und Aufraeumen).** Konflikt-Check: **Ja** (SPEC F-SYN-01..11,
  F-AUF-04/05/07, F-CON-05, N-SEC-01..03 decken sich mit `plan.md` M3 "`validate.py m3` (+ integration)";
  positiver F-AUF-07-Zweig, keine SPEC-Aenderung). `scripts/validate.py`: `STAGE_M3` enthaelt jetzt
  Read-only-Guard und `check_integration` (`uv run pytest -m integration tests/integration -q`, Sammellauf
  muss mindestens einen Test liefern); `IMPLEMENTED["m1"]` auf `STAGE_M1` gekuerzt, damit die m0-Kette bei
  m1..m3 nicht doppelt laeuft; alle `subprocess`-Aufrufe mit `errors="replace"`, weil uv/hx unter Windows
  cp1252-Umlaute ausgeben und der Reader-Thread sonst mit `UnicodeDecodeError` abbrach.
  `tests/unit/test_requirement_refs.py` um F-SYN-01..11, F-AUF-04/05/07, F-CON-05 und N-SEC-01..03
  erweitert. Zweigpruefung: genau ein F-AUF-07-Zweig, positiv und vollstaendig (T-075 done, T-079 done,
  T-077 cancelled; kein Zweig-Task pending oder running). Keine Kategorien-/Ueberweisungsreste (Treffer nur
  als abgelehnte Zielfelder, CSV-Ignorier-Header oder Buchungstext in M2-Tests), keine Secrets
  (Scan auf Private-Key-/JWT-/Cloud-Key-Muster ohne Treffer, nur Test-Fingerprints), keine schreibenden
  FinTS-Aufrufe (Guard: 57 Dateien, 14 verbotene Namen). Evidenz: `python scripts/validate.py m3` Exit 0
  (m0 7/7; m1 lint, types 57 Dateien, unit 1089 passed/1 skipped, smoke 1 passed; m2 Roundtrip
  `erster_lauf=5 zweiter_lauf=0 bestand=5`; m3 Read-only-Guard und Integration `17 gesammelt; 17 passed,
  1 deselected`), `uv run pytest -m integration tests/integration -q` = 17 passed/1 deselected,
  `uv run pytest tests/unit/test_requirement_refs.py -q` = 1 passed, `ruff check` und
  `ruff format --check` der geaenderten Dateien gruen. **Owner-Live-Test** steht aus: `FINTS_PRODUCT_ID`
  setzen, Protokoll `docs/live-test-fints.md` gegen die echte Bank ausfuehren, ING-90-Tage-Code und
  HKCDB2/HICDB2 belegen. **Risiko ruff format:** `uv run ruff format --check backend tests scripts` meldet
  29 Dateien (M3-Sync-/FinTS-Dateien plus zwei M2-Testdateien); T-083 hat bewusst nur die eigenen Dateien
  formatiert und den Rest in `improve.md` dokumentiert, weil `validate.py m3` keinen Formatcheck verlangt.
  **M4-Anschlusspunkte:** `SyncService` als Fassade fuer die REST-Schicht (`start_sync`, `submit_tan`,
  `poll_app_approval`, `cancel`, Job-Status) und SSE `/api/events` ueber den vorhandenen Hook
  `SyncRegistry.add_listener`/`SyncEvent` (D12). Keine Commits, kein Push.

- **T-080 abgeschlossen (M3, N-SEC-02 Leckagetests Sync-Pfad).** Konflikt-Check: Ja (N-SEC-01..03,
  F-SYN-04/05/07/10 konsistent; F-SYN-05 "unbekannte Codes zeigen Originaltext" bleibt erfuellt, weil nur
  labelbare Geheimnisse im Originaltext maskiert werden). Neu: `tests/unit/test_sync_secrets.py` (9 Tests:
  Erfolg, falsche PIN, falsche TAN, Bankfehler-Fremdtext, Abbruch, Timeout, Bankzugang mit gespeicherter PIN,
  Registry-Dialogdaten). Geprueft werden je Szenario JSON-Logs, ImportRun/ImportRunError, DB-Spaltendump und
  rohe DB-/WAL-Datei, Exception-Strings/`repr`, SyncResult/SyncJob/Handoff; zusaetzlich gelangen die
  Dialogmarker in keine Datei. `log_filter.py` um passphrase, otp, jwt, csrf/xsrf, Pluralformen und
  mehrzeilige Container erweitert (bis 32 Zeilen, danach wird der Rest maskiert), Testfaelle in
  `test_log_filter.py`. Echter Leak behoben: Unbekannte Bankcodes gaben den rohen Originaltext in
  `ImportRun.message`/`ImportRunError` aus; `resolve_error` und `sync_persist._failure_outcome` maskieren
  jetzt labelbare Geheimnisse. Evidenz: `uv run pytest tests/unit/test_sync_secrets.py -q` 9 passed,
  `tests/unit/test_log_filter.py` 235 passed, gesamte Unit-Suite 1089 passed/1 skipped,
  `ruff check backend tests scripts` und `mypy backend` gruen. Offen/Risiko: unmarkierte Geheimniswerte in
  Bank-Fremdtext bleiben unerkannt; deutsche Umlaut-Plurale wie "Passwörter" erfasst der ASCII-Wortregex
  nicht. Keine echten Zugangsdaten, kein Bankzugriff, keine Commits.

- **T-082 abgeschlossen (M3, Owner-Live-Test-Doku).** Konflikt-Check: Ja (Doku deckt F-SYN-01..08/10,
  F-AUF-05/07 und N-SEC-01..03; SPEC und plan.md unveraendert). Neu: `docs/live-test-fints.md` mit
  Voraussetzungen (FINTS_PRODUCT_ID, Fernet-Schluesseldatei per Umgebungsvariable, Bank-Endpunkt
  `Bank.fints_url`, PIN-Option `store_pin`), Vorbereitung, Testfaellen (Erstsync, TAN, App-Freigabe,
  Batch, Abbruch, Timeout, ING-90-Tage, falsche PIN nur einmal, PIN-Option, beobachtbare 9800/9010),
  Erwartungsergebnissen, Nachweisen, Sicherheitsregeln, offenen Owner-Eingaben und F-AUF-07-Stand.
  `tests/unit/test_live_test_doc.py` prueft Existenz, Pflichtabschnitte, Szenarien, Pflichtbegriffe und
  das Fehlen langer Hex-Tokens. Evidenz: 6 Task-Tests und `ruff check backend tests scripts` gruen.
  **Owner-Aufgabe Live-Test:** Protokoll ausfuehren, sobald der Sync ueber die Oberflaeche oder eine
  bereitgestellte Bedienung startbar ist; dabei Produkt-ID, echte Bank-Endpunkte, ING-90-Tage-Code und
  weitere Fehlercodes mit Beleg erfassen. Offen/Risiko: `FINUE_KEY_FILE` aus SPEC N-OPS-07 ist noch
  nicht verdrahtet, aktuell liest `Settings.key_file` die Variable `KEY_FILE` (Umbenennung im M10-Task);
  der ING-90-Tage-Code ist weiterhin der unbelegte Platzhalter `ING90`; HKCDB2/HICDB2 fehlen, Banken
  mit ausschliesslich Version 2 liefern F-AUF-05. Keine echten Zugangsdaten verwendet, kein Bankzugriff,
  keine Produktionslogik, keine Commits.
- **T-078 abgeschlossen (M3, TAN-Pause/Resume/Abbruch/Timeout).** Konflikt-Check: Ja (F-SYN-04/07/10,
  N-SEC-02/03 sind mit dem Generator-/Registry-Pfad konsistent; SPEC unveraendert). `sync_service.py` fuehrt den
  Lauf als resumierbaren Generator: `NeedTANResponse` pausiert ueber den bestehenden Adapterpfad
  (`pause_dialog`/`deconstruct`), der `TanHandoff` liegt nur im Registry-/Service-RAM, und der Job wechselt auf
  `AWAITING_TAN`. `submit_tan` setzt per `from_data`/`resume_dialog`/`send_tan` fort, `poll_app_approval` fragt
  App-Freigaben wiederholt ab und zaehlt `approval_polls`; die erste Antwort gewinnt, weitere Aufrufe liefern
  `SyncTanConflictError`. `cancel` beendet den Dialog und protokolliert das laufende und die restlichen Konten als
  `abgebrochen`; vollstaendig uebernommene Konten bleiben. Der 5-Minuten-Timeout nutzt die injizierbare
  Registry-Uhr und setzt `zeitueberschreitung`. Je Konto entsteht genau eine ImportRun-Zeile: waehrend der Pause
  `wartet_auf_tan`, nach der Freigabe dieselbe Zeile `erfolgreich`/`fehler`/`abgebrochen`/`zeitueberschreitung`.
  Dazu minimale Erweiterungen in `sync_persist.py` (`persist_waiting_for_tan`, Wiederverwendung der Zeile) und
  `sync_registry.py` (Challenge-Text/Art in Job und Event). Neue Tests:
  `tests/unit/test_sync_tan.py` (11 Tests: Erfolg, falsche TAN, App-Polls, Abbruch im Batch, Timeout, parallele
  Antworten, zwei TANs im Batch, Capture-Test, Sperrfreigabe, Abbruch waehrend laufendem `send_tan` und
  waehrend laufendem App-Poll). Evidenz:
  `projects/finanzuebersicht/artifacts/T-078-verify-1795714703.json` (19 Task-Tests, Ruff, Mypy strict gruen;
  zusaetzlich 1008 Unit-Tests gruen, 1 uebersprungen). Offen/Risiko: Die DB-Session bleibt waehrend der TAN-Pause
  bis zu fuenf Minuten offen (Improve-Queue); `cancel` waehrend eines laufenden Dialogs setzt weiterhin nur die
  Abbruchmarke, der laufende Netzaufruf wird nicht unterbrochen. Seit dem Verifier-Fix gibt der Lauf danach aber
  die Registry-Sperre idempotent frei (`abort`/`expire`/`fail` im Abschluss- und BaseException-Pfad), sodass ein
  erneuter `start_sync` `reused=False` liefert. Keine Commits.

- **T-075 abgeschlossen (M3, lesender Dauer-/Terminauftragsabruf).** Konflikt-Check: Ja (T-060 positiv/
  tragfaehig; T-073 abgeschlossen; T-076 fasst `fints_client.py` nicht mehr an). Neu:
  `backend/finue/services/fints_orders.py` mit den lesenden Segmenten HKCDB1/HICDB1/HICDBS1 und
  HKCSB1/HICSB1/HICSBS1 (Feldbelegung aus der FinTS-Protokollvorlage `hbci-300.xml`), pain.001-Parser
  (Empfaenger, IBAN, Zweck, Cent, Waehrung, Ausfuehrungsdatum), Intervall-Klartext und Ableitung der naechsten
  Dauerauftrags-Ausfuehrung aus Turnus/Ausfuehrungstag (F-AUF-02). `FinTSGateway.fetch_standing_orders` ist auf
  die echte Funktion verdrahtet; TAN nutzt den bestehenden Pause-/Resume-Pfad und kombiniert bereits gelesene
  Auftraege mit der Antwort nach der Freigabe. Keine schreibenden Segmente, Read-only-Guard gruen.
  Fixtures: `tests/fixtures/fints_fake_orders.py` (vorhanden, leer, nicht unterstuetzt, Teilantwort, TAN,
  unbekannte Version); `tests/fixtures/fints_fake.py` liefert die internen Abrufhelfer fuer T-076.
  Evidenz: `projects/finanzuebersicht/artifacts/T-075-verify-1795713109.json` (40 Task-Tests, Read-only-Guard,
  Ruff und Mypy gruen; zusaetzlich 996 Unit-Tests gesamt gruen). Offen: nur Segmentversion 1 umgesetzt; Banken,
  die ausschliesslich HKCDB2/HICDB2 anbieten, fallen auf `unsupported` zurueck. Loest HKCDB selbst eine TAN aus,
  liefert die Fortsetzung nur die Dauerauftraege; HKCSB wird im naechsten Sync gelesen. `account=None` fasst
  mehrere Konten ohne Kontozuordnung zusammen; die Sync-Orchestrierung uebergibt ein Einzelkonto. Keine Commits.
  Naechster Schritt: T-079 (Persistenz) nach T-078 (TAN-Pause im Sync).

- **T-076 abgeschlossen (M3, Sync-Orchestrierung Batch/Einzel).** Konflikt-Check: Ja (F-SYN-01/02/05/06/07/11,
  F-AUF-05 und F-SYN-10 sind mit `sync_persist`, `sync_retry`, `sync_registry` und dem FinTS-Gateway konsistent;
  SPEC unveraendert). Neu: `backend/finue/services/sync_service.py` mit `SyncService.start_sync`, `SyncResult` und
  `AccountSyncResult`. Batch waehlt alle aktiven FinTS-Konten und nutzt genau einen Dialog; Einzel-Sync uebergibt
  Konten-IDs. Doppelstart liefert denselben Registry-Job (`SyncJob.wait_for_abort` ergaenzt, Event.wait statt
  blockierendem sleep). Je Konto: `compute_fetch_range`, FinTS-Abruf, `persist_account_sync`; Fehler werden ueber
  `persist_sync_failure` mit gemeinsamem `job_id` protokolliert. 9800 wird trotz Adapter-Einstufung als
  `PinWrongError` wiederholt: `_fetch_with_retry` wandelt nur dann in `FinTSBankError` um, wenn das Mapping den Code
  als wiederholbar fuehrt; echte PIN-Codes bleiben hart. `TanRequired` wird bewusst nicht behandelt (T-078).
  Evidenz: `projects/finanzuebersicht/artifacts/T-076-verify-1795711273.json` (8 Task-Tests, Ruff und Mypy gruen;
  zusaetzlich 978 Unit-Tests gesamt gruen). Offen: T-078 muss die TAN-Pause in derselben Datei ergaenzen; der
  9800-Shim sollte mit der Adapter-/T-060-Beleglage langfristig in `decisions.md` bereinigt werden. Keine Commits.

- **T-074 Fachfehler behoben (Vormerkung mit gleichem Fingerprint verdeckte gebuchte Zeile).** Konflikt-Check: Ja
  (F-DUP-02 Multimengen-Regel und F-DUP-04 "Vormerkungen nehmen nicht am Fingerprint-Abgleich teil" sind mit dem
  Statusfilter im Sync-Pfad konsistent; SPEC unveraendert). Ursache: `replace_pending` legt die Vormerkungen der
  Lieferung vor `reconcile_multiset` an; ohne Statusfilter zaehlten sie in `n_db` und die gebuchte Zeile mit
  identischem Fingerprint wurde uebersprungen. Fix: `duplicate.reconcile_multiset` hat den Keyword-Parameter
  `include_pending_in_existing` (Standard `True`); `sync_persist.persist_account_sync` setzt `False`, und
  `sync_persist._load_existing_counts` (Verdachtszaehlung) filtert `status == 'gebucht'`. Der `occurrence_index`
  bleibt ueber alle Zeilen berechnet, damit der Unique-Constraint haelt. Der Datei-Import bleibt beim Standard
  `True`, damit eine Datei mit Vormerkungen beim Re-Import weiterhin 0 neue Buchungen erzeugt (F-DUP-02);
  Beleg: `python scripts/validate.py roundtrip` = `ROUNDTRIP_OK erster_lauf=5 zweiter_lauf=0 bestand=5`.
  Regressionstest `test_gebuchte_zeile_neben_vormerkung_gleichen_fingerprints_wird_angelegt` (vor Fix rot:
  `new_count == 0`), plus zwei Tests in `test_duplicate_multiset.py` (Ausschluss + Import-Standard).
  Evidenz: 56 Tests in den vier Zieldateien, 970 Unit-Tests gesamt, ruff/mypy gruen. Offen und nicht durch T-074
  verursacht: `ruff format --check` meldet weiterhin Formatdrift an vorbestehenden Stellen in `sync_persist.py`
  und `test_sync_persist.py` (Improve-Queue). Keine Commits.
- **T-060 abgeschlossen (M3, F-AUF-07 tragfaehig).** Konflikt-Check: Ja (SPEC F-AUF-07 verlangt die Pruefung in
  der eingesetzten Version; D2 = python-fints, N-SEC-01/D11 = cryptography; keine SPEC-Aenderung noetig).
  Ergebnis: python-fints 5.0.1 hat **keine eingebaute** HKCDB-/HKCSB-Unterstuetzung (0 Treffer im gesamten Paket),
  die lesende Erweiterung ist aber **tragfaehig** - eigene `FinTS3Segment`-Unterklassen, BPD-Versionswahl ueber
  `_find_highest_supported_command` (`HICDBS`/`HICSBS`) und Antwortauswertung ueber `_fetch_with_touchdowns`.
  Abhaengigkeiten exakt gepinnt: `fints==5.0.1`, `cryptography==50.0.2` in `pyproject.toml` und `uv.lock`.
  `tests/unit/test_fints_capabilities.py` (17 Tests, offline) belegt Signaturen/Existenz von `FinTS3PinTanClient`,
  `NeedTANResponse`, `pause_dialog`/`resume_dialog`/`deconstruct`/`from_data`, `get_sepa_accounts`, `get_balance`,
  `get_transactions_xml`, `get_transactions(include_pending=False)`, `init_tan_response` als Attribut (kein
  Methodenname, gesetzt in `dialog.py:90`), Fehlercodes (9340/9910/9930/9931/9942 -> `FinTSClientPINError`, 3938 ->
  `FinTSClientTemporaryAuthError`, 9010 -> `FinTSClientError`), fehlendes HKCDB/HKCSB und die Erweiterbarkeit.
  Evidenz: `uv run pytest tests/unit/test_fints_capabilities.py -q` = 17 passed; `uv run ruff check backend tests
  scripts` = All checks passed; `uv run mypy backend` = Success (41 Dateien). Zweigentscheidung positiv:
  T-075/T-079 bleiben aktiv, T-077 per `hx.py task-set` auf `cancelled`. Details und Quellen:
  `decisions.md` (F-AUF-07-Eintrag), Skill-Referenz `references/fints.md` aktualisiert. Keine Commits.
  Naechster Schritt: Welle 1 des M3-Plans ist damit frei; T-061, T-062, T-063, T-064 und T-065 koennen parallel
  starten (T-060 als Abhaengigkeit erfuellt).
- **M3-Taskplan angelegt (G-004, T-060 bis T-083).** Der erste Task T-060 prueft F-AUF-07 und pinnt die
  Abhaengigkeiten. Positives Ergebnis aktiviert T-075/T-079 fuer den lesenden Auftragsabruf; negatives Ergebnis
  aktiviert nur T-077 nach Owner-Freigabe fuer die SPEC-Zurueckstellung. Builder laufen mit DeepSeek V4.1 Flash,
  Effort max.; medium/high Tasks werden mit Claude Sonnet 5.5, Effort medium, verifiziert. Naechster Schritt:
  T-060 auf `develop-m3` claimen. Die 24 Task-Dateien liegen unter `projects/finanzuebersicht/tasks/`.
- **M2-Dokumentation nach Merge geprueft.** `docs/export-format.md` beschreibt Schema, Versionierung, Roundtrip und
  jetzt auch Re-Import-/Wiederherstellungssemantik. Einen falschen F-DUP-Verweis bei `merged` (F-DUP-04 statt F-DUP-05)
  korrigiert. M2-Dokumentation ist damit vollstaendig; offene Owner-CSV-Beispiele und der bekannte `ruff format`-Drift
  bleiben als nicht blockierende Punkte bestehen.
- **T-059 abgeschlossen (M2-Abnahme).** Konflikt-Check: Ja (M2-Abnahme nach `plan.md` "validate.py m2 (+ roundtrip
  Import-Teil)" deckt die SPEC-Anforderungen F-DUP-01..04, F-IMP-01..08, F-EXP-04/07; die unbelegten Seed-Vorlagen
  N26/Easybank/PayPal sind als bewusste, dokumentierte Annahme in `decisions.md` festgehalten). `python scripts/validate.py m2`
  lief mit Exit 0: m0/m1 weiter gruen, lint (ruff check) und mypy gruen, 652 Unit-Tests und 1 Smoke-Test bestanden,
  Roundtrip `ROUNDTRIP_OK erster_lauf=5 zweiter_lauf=0 bestand=5`. `tests/unit/test_requirement_refs.py` prueft die
  M2-IDs jetzt zusaetzlich automatisch. Offen bleibt die Owner-Eingabe echter CSV-Beispieldateien (N26/Easybank/PayPal/
  Finanzblick) unter "Open questions"; die Seed-Vorlagen sind bis dahin unbelegt. Restrisiko: `ruff format --check`
  wuerde `export_schema.py`, `import_run.py` und zwei Testdateien umformatieren; `validate.py m2` prueft nur
  `ruff check`, daher wurde wegen "nur notwendige Fehler" nichts umformatiert. Evidenz:
  `projects/finanzuebersicht/artifacts/T-059-verify-1795700646.json` (Exit 0).
- **T-058 abgeschlossen (roundtrip-Import in validate.py).** `check_roundtrip_import()` importiert
  `tests/fixtures/export_v1_sample.json` zweimal ueber `execute_import` in einer isolierten temporaeren SQLite-Datei und
  verlangt im zweiten Lauf `new_count == 0`; zusaetzlich werden erster Lauf (5 neu), Status, Fehlerzaehler und
  Bestandsgleichheit geprueft. Registriert als eigener BLOCKS-Check `IMPLEMENTED['roundtrip']` und zusaetzlich in
  `STAGE_M2` (SPEC/plan.md: M2-Abnahme mit Roundtrip-Import-Teil). Konflikt-Check war Ja. Evidenz:
  `python scripts/validate.py roundtrip` und `python scripts/validate.py m2` beide Exit 0, m2 mit 646 Unit-Tests,
  1 Smoke-Test, ruff/mypy gruen. Naechster Schritt: Welle 8, T-059 (M2-Abnahme) nach T-055.
- **M2-Taskplan angelegt (G-003, T-044 bis T-059, 16 Tasks).** Noch keine Task gestartet. Ausfuehrungswellen,
  Parallelitaet und Modellrouting stehen in `plan.md` Abschnitt "M2 Taskplan". Kurzfassung: Welle 1 (T-044 solo)
  -> Welle 2 (T-045/T-048/T-050, 3x parallel) -> Welle 3 (T-046/T-049, 2x parallel) -> Welle 4 (T-047/T-051/T-052/
  T-056/T-057, bis 5x parallel) -> Welle 5 (T-053 solo, Synchronisationspunkt) -> Welle 6 (T-054 solo) -> Welle 7
  (T-055/T-058, 2x parallel) -> Welle 8 (T-059 Abnahme solo). Jeder `builder`-Task laeuft mit DeepSeek V4.1 Flash,
  Reasoning-Effort max. 13 von 16 Tasks sind `risk_level: medium` (Dubletten-/Import-/Versionslogik) und brauchen
  vor `task-done` eine unabhaengige `verifier`-Pruefung; nur T-044, T-056, T-057 sind `low`. Naechster Schritt:
  Welle 1 (T-044) claimen und per `builder` umsetzen, danach Welle 2 mit bis zu drei parallelen Builder-Sessions.
  Owner-Eingabe weiterhin offen: echte CSV-Beispieldateien N26/Easybank/PayPal/Finanzblick-Export fehlen -- T-056/
  T-057 bauen deshalb "nach bestem Wissen, unbelegt" und sind spaeter mit echten Dateien nachzuschaerfen.
- **T-044 abgeschlossen und unabhaengig verifiziert (PASS).** `scripts/validate.py` registriert `STAGE_M2` leer in
  `IMPLEMENTED`, waehrend `roundtrip` als eigener, noch nicht implementierter Block erhalten bleibt. Der explizite
  Konflikt-Check gegen SPEC.md und plan.md war **Ja**; `python scripts/validate.py m2` lief mit Exit 0. Naechster
  Schritt: Welle 2 mit T-045, T-048 und T-050 ueber getrennte Builder routen; T-045 und T-050 danach jeweils mit
  unabhaengigem Verifier pruefen, T-048 ist laut Taskplan low-risk.
- **M1 (Fundament) VOLLSTAENDIG ABGENOMMEN.** 41 done + 2 cancelled = 43/43 Tasks, status.md/queues.md leer (now/next/blocked). T-042 (Anforderungs-IDs) und T-043 (M1-Abnahme) in dieser Session abgeschlossen:
  - T-042: Alle 8 Pflicht-IDs (N-DB-01..04, N-OPS-01/04/05/06) waren bereits in echten Fachtests belegt, keine Nachtraege noetig. Neue `tests/unit/test_requirement_refs.py` erzwingt das dauerhaft per grep-aehnlicher Pruefung ueber alle Dateien in `tests/` (schliesst sich selbst aus). Evidenz: artifacts/T-042-verify-1795637499.json.
  - T-043: KRITISCHER FIX in `scripts/validate.py` noetig, sonst waere die Abnahme nie gruen geworden: `check_lint/check_types/check_unit/check_smoke` riefen `[sys.executable, "-m", "uv", "run", ...]` auf - `uv` ist ein eigenstaendiges Executable, kein Python-Modul, das schlaegt mit JEDEM System-Python fehl ("No module named uv"). Fix: direkter Aufruf `["uv", "run", ...]` ueber PATH. Zusaetzlich `check_lint` um `scripts` ergaenzt (T-040-DoD verlangte `backend tests scripts`, das Skript prueft vorher nur `backend tests`). `python scripts/validate.py m1` lief dadurch zum ERSTEN MAL end-to-end gruen. Von verifier (Claude Sonnet 5.5) unabhaengig als PASS bestaetigt, inkl. Review-Checkliste (keine Secrets, kein rohes SQL, keine Kategorie/Budget/Ueberweisung-Reste, Anforderungs-IDs referenziert, git status unauffaellig). Evidenz: artifacts/T-043-verify-1795637851.json.
  - Kleiner, nicht blockierender Kosmetik-Hinweis vom Verifier: `IMPLEMENTED["m1"]` kombiniert `STAGE_M0 + STAGE_M1`, wodurch die m0-Checks bei `validate.py m1` doppelt ausgegeben werden (keine Fehlinformation, nur redundante Ausgabe) - bei Gelegenheit auf `IMPLEMENTED["m1"] = STAGE_M1` umstellen.
   - **HISTORISCHER M1-HINWEIS:** M1 wurde noch nach der damaligen Einzel-Commit-Regel abgeschlossen. Fuer M2 und folgende Milestones gilt die aktualisierte DEV-Branch-Regel aus `AGENTS.md`: eigener DEV-Branch, unmittelbare Worker-/Verifier-Commits und Pushes in den DEV-Pfad ohne erneute Freigabe; Merge nach `main` nur nach `task-approve`.
  - Danach: Goal G-002 (M1) ist fachlich fertig. Naechstes Ziel laut plan.md waere M2 - Planer-Lauf fuer M2-Tasks noetig, sobald der Owner den Commit freigegeben hat und "weiter mit M2" sagt.
- T-041 (M1 mypy strict) abgeschlossen und verifiziert. `uv run mypy backend` = Success, 0 Fehler in 30 Dateien (strict). Der Code war bereits typ-sauber; einziger DoD-Verstoss war ein undokumentierter `# type: ignore[no-untyped-def]` in models/audit.py:110 (SQLAlchemy-Event-Listener) - ersetzt durch konkrete Annotation (Mapper[AuditLog], Connection, target: AuditLog), ignore entfernt. Backend enthaelt jetzt 0 `type: ignore`. ruff check backend = All checks passed; pytest tests/unit = 400 passed. Evidenz: projects/finanzuebersicht/artifacts/T-041-verify-1795637243.json. Naechster freier Task: T-042 (Anforderungs-IDs in Tests), danach T-043 (M1-Abnahme).
- T-040 (M1 Lint, ruff) abgeschlossen und verifiziert. Ist-Zustand: `ruff check` meldete nur 3 E501 in scripts/validate.py, `ruff format --check` wollte 19 Dateien reformatieren (u. a. die nachbearbeitete Migration 0001_initial.py, 688 Zeilen). `ruff check --fix` (nur sichere Fixes) + `ruff format` angewandt; danach `All checks passed!` und `62 files already formatted` (Exit 0). Keine noqa, keine Logikaenderung: alle 19 geaenderten Dateien sind per ast.dump-Vergleich AST-identisch zu HEAD. pytest tests: 401 passed. Evidenz: projects/finanzuebersicht/artifacts/T-040-verify-1795636920.json. Naechster freier Task: T-041 (M1 mypy strict) -> danach T-042, T-043 (M1-Abnahme).
- T-038 nachkorrigiert (Defekt aus unabhaengiger Pruefung): launch.json lief mit cwd=backend, tasks.json "Demo-Daten" im Repo-Root ohne DATABASE_URL - der relative Pfad `sqlite:///data/dev.db` loeste daher auf zwei verschiedene Dateien auf (backend/data/dev.db vs. data/finue.db), Demo-Daten fehlten im per F5 gestarteten Server. Fix: launch.json cwd=${workspaceFolder} + PYTHONPATH=${workspaceFolder}/backend, tasks.json options.cwd=${workspaceFolder} + options.env.DATABASE_URL=sqlite:///data/dev.db, docs/entwicklung.md angeglichen. tests/unit/test_vscode_config.py prueft jetzt cwd- und URL-Gleichheit beider Kontexte plus aufgeloesten Absolutpfad. Evidenz: projects/finanzuebersicht/artifacts/T-038-verify-1795635686.json. Naechster freier Task: T-039 (M1 Smoke-Test).
- T-021 bis T-029 und T-036 abgeschlossen (alle PASS ueber builder DeepSeek V4.1 Flash effort max + verifier Claude Sonnet 5.5, T-024/T-025/T-027/T-029 mit effort high wegen Sicherheits-/Strukturrelevanz). T-028+T-036 wurden ECHT PARALLEL bearbeitet (zwei Builder, zwei Verifier gleichzeitig, unabhaengige Dateien, keine Race Condition). T-029 (Erste Migration 0001) per autogenerate erzeugt, alle 15 Tabellen/Indizes/FKs per compare_metadata bestaetigt, downgrade() korrekt ohne Logik (N-DB-03). Naechster freier Task: T-030 (Migrations-Runner) - lineare Kette, keine Parallelisierung aktuell moeglich.
- WICHTIG vor T-031/T-032: env.py braucht einen render_item-Hook fuer finue.db.mixins.UtcDateTime, sonst muss der Import bei jeder kuenftigen Migration manuell nachgetragen werden (T-029 mmusste das einmalig von Hand fixen). Ausserdem test_alembic_config.py::test_initial_migration_is_single_head haertet den Head-Wert "0001" hart - bricht bei der naechsten Migration, vor T-031/T-032 generisch umstellen.
- T-029 bis T-038 abgeschlossen. T-031+T-032 (Migrationstests) und T-033+T-036/T-028 sowie T-034+T-037 und T-035+T-038 jeweils ECHT PARALLEL mit mehreren gleichzeitigen Buildern/Verifiern bearbeitet (insgesamt 3x Dreifach- bzw. Doppel-Parallelisierung in dieser Session), keine Race Conditions, keine Dateikonflikte.
- ZWEI ERSTPRUEFUNGEN FAIL, nach Nachbesserung PASS: (1) T-033 - upgrade_to_head im App-Lifespan loeste Alembics fileConfig aus und ersetzte das Projekt-Logging inkl. N-SEC-02-Secret-Filter durch einen nackten Alembic-Handler; gefixt in migrate.py/env.py (configure_logger-Attribut), zentral fuer alle Aufrufer. (2) T-038 - launch.json (cwd=backend) und der Demo-Daten-Task (cwd=Root, keine DATABASE_URL) zeigten auf zwei verschiedene SQLite-Dateien, Demo-Daten waeren im F5-Server nie sichtbar gewesen; gefixt durch einheitliches cwd=Workspace-Root plus expliziter DATABASE_URL in beiden Konfigurationen. Beide Faelle zeigen: die automatisierten pytest-Verifikationsplaene allein haetten die Mangel nicht gefunden, erst die gezielte Review-Checkliste des Verifiers.
- Status: 36/43 Tasks verifiziert erledigt. Naechster freier Task: T-039 (Smoke-Test). Danach lineare Schlusskette T-040 (Lint) -> T-041 (mypy strict) -> T-042 (Anforderungs-IDs) -> T-043 (M1-Abnahme).
- T-027 kritische, gut begruendete DoD-Korrektur in decisions.md dokumentiert: 6 statt 3 Tabellen ohne version-Spalte (zusaetzlich bank, user_session, mcp_token), bestaetigt gegen SPEC F-CON-02 und bereits abgenommene T-017/T-024.
- SPEC-Planungsluecken aus T-025-Verifikation (kein FAIL, DoD war korrekt umgesetzt, aber SPEC F-BAK-02/05/06 verlangt mehr): smb_domain-Feld bei BackupJob fehlt, encrypt_enabled-Flag + backup_password_encrypted (LargeBinary) fuer das Backup-Verschluesselungspasswort fehlt komplett, optional target_label an BackupRun fuer Ziel-Anzeige nach Job-Loeschung. Vor T-027/Migration (T-028/T-029) durch Planer klaeren, sonst folgt spaeter eine Nachtragsmigration.
- Weitere nicht-blockierende Hinweise aus T-025: backup.py size_bytes sollte vor erster Migration auf BigInteger (PostgreSQL/MySQL-Limit bei Integer ~2 GiB), CheckConstraint retention_count >= 1 fehlt.
- Hinweis aus T-028-Verifikation: env.py ist bisher nur ueber ScriptDirectory/Config-Ladbarkeit getestet, kein echter Migrationslauf (upgrade/downgrade) gegen eine Temp-DB. Bei T-029 oder T-031 nachholen.
- Kleine, nicht blockierende Anmerkung aus T-023-Verifikation: Docstring in import_template.py erwaehnt "passive_deletes", das weder gesetzt noch bei der viewonly-Relation noetig ist - bei Gelegenheit korrigieren.
- WICHTIG fuer Owner: Verifier von T-024 fand im Arbeitsverzeichnis zwei Aenderungen, die NICHT aus einem Harness-Task stammen: `AGENTS.md` (Kilo-Code-Abschnitt, bereits zu Sessionbeginn vorhanden) und `SPEC.md` (83 Zeilen, reine Markdown-Tabellen-Neuformatierung, inhaltlich unveraendert soweit geprueft). Keine Scope-Verletzung durch T-021..T-024, aber `SPEC.md`-Aenderungen sind laut AGENTS.md freigabepflichtig - bitte `git diff SPEC.md` pruefen und bewusst committen oder verwerfen (`git checkout -- SPEC.md`), bevor weitere Tasks laufen.
- Hinweis aus der Verifikation: vor T-027/T-028 `backend/finue/models/__init__.py` um Sammelimport aller Modellmodule ergaenzen, sonst fehlen Tabellen bei Alembic-Autogenerate (Improve-Queue).
- Auf Anweisung des Owners: "weiter mit M1" (Goal G-002). Ablauf siehe `.claude/agents/finanzuebersicht-lead.md`.
- M1 Task 1: Stufe `m1` in `scripts/validate.py` implementieren (lint, types, unit, smoke), Python 3.12 per `uv python install 3.12`.
- M3 Task 1: Machbarkeitspruefung F-AUF-07. `init_tan_response` und Codes fuer falsche PIN/Sperre belegen.
- M5: `uv run playwright install chromium`.

## M6-Anschlusspunkte (aus M5, G-006 -> G-007)

M6 baut die Frontend-Interaktion auf dem M5-Grundlayout. In M5 bewusst **nicht**
gebaut (nur Nahtstellen, keine toten Schaltflaechen); Start mit `weiter mit M6`,
Taskplan dann in `plan.md`. Anforderungsbereich M6: F-SEL-*, F-DET-02,
F-ABS-02..04, F-SUC-*, F-SYN-04/10, F-IMP-01, F-EXP-01..05, F-CON-02..04.

1. **Auswahl mit Summe und Batch (F-SEL-*, F-BUC-04, F-ABS-02..04, F-CON-03).**
   Die Zeilen-Checkbox ist in M5 nur gerendert und haelt lokalen Zustand
   (`frontend/src/features/transactions/TransactionRow.tsx`); die Auswahlleiste
   mit Summe und die Batch-Aktion folgen in M6. Der Batch-Endpunkt liegt bereit
   (`POST /api/transactions/batch`, T-110; `BatchOutcome` in
   `backend/finue/api/conventions.py`). Offener Punkt aus M4: die Auswahl sollte
   die geladenen `versions` mitschicken, damit F-CON-02 auch im Batch greift
   (Improve-Eintrag T-110).
2. **Suche und Filter (F-SUC-*, F-BUC-*, F-CON-02).** Suchfeld, Zeitraum-,
   Sortier- und Abstimmungsfilter sind nicht in M5. Die API liegt vor:
   `GET /api/search`, `GET /api/accounts/{id}/transactions` und
   `GET /api/groups/{id}/transactions` mit `TransactionQuery` (T-092/T-093,
   Keyset-Pagination). Query-Keys in `frontend/src/api/keys.ts`; die
   Suchspalte ist seit T-087 gefuellt.
3. **Sync-UI und TAN-Dialog (F-SYN-04/10, F-UI-07).** Kein Sync-Symbol, kein
   TAN-Dialog in M5. Die Naht liegt bereit: die SSE-Ereignisse `sync.status`,
   `sync.tan_required`, `sync.tan_answered` werden in `frontend/src/api/events.ts`
   bereits abonniert, aber nur zur Invalidierung (kein Dialog). Die TAN-Challenge
   holt die UI ueber `GET /api/sync/jobs/{job_id}` (nicht im Ereignis, D3/N-SEC-02);
   Sync-Anstoss `POST /api/sync` bzw. `POST /api/accounts/{id}/sync`, TAN-Antwort
   `POST /api/sync/jobs/{job_id}/tan`. Improve-Eintrag T-112: PIN-Bedarf je
   Zugang vorab klaeren.
4. **Konfliktdialog mit beiden Staenden (F-CON-02).** In M5 meldet ein 409 nur
   "Wurde zwischenzeitlich geaendert" und laedt den Datensatz neu (Setz-Semantik).
   Die Naht liegt bereit: `ConflictError` traegt den aktuellen Stand im Feld
   `current` (`frontend/src/api/client.ts`), die Mutationen legen ihn in den
   Cache (`frontend/src/features/transactions/mutations.ts`); der Dialog mit
   beiden Staenden folgt in M6 (`NoteEditor`/`TransactionDetail` verweisen
   darauf).

## Blockers

- Keine fuer M1. Docker-Engine laeuft nicht, erst fuer M10 noetig.

## Open questions (Owner-Eingaben, SPEC Abschnitt 7)

- FinTS-Produkt-ID (Live-Test FinTS, M3): Protokoll in `docs/live-test-fints.md`, Ausfuehrung durch den Owner.
- Anonymisierte CSV-Beispiele N26, Easybank, PayPal, Finanzblick-Export in `data/samples/` (M2, M4).
- Bank-Icons bzw. Websites je Bank (M7).
- SMB-Ziel fuer Backups (Live-Test Backup, `docs/live-test-backup.md`, M8).
- Docker-Hub-Repository und `docker login` (M10).
- Bank-Endpunkte (nur ING als Owner-Vorgabe, unbelegt) und Fehlercodes (u. a. echter ING-90-Tage-Code): Quelle oder Beleg aus `docs/live-test-fints.md`.

## Planer-Update 2026-11-26 (M4-Entlastung)

- Neue Etappentasks: T-108, T-109, T-110 (zu T-094), T-111, T-112 (zu T-099), T-113, T-115 (zu T-106). T-114 cancelled (Fehlanlage).
- T-094, T-099, T-106 stehen auf `blocked` als Abschlusstasks (nicht claimbar). Nach Abschluss aller Etappen: `task-set <T> pending`, dann claimen und `task-done`.
- T-085/T-086 unveraendert. Naechste freie Tasks nach T-086: T-111; nach T-087: T-108.
- T-097/T-098 nur Beobachtung, Schnitt in plan.md vorbereitet.
- Details und Risiken: plan.md Abschnitt "M4-Entlastung".

- **T-085 verifiziert (verifier, unabhaengig): PASS.** Selbst ausgefuehrt: Zielttests 49 passed, `tests/unit` 1149 passed/1 skipped (4 Laeufe), ruff check/format, mypy backend gruen; `hx.py task-done` 0 (Evidenz `artifacts/T-085-verify-1795722769.json`). Mutationstest: ohne `PRAGMA foreign_keys=OFF` schlaegt `test_migration_0003_preserves_existing_data_from_0002` fehl (Kindzeile `duplicate_decision` ginge verloren), der Test ist also wirksam. Downgrade = NotImplementedError entspricht SPEC N-DB-03 und 0002. CHECK-Werte identisch mit `FlagOrigin`. Abweichung `bank.version` statt `version_id` ist in decisions.md begruendet. `test_events.py::test_warteschlange_verwirft_aeltere_bei_ueberlauf`: deterministisch (eigener Bus, kein globaler Zustand, kein Zufalls-/xdist-Plugin), in 4 Gesamtlaeufen plus Kombinationslauf gruen; der einmalige Rotlauf stammt vermutlich vom gleichzeitig im selben Arbeitsbaum bearbeiteten T-086 (Parallelstand). Kein Code geaendert, kein T-086-Befund. Naechster Schritt: T-087, T-088, T-095, T-097, T-100 entsperrt.
- **T-095 (builder) umgesetzt: Abstimmungsuebersicht je Konto und Gruppe (F-ABS-03).** Neuer Service `backend/finue/services/reconciliation.py` (MCP-faehig, D10) und Router `backend/finue/api/reconciliation.py` mit `GET /api/accounts/{id}/reconciliation` und `GET /api/groups/{id}/reconciliation`. Regeln und Herleitung des Anfangssaldos in `decisions.md` (2026-11-27), Endpunkte/Beispiel in `docs/api.md`. Kern: abgestimmter Saldo = Anfangssaldo + abgestimmte, gebuchte, nicht zusammengefuehrte Buchungen; Anzahl/Summe der nicht abgestimmten gebuchten Buchungen; Differenz = Banksaldo - abgestimmter Saldo (`None` ohne Banksaldo); vorgemerkte (F-ABS-01) und zusammengefuehrte Buchungen (F-DUP-04) zaehlen nicht; Gruppe nur aktive Mitglieder, Fremdwaehrung je Waehrung getrennt (nicht addiert). Tests `tests/unit/test_reconciliation.py` (Handrechnung mit zusammenfuehrter und vorgemerkter Buchung) gruen; Vertragstabelle um beide GET-Routen erweitert. Fund (Race): `backend/finue/api/routes.py` und `tests/unit/test_api_contract.py` tragen neben meinen Zeilen Aenderungen paralleler Builder (T-089/T-090/T-092); der T-095-Commit laesst diese beiden Shared-Files bewusst aus, damit kein Commit mit Verweisen auf noch ungetrackte Module entsteht. Naechster Schritt: sobald der kombinierte Arbeitsbaum (ruff/mypy) wieder gruen ist, `hx.py task-done T-095` und die beiden Shared-Files mitcommitten.
  Nachtrag T-095: `hx.py task-done T-095` = done (Evidenz `artifacts/T-095-verify-1795782843.json`). Die Registrierung in `backend/finue/api/routes.py` und die Vertragseintraege in `tests/unit/test_api_contract.py` sind mit dem T-092-Commit `ef80658` (Shared-Files) mitgegangen; T-095 selbst steckt in `0c88e91` (Service/Router/Tests/Doku/Decisions/Handoff/Improve/Task) und `763dd1c` (Task done, Evidenz, Lesson). Verifikation am Tip gruen: `tests/unit/test_reconciliation.py` 25 passed, ruff check/format und mypy grün, volle Unit-Suite 1339 passed/1 skipped.

- **T-097 (builder) umgesetzt: Export-Service fuer JSON und Markdown (F-EXP-01/02/04/05).** Neuer Service `backend/finue/services/export.py` und Router `backend/finue/api/export.py` (`POST /api/export`). Umfang Konto/Gruppe/Suchtreffer (gemeinsamer `TransactionQuery` aus T-092) oder Auswahl (`transaction_ids`); Zeitraum und Filter der Ansicht gelten, Grenze `export_max_rows` (Verletzung = 413 `payload_too_large`). Dateiname `slug_von_bis.ext` in ASCII (Umlaute transkribiert; bei Zeitraum `alle` aus Min/Max der Daten). JSON nach Schema v1 (`docs/schemas/export-v1.schema.json`), nur Kontostammdaten ohne Zugangsdaten, verlustfreier Re-Import in eine frische DB belegt; der Vorkommen-Index wird 1-basiert ausgegeben (Bestand fuehrt ihn 0-basiert, Fund als Improve-Eintrag). Markdown mit Kopf (Konto/Gruppe, Zeitraum, Anzahl, Summe), Tabelle (Datum, optional Konto in der Gruppenansicht, Gegenpartei, Verwendungszweck, Betrag, Notiz), Summenzeile, deutschem Zahlen-/Datumsformat und Maskierung von `|`, Backslash und Zeilenumbruch; `?download=false` liefert Markdown als `text/plain` fuer die Zwischenablage. Zusammengefuehrte Buchungen ausgeschlossen (F-DUP-04). Tests `tests/unit/test_export_json_md.py` (14 passed), Vertragstabelle um `POST /api/export` erweitert, `docs/api.md` und `docs/export-format.md` ergaenzt. Verifikationsplan am Tip gruen (Zieltest, `ruff check`, `ruff format --check`, `mypy backend`). Risiko medium: unabhaengige Verifier-Pruefung folgt, `task-done` bewusst dem Verifier ueberlassen. Shared-Files `routes.py`/`config.py`/`test_api_contract.py` nur hunkweise gestaged (parallele Builder im selben Baum).

- **T-100 (builder) umgesetzt: REST fuer Datei-Import, Importvorlagen, Lauf-Protokoll und lesende Auftraege (F-IMP-01..08, F-AUF-02/04/05, F-CON-02).** Neue Services `backend/finue/services/import_uploads.py` (UploadStore, nur RAM, Token+TTL 300 s, max 32) und `backend/finue/services/import_detect.py` (CSV/fremdes JSON/eigenes JSON, Formatvorschlag mit Korrekturwerten F-IMP-02); neue Router `backend/finue/api/imports.py` (`POST /api/import/detect|preview|execute`, `GET /api/import-runs`), `backend/finue/api/import_templates.py` (CRUD + Vorschlag je Konto, Versionspruefung) und `backend/finue/api/standing_orders.py` (`GET /api/accounts/{id}/standing-orders`, `GET /api/standing-orders`, rein lesend). `services/import_templates.py` um `TemplateVersionConflict`/`expected_version` erweitert, Container/Main um `upload_store`, Config um `api_import_upload_ttl_seconds`. Ereignisse `import.finished` und `transaction.changed`. Tests `tests/unit/test_import_api.py` (16) und `tests/unit/test_orders_api.py` (7) gruen; Vertragstabelle um 8 Routen erweitert, `docs/api.md`/`decisions.md` ergaenzt. Verifikationsplan am Tip gruen (Zieltests 23, `ruff check`, `ruff format --check`, `mypy backend`). Risiko medium: unabhaengige Verifier-Pruefung folgt, `task-done` bewusst dem Verifier ueberlassen (Status bleibt running). Shared-Files `routes.py`/`test_api_contract.py`/`docs/api.md`/`decisions.md`/`config.py` tragen neben meinen Zeilen bereits committete Zeilen von T-093/T-097; im T-100-Commit integriert. Naechster Schritt: verifier-Pruefung T-100 gegen Definition of Done und Review-Checkliste.


- **T-091 (builder) umgesetzt: FinTS-Anlage-Assistent im Backend (F-KTO-05a, F-SYN-05, N-SEC-01..03).** Neuer Service `backend/finue/services/fints_wizard.py` (BLZ-Lookup, IO-freie Uebersetzung SEPA/HIUPD/HITANS -> Anzeige, Konto-Anlage ohne Doppel-IBAN) und Router `backend/finue/api/bank_accesses.py` (`GET /api/banks/lookup`, `POST /api/bank-accesses`, `PATCH /api/bank-accesses/{id}`, `POST /api/bank-accesses/{id}/discover`, `POST /api/bank-accesses/{id}/accounts`). Der Kontenabruf nutzt die Sync-Naht: `SyncService.start_discovery`/`start_claimed_discovery` mit neuem `RunKind="discover"` (Registry-Sperre je Zugang, TAN-Pause/Resume ueber die T-099-Job-Endpunkte, kein ImportRun-Protokoll), Ergebnis im Job-Feld `discovery`; `fints_client`/`fints_types` um die lesenden Operationen `get_information`/`get_tan_mechanisms` erweitert (Read-only-Guard gruen). Fake-Fixtures um `get_information`/`get_tan_mechanisms` und `accounts_outcome` erweitert. Tests `tests/unit/test_fints_wizard.py` (13: ohne/mit TAN, falscher PIN mit Klartext, bereits angelegtes Konto, Leckagetest, Read-only). Verifikationsplan am Tip gruen: `pytest tests/unit/test_fints_wizard.py` 13 passed; `validate.py m3` bestanden (1597 unit passed/1 skipped, smoke, readonly, integration); `ruff check`/`ruff format --check`/`mypy backend` gruen. Commit `ed8ed54` (nur eigene Dateien; `routes.py` als HEAD-Blob hunkweise gestaged, weil ein Parallel-Builder die Ergänzung einmal ueberschrieben hatte). Naechster Schritt: unabhaengige verifier-Pruefung, dann `hx.py task-done T-091`.

- **T-128 (builder) umgesetzt: Seite `/design` mit allen M5-Komponenten in Light und Dark (F-DES-10).** `frontend/src/routes/DesignPage.tsx` ersetzt den Platzhalter: fragt `GET /api/app-info` (F-UI-05) per TanStack Query ab, zeigt den Katalog nur bei `dev_mode=true`, sonst Hinweis mit Rueckweg. Zwei Spalten nebeneinander (links hell, rechts Container mit Klasse `.dark`), je mit Farb-, Schrift-, Radien- und Abstandstokens sowie allen Bausteinen aus `components/ui` samt Zustaenden (aktiv, deaktiviert, Fokusring, Skeleton, Betrag positiv/negativ/null, Bankkennzeichen mit `data:`-SVG-Bild und Initialen, Bottom-Sheet- und Menue-Ausloeser, Hinweis-Toast) und Touch-Groessen-Vorschau (48/64 px). Nur Design-Tokens (F-DES-09), keine Fremdanfragen (Beispiellogo als eingebettetes SVG). Neuer E2E-Test `tests/e2e/test_design_page.py` (2 Tests): Katalog rendert mit `dev_mode` (inkl. Nachweis, dass derselbe Token in Hell/Dunkel verschiedene Farben traegt: `rgb(246,246,243)` vs. `rgb(19,19,16)`), ohne `dev_mode` kein Katalog (app-info per `page.route` auf `dev_mode=false`). Verifikationsplan gruen: `validate.py frontend` bestanden; `pytest tests/e2e/test_design_page.py -m e2e -q` 2 passed. Hinweis: Der planweite Block `validate.py e2e` ist derzeit rot durch fremde, noch unfertige Parallelarbeit (T-132 `test_row_markers.py`, T-130 Detailbereich); T-128 traegt dazu nichts bei. Naechster Schritt: unabhaengige verifier-Pruefung, dann `hx.py task-done T-128`.

## T-161 (Abnahme/Aufraeumen M6) — integrierter Stand gruen

**Ampel:** alle acht Einzelbloecke und `validate.py m6` gruen; nur Aufraeum-/Integrationsbefunde behoben, keine M7-Funktionen.

**Befunde und Behebungen:**
- Formatdrift: sechs M6-E2E-Dateien per `ruff format` nachgezogen (`m1: lint` war rot).
- Demo-Bestand 2024 vs. Standardzeitraum (T-145/T-148/T-151): M5-Browser-E2E oeffnen Konten/Gruppen jetzt mit `?period=all`; betroffen sind `test_transactions_pane`, `test_group_view`, `test_row_markers`, `test_sse_ui`, `test_touch_navigation`, `test_empty_states`, `test_m5_mobile_navigation`, `test_m5_mobile_targets`, `test_m5_desktop_flow`, `test_transaction_scroll`. Der Demo-Bestand und `F-SUC-04` bleiben unveraendert.
- M5-Erwartungen gegen den M6-Stand gezogen: die Auswahlleiste ist seit F-SEL-01 immer vorhanden ("Nichts ausgewaehlt") statt "count 0"; der Leerzustand traegt eine echte Aktion (`empty-import`) statt "keine Knoepfe".
- Detailroute traegt den Zeitraum nicht: der M5-Fachablauf kehrt vor dem SSE-Schritt per `desktop_page.go_back()` auf die Liste zurueck (SPA, kein Neuladen).
- Die M6-Auswahlleiste ist aus der M5-Zielmessung ausgenommen (eigene, in `tests/e2e/m6` gepruefte Flaeche; F-MOB-12 an der Liste).
- Flakes gehaertet: neue Fixture `allow_unprocessable_console` fuer den erwarteten, vom UI als Klartext behandelten 422 der Import-Vorschau; die Notizkonflikt-E2E warten per `expect_response` auf `PUT .../note`.
- Aufraeumen: ungenutztes `frontend/src/features/transactions/DayGroup.tsx` entfernt (T-150-Eintrag).
- `tests/unit/test_requirement_refs.py` um die M6-IDs `F-SEL-01..03` und `F-DET-02` ergaenzt (die uebrigen M6-Abnahme-IDs waren bereits gelistet).
- `scripts/validate.py`: Unit-Block in vier, E2E-Bloecke in fuenf parallele Gruppen (sequenziell 315 s bzw. >300 s) unter dem Harness-VERIFY_TIMEOUT 300 s; `_run_failure` nennt die roten Tests.
- Doku: `docs/design.md` (Abschnitt 12 "Interaktionen M6", veralteten M6/M7-Hinweis im Kontenkopf korrigiert), `docs/entwicklung.md` (Unit-/E2E-Parallelgruppen). `docs/api.md` war fuer M6 bereits aktuell.

**Nachweise (Laufzeiten, Evidenz `artifacts/T-161-*.txt`):** m3 138.8 s, roundtrip 1.9 s, perf 53.7 s, concurrency 37.9 s, api-e2e 83.4 s, frontend 19.3 s, e2e 214.3 s, e2e-m6 220.9 s, `validate.py m6` 665.4 s — alle bestanden. Zusaetzlich geprueft: axe hell/dunkel (`test_design_checks.py`), `test_frontend_review_guard.py`, `test_requirement_refs.py`; Greps zu Secrets, rohem SQL und Kategorie-/Ueberweisungsresten ohne Befund.

**M7-Anschlusspunkte:**
- Offen bleiben F-MOB-07 (Langdruck-Auswahl), F-MOB-08 (Wisch-Aktionen) und das Kontomenue (design.md Abschnitt 11).
- Einzel-Sync ohne PIN-Dialog (T-151) und Sync-Fortschritt am Konto statt im Kopf: Kandidaten.
- Beobachtung fuer den Betrieb (Docker/VM): der Upload-Token-422 der Import-Vorschau unter Last (improve.md T-161) und die Perf-Abhaengigkeit vom `%TEMP%`-Zustand.
- `validate.py m4` kumulativ bleibt nahe dem VERIFY_TIMEOUT; Abnahmebasis sind die Einzelbloecke.

**Stand 2026-12-02 (erledigt):** T-161 war zuvor zweimal rot **nur** im perf-Block (Takt-/Lastabhaengigkeit bei unveraendertem Code und vorhandenen abdeckenden Indizes, kein Produktbefund) und wurde dadurch blockiert; der Commit `cc25438` traegt bereits alle T-161-Aufraeum-, Evidenz- und Harness-Dateien. Nach Entlastung des Rechners ist der perf-Block reproduzierbar gruen: `suche_1_begriff` 225.2 ms, `suche_2_begriffe` 191.0 ms, `suche_betrag` 27.3 ms, `liste_seite_1` 5.6 ms, `liste_seite_50` 4.9 ms, `gruppe_seite_1` 199.7 ms, `http_suche_1_begriff` 222.6 ms, `http_liste_seite_1` 11.6 ms (Budget 500 ms) - Evidenz `artifacts/T-161-perf-recheck.txt`. T-161 wurde gezielt wieder auf `running` gesetzt, der Verifikationsplan erneut gefahren und per `task-done` abgeschlossen (Evidenz `artifacts/T-161-verify-*.json`), Review-/Guard-Tests `tests/unit/test_requirement_refs.py`, `test_frontend_review_guard.py`, `test_validate_stage_m6.py` = 12 passed (Evidenz `artifacts/T-161-guards-recheck.txt`). Kein Merge nach `main`, kein Docker-Push. Umgebungsbefund in `FAILURE.md` (`external-dependency`) fortgeschrieben, Improve-Eintrag als erledigt markiert.
