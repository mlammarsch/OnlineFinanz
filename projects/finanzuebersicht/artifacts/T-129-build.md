# T-129 Build-Evidenz: Buchungsliste I

Task: T-129 (M5, G-006, F-BUC-01..05 Anzeige, F-MOB-03, F-DES-05, Risiko low).
DEV-Branch `m5/develop`. Abhaengigkeiten: T-123 (Basiskomponenten I), T-124
(App-Shell/Routing). Keine Aenderung an `package.json`/Lockfile, keine
`index.ts`-Sammeldateien, keine fremden Serveranfragen, keine M6/M7-Funktionen
(plan.md Abschnitt M5, Abgrenzung). Nur Design-Tokens (F-DES-09), Symbole nur
Lucide (F-DES-07), UI-Texte Deutsch.

## Geloeschte/ersetzte Datei

| Datei | Inhalt | Anforderung |
|---|---|---|
| `frontend/src/routes/TransactionsPane.tsx` | Platzhalter aus T-124 ersetzt: loest den Routenparameter `accountId`/`groupId` zu einem Bereich `{kind: account \| group, id}` auf und rendert `TransactionList` (bei fehlendem/ungueltigem Parameter `null`) | F-UI-01, F-BUC-05 |

## Neu angelegte Dateien

| Datei | Inhalt | Anforderung |
|---|---|---|
| `frontend/src/features/transactions/useTransactionList.ts` | Bereichstyp `{kind, id}`; TanStack-Query ueber den zentralen Query-Key (`api/keys.ts`); laedt nur die **erste Seite**; Zeitraum `period=all` (in M5 kein Filter, M6 folgt) | F-BUC-01/05, F-UI-04, F-MCP-11 |
| `frontend/src/features/transactions/TransactionsHeader.tsx` | Kopf: `BankAvatar`, Name (bzw. Gruppenname mit Kontenzahl), Saldo gross (`Amount size="heading"`), Reiter "Buchungen" | F-BUC-01 |
| `frontend/src/features/transactions/PendingSection.tsx` | Bereich "Vorgemerkte Buchungen" mit Summe und Saldo inkl. Vormerkungen, Zeilen darunter | F-BUC-02 |
| `frontend/src/features/transactions/DayGroup.tsx` | Tageskopf mit Datum (TT.MM.JJJJ), Tagessumme in Klammern, Saldo am Tagesende (rueckwaerts berechnet, Service T-093), Zeilen darunter | F-BUC-03 |
| `frontend/src/features/transactions/TransactionRow.tsx` | Zeile: `Checkbox` (lokaler Auswahlzustand), Statusmarken Vorgemerkt/Quelle (`Badge`), Gegenpartei halbfett, Verwendungszweck einzeilig gekuerzt (`truncate`), Marker Notiz/geprueft/abgestimmt (nur Anzeige), optionale Kontokennzeichnung (`accountName`), Betrag nie gekuerzt (`Amount`, Vorzeichen/Farbe); Touch-Hoehe >= 64 px (`touch:min-h-16`); Klickflaeche navigiert zur Detailroute | F-BUC-04/05, F-MOB-03, F-DES-05 |
| `frontend/src/features/transactions/TransactionList.tsx` | Fuehrt Kopf, Auftrags-Einschub, Vormerkungen und Tagesgruppen zusammen; Ladeplatzhalter (`Skeleton`) und Fehlerzustand; haelt den lokalen Auswahlzustand; Navigation zur Detailroute; ignoriert `next_cursor` (Nachladen T-131) | F-BUC-01..05, F-DES-08 |
| `frontend/src/features/orders/OrdersSection.tsx` | Leerer Einschub oberhalb der Vormerkungen (rendert `null`); wird von T-135 gefuellt | F-AUF (T-135) |
| `frontend/src/features/empty/EmptyTransactions.tsx` | Leerer Einschub bei 0 Buchungen (rendert `null`); wird von T-136 gefuellt | F-UI-06 (T-136) |
| `tests/e2e/test_transactions_pane.py` | Browser-E2E mit Demo-Bestand: Kopf, Vormerkungen, Tageskopf-Werte, Vorzeichen/Farbe, Kuerzung, Checkbox-Auswahlzustand, Klick-Navigation, Touch-Hoehe, Gruppenansicht | F-BUC-01..05, F-MOB-03, F-DES-05 |

Kein `index.ts`; Komponenten werden direkt aus ihrer Datei importiert.

## Abgrenzung (nichts aus M6/M7)

- Checkbox rendert und haelt lokalen Auswahlzustand; **keine** Auswahlleiste,
  keine Auswahlsumme, kein Batch (M6). Der E2E-Test sichert `selection-bar` ab.
- Kein Zeitraum-/Sortier-/Abstimmungsfilter, kein Suchfeld (M6): die Liste laedt
  den gesamten Bestand (`period=all`), damit auch aeltere Buchungen sichtbar sind,
  bevor der Nutzer den Filter bedienen kann.
- Kein Nachladen/virtuelles Scrollen (T-131): die Liste nutzt nur die erste Seite.
- Das Umschalten von "geprueft/abgestimmt" direkt in der Zeile folgt mit T-132;
  die Marker zeigen nur den Stand (F-BUC-04 Desktop-Umschalten = T-132).
- Auftragsbereich und Leerzustand sind leere Einschuebe (T-135/T-136).

## Verifikation (Verifikationsplan, alle Exit 0)

- `python scripts/validate.py frontend` - **bestanden**: lint (ESLint, ohne
  Fehler/Warnungen), typecheck (`tsc --noEmit`), test (Vitest **9 Dateien,
  74 Tests**), build (`vite build`, 2278 Module).
- `uv run pytest tests/e2e/test_transactions_pane.py -m e2e -q` - **6 passed**
  (29,08 s; Chromium, Desktop 1440x900 / Mobil 390x844 mit Touch; Uvicorn mit
  einem Worker, Demo-Bestand, Netzwerkwaechter ohne fremde Anfragen oder
  Konsolenfehler).

Reproduktion: `projects/finanzuebersicht/artifacts/T-129-verify-<ts>.json`
(erzeugt von `hx.py task-done`).

## Offen

- Risiko low: kein separater Verifier; `task-done` nach gruenem Verifikationsplan.
- Kein Push.
- Der Arbeitsbaum wird parallel von T-118/T-127/T-130 bearbeitet; es wurden nur
  die T-129-Dateien angelegt/geaendert, fremde Aenderungen blieben unangetastet.
