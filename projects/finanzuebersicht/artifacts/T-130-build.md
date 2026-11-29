# T-130 M5 Detailbereich Einzelbuchung - Bauschein

Risiko medium (Frontend, Versions-/Setz-Semantik). Claim gezielt per
`python hx.py task-set finanzuebersicht T-130 running` im gemeinsamen
Arbeitsbaum; nur eigene Hunks gestaged.

## Umfang

- `frontend/src/routes/DetailPane.tsx` (ersetzt den Platzhalter): liest
  `transactionId` aus der Route; ohne Auswahl Hinweis "Buchung auswaehlen",
  sonst `TransactionDetail` in einem lokalen `ToastProvider`.
- `frontend/src/features/detail/TransactionDetail.tsx` (neu): Anzeige nach
  F-DET-01 (Gegenpartei, IBAN, Betrag gross, Verwendungszweck aufklappbar
  vollstaendig, Buchungstag, Wertstellung, Buchungsart, Quelle mit Import-Lauf,
  Pruef-Flag, Abstimmung mit Zeitpunkt/Herkunft, externe Referenz nur Anzeige),
  Kennzeichen per Setz-Semantik, Hinweis-Toast bei 409.
- `frontend/src/features/detail/NoteEditor.tsx` (neu): Notiz ersetzen mit
  Version; Entwurf bleibt bei Konflikt erhalten.
- `frontend/src/features/transactions/mutations.ts` (neu): `useSetChecked`,
  `useSetReconciled`, `useSetNote`; Erfolg schreibt den Detail-Cache und
  invalidiert `transactions.root`, 409 legt `current` in den Cache.
- `frontend/src/features/orders/OrderDetail.tsx` (neu): leere Einschubkomponente
  (rendert `null`), Route-Zustand fuer Auftraege folgt mit T-135.
- `tests/e2e/test_detail_pane.py` (neu): 6 Desktop-E2E-Tests.

## Entscheidungen

- **Buchungsart (F-DET-01):** Das Modell fuehrt kein eigenes Feld "Buchungsart"
  (auch das Detail-DTO aus T-108 nicht). Angezeigt wird der vorhandene
  Buchungsstatus (`gebucht`/`vorgemerkt`) als Buchungsart; die Quelle
  (`fints`/`csv`/`json`) steht getrennt als "Quelle" mit Import-Lauf. Kein neues
  Feld, keine Migration (out of scope), keine Erfindung.
- **ToastProvider:** Die App-Shell (T-124) traegt keinen app-weiten
  `ToastProvider`; T-125 lieferte nur die Komponente. Damit der Konflikthinweis
  (F-CON-02) ohne Fremddatei-Aenderung funktioniert, kapselt `DetailPane` den
  Detailbereich in einen eigenen `ToastProvider` (fixed unten). Empfehlung fuer
  die Shell steht in `improve.md`.
- **409-Test ohne Page-Waechter:** Der absichtliche 409 erzeugt im Browser die
  Konsolenmeldung "Failed to load resource: ... 409 (Conflict)", die der
  E2E-Waechter (T-122) als Fehler wertet. Dieser eine Test faehrt eine eigene
  Seite ohne Waechter; die uebrigen Tests nutzen weiter `desktop_page`, die
  Pruefung auf fremde Hosts deckt `test_smoke_ui` ab. Improve-Kandidat:
  Waechter um HTTP-Status-Konsolenmeldungen entlasten.

## Verifikation (Verifikationsplan, je Exit 0)

- `python scripts/validate.py frontend` -> `[OK] frontend: lint, typecheck,
  test, build bestanden`.
- `uv run pytest tests/e2e/test_detail_pane.py -m e2e -q` -> `6 passed`.

Abgedeckt: F-DET-01 (Felder, Auswahlhinweis), F-ABS-01/02 (geprueft setzen,
Vormerkung nicht abstimmbar), F-CON-01 (Setz-Semantik), F-CON-02 (409 laedt neu,
Eingabe bleibt erhalten).
