# T-136 Leerzustaende (M5, F-UI-05, F-UI-06) - Baunachweis

Risiko low. Claim gezielt per `python hx.py task-set finanzuebersicht T-136 running`.

## Umfang

Leerzustaende des Grundlayouts gemaess F-UI-05 (Startseite ohne Konten) und
F-UI-06 (Konto ohne Buchungen, Gruppe ohne Konten). Basis: T-117 (Entwicklungs-
modus, `GET /api/app-info`, `POST /api/dev/demo`), T-127 (Kontenliste),
T-129 (Buchungsliste mit leerem Einschub `EmptyTransactions`).

Neu/geaendert (nur eigener Scope):

- `frontend/src/features/empty/StartPage.tsx` (neu): Startseite ohne Konten mit
  den drei grossen Aktionen aus F-UI-05 - "Bankkonto per FinTS verbinden"
  (`/einrichten/fints`), "Offline-Konto anlegen und Datei importieren"
  (`/einrichten/offline`), "Backup wiederherstellen" (`/wiederherstellen`) - und
  nur bei `devMode` zusaetzlich "Demo-Daten laden" (`POST /api/dev/demo`; danach
  `accounts.root` und `appInfo` neu laden). Nur Design-Tokens (F-DES-09), Symbole
  aus Lucide (F-DES-07), Trefferflaechen 72 px im Touch (`touch:min-h-18`).
- `frontend/src/features/empty/EmptyTransactions.tsx` (gefuellt): Leerzustand
  "Konto ohne Buchungen" mit Erklaerung und naechstem Schritt als Text-Hinweis
  (Sync/Import folgen M6, keine toten Schaltflaechen, F-UI-06); Bereich wird aus
  der Route abgeleitet, fuer eine Gruppe ohne Konten erscheint der eigene
  Hinweis (Kontenzahl ueber `GET /api/groups`).
- `frontend/src/routes/AccountsPane.tsx` (geaendert): liest `GET /api/app-info`
  und zeigt bei `has_accounts === false` die Startseite, sonst den Platzhalter in
  Form des spaeteren Inhalts. Kein Sync-Symbol, kein Kontomenue (M6/M7).
- `tests/e2e/test_empty_states.py` (neu): leere DB zeigt Startseite mit den drei
  Aktionen und der Demo-Aktion; Demo-Laden fuellt den Bestand und laesst die
  Startseite der Kontenliste weichen; ohne Entwicklungsmodus fehlt die
  Demo-Aktion; Konto ohne Buchungen und Gruppe ohne Konten zeigen Erklaerung und
  Text-Hinweis. Requirement-IDs F-UI-05/F-UI-06 in den Docstrings.

## Integration mit T-127 (Kontenliste)

T-127 ersetzt `routes/AccountsPane.tsx` durch die Kontenliste (Kontokarten,
Gruppen, Gesamtsaldo). Der T-136-Zweig "keine Konten -> Startseite" gehoert in
diese Datei: Beim Zusammenfuehren von T-127 den Zweig
`if (accounts.length === 0) return <StartPage devMode={...} />` vor die Liste
setzen. Die Startseite selbst ist unveraendert wiederverwendbar; die
Demo-Aktion laedt `accounts.root` und `appInfo` neu.

## Verifikation

Plan (beide Exit 0):

- `python scripts/validate.py frontend` -> `[OK] ... lint, typecheck, test,
  build bestanden`. Vitest: 11 Dateien, 85 Tests.
- `uv run pytest tests/e2e/test_empty_states.py -m e2e -q` -> `5 passed`
  (25,83 s).

Der Browserlauf faehrt das gebaute Frontend gegen einen Uvicorn-Prozess mit
leerer Temp-DB (`FINUE_DEV_MODE=1`, ein Worker). Den "Entwicklungsmodus aus"-
Zweig belegt eine ersetzte `GET /api/app-info`-Antwort per `page.route` (der
Server bleibt im Modus, nur das Frontend wird geprueft). Kein Bankzugriff,
keine echten Daten (D8, N-SEC-02).

Offen: Risiko low, kein separater `verifier`. Kein Push.
