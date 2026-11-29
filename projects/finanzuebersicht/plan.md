# Plan

Einzige Planungsquelle neben Goals, Tasks und `status.md`. Tasks entstehen je Milestone erst beim Start (`planner`).
Spaetere Milestones greifen nicht auf Anforderungen vorheriger Planung vor. Start ab M1 nur auf Anweisung "weiter mit M<n>".

| Milestone | Goal-ID | Abnahme-Stufe | Anforderungs-IDs |
|---|---|---|---|
| M0 Projekt-Harness | G-001 | `validate.py m0` | - |
| M1 Fundament | G-002 | `validate.py m1` (lint, types, unit, smoke) | N-DB-*, N-OPS-01, N-OPS-04..06 |
| M2 Import-Kern und Datei-Import | G-003 | `validate.py m2` (+ roundtrip Import-Teil) | F-DUP-01..04, F-IMP-*, F-EXP-04, F-EXP-07 |
| M3 FinTS-Sync | G-004 | `validate.py m3` (+ integration) | F-SYN-*, F-AUF-04/05/07, F-CON-05, N-SEC-01..03 |
| M4 Service-Schicht, REST-API, Suche, Export | G-005 | `validate.py m4` (+ roundtrip, perf, concurrency) | F-KTO-01..07,10,11, F-BUC-*, F-DUP-05, F-ABS-*, F-SUC-*, F-EXP-*, F-CON-*, N-PERF-01 |
| M5 Frontend-Grundlayout, Design-System | G-006 | `validate.py m5` (+ e2e Desktop und Mobile) | F-DES-*, F-UI-01..07, F-BUC-*, F-AUF-01..03 (bedingt), F-DET-01, F-MOB-01..06, 09, 12, 15 |
| M6 Frontend-Interaktion | G-007 | `validate.py m6` | F-SEL-*, F-DET-02, F-ABS-02..04, F-SUC-*, F-SYN-04, F-SYN-10, F-IMP-01, F-EXP-01..05, F-CON-02..04 |
| M7 Kontenverwaltung, Feinschliff | G-008 | `validate.py m7` (+ e2e Mobile inkl. Gesten) | F-KTO-*, F-DUP-03, F-DUP-05, F-SYN-09, F-AUF-06, F-UI-03, F-UI-08, F-CON-06, F-MOB-07, 08, 10, 11, 13, 14 |
| M8 Backup und Restore | G-009 | `validate.py m8` (+ backup) | F-BAK-*, F-UI-05 (Restore-Einstieg), N-DB-03 |
| M9 MCP-Server | G-010 | `validate.py m9` (+ mcp) | F-MCP-*, N-SEC-06 |
| M10 Sicherheit und Betrieb | G-011 | `validate.py m10` (+ docker, mcp gegen Container, SMB gegen Samba-Container) | N-SEC-*, N-OPS-02..03 |

Inhalt je Milestone: siehe diese Tabelle und `SPEC.md`. Stufen von `validate.py` ab m1 werden im ersten Task des
jeweiligen Milestones implementiert; bis dahin endet die Stufe mit Exit 1 ("Stufe nicht implementiert").

Besonderheiten:
- M3 Task 1: Machbarkeitspruefung F-AUF-07 (Ergebnis in `decisions.md`, SPEC-Aenderung nur mit Owner-Freigabe).
- M3 Abnahme: Mock-Tests gruen und `docs/live-test-fints.md` vorhanden (Owner-Aufgabe in `handoff.md`).
- M10 Abnahme erst bei laufendem Docker Desktop. Docker-Hub-Push als separater Task mit Risiko `high`.
- Playwright-Browser in M5 per `uv run playwright install chromium` installieren.

## M2 Taskplan (G-003, T-044 bis T-059)

Modellrouting: jeder `builder`-Task laeuft mit **DeepSeek V4.1 Flash, Reasoning-Effort max** (owner im Task:
`builder-deepseek`). Tasks mit `risk_level: medium` oder `high` werden zusaetzlich von `verifier` (Claude Sonnet,
unabhaengige Pruefung) nachgeprueft, bevor `hx.py task-done` greift -- Pflicht laut `AGENTS.md`/Harness-Regel
4. In diesem Milestone sind 14 von 16 Tasks `medium` (Dubletten-, Import- und Versionslogik; vgl.
`AGENTS.md`-Risikostufen: Dublettenlogik ist explizit `medium`). Nur T-044 (validate.py-Geruest), T-056
(Vorlagen-CRUD) und T-057 (PayPal-Filter) sind `low` und koennen ohne zweite Pruefung direkt ueber
`hx.py task-done` abgeschlossen werden, sofern der Verifikationsbefehl gruen ist.

Ausfuehrungswellen (Tasks je Welle sind voneinander unabhaengig und koennen auf parallelen `builder`-Sessions
laufen; eine Welle startet erst, wenn alle Abhaengigkeiten der Vorwelle als `done` verifiziert sind):

| Welle | Tasks | Parallelitaet | Abhaengig von | Risiko |
|---|---|---|---|---|
| 1 | T-044 (Stufe m2 in validate.py) | solo | - | low |
| 2 | T-045 (Normalisierung/Fingerprint F-DUP-01), T-048 (CSV-Erkennung F-IMP-02), T-050 (JSON-Schema v1 F-EXP-04) | 3x parallel | T-044 | medium, low, medium |
| 3 | T-046 (Multimengen-Abgleich F-DUP-02), T-049 (Mapping-Engine F-IMP-03) | 2x parallel | T-045 bzw. T-048 | medium, medium |
| 4 | T-047 (Verdachtsdubletten F-DUP-03), T-051 (JSON-Import eigenes Format F-IMP-04), T-052 (Versionskonvertierung F-EXP-07), T-056 (Mapping-Vorlagen F-IMP-05), T-057 (PayPal-Filter F-IMP-08) | bis 5x parallel | T-046 bzw. T-050 bzw. T-049 | medium, medium, medium, low, low |
| 5 | T-053 (Import-Vorschau-Service F-IMP-06) | solo | T-047, T-049, T-051 | medium |
| 6 | T-054 (Import-Durchfuehrung + ImportRun-Protokoll F-IMP-06/F-SYN-07) | solo | T-053 | medium |
| 7 | T-055 (Kennzeichen-Uebernahme F-IMP-07), T-058 (roundtrip-Block Import-Teil) | 2x parallel | T-054 (T-058 zusaetzlich T-051, T-052) | medium, low |
| 8 | T-059 (M2 Abnahme) | solo | alle T-044..T-058 | medium |

Hinweise:
- T-049 ist bewusst nach T-048 statt nach T-045 gereiht (gleiche Datei-/Themenfamilie CSV, weniger Merge-Risiko bei
  paralleler Bearbeitung durch verschiedene Builder-Sessions als Querverdrahtung zur Dubletten-Kette).
- T-053 buendelt drei Vorketten (Dubletten F-DUP-03, Mapping F-IMP-03, JSON-Import F-IMP-04) und ist deshalb ein
  harter Synchronisationspunkt vor der schreibenden Import-Logik (T-054) -- hier lohnt sich keine weitere
  Parallelisierung, da alle drei Ergebnisse in einer Funktion zusammenlaufen.
- Owner-Eingabe weiterhin offen (siehe `handoff.md`): echte CSV-Beispieldateien N26/Easybank/PayPal. T-056/T-057
  bauen deshalb nach SPEC Abschnitt 3 "nach bestem Wissen, unbelegt" und sind bei Eintreffen der Dateien in M4 oder
  per Nachtrag zu korrigieren (keine Blockade, siehe `AGENTS.md`-Edge-Case-Regel).
- `scripts/validate.py` STAGE_M2 schliesst den `roundtrip`-Block (Import-Teil) nach T-058 aktiv mit ein, da
  `plan.md`-Abnahmestufe fuer M2 explizit "`validate.py m2` (+ roundtrip Import-Teil)" verlangt.

## M3 Taskplan (G-004, T-060 bis T-083)

M3 startet mit der Machbarkeitspruefung F-AUF-07. Der Ausgang ist ein Gate:
Bei positivem Ergebnis werden T-075 und T-079 ausgefuehrt; bei negativem Ergebnis wird nur T-077 nach
Owner-Freigabe fuer die SPEC-Zurueckstellung ausgefuehrt. Der nicht gewaehlte Zweig wird ueber `hx.py task-set`
als `cancelled` beendet und nicht als technische Blockade behandelt.

| Welle | Tasks | Abhaengigkeiten | Risiko |
|---|---|---|---|
| 1 | T-060 Machbarkeit F-AUF-07 und Abhaengigkeiten | - | medium |
| 2 | T-061 validate-m3, T-062 PIN-Fernet, T-063 Modelle/Migration 0002, T-064 Job-Registry/Sperre, T-065 FinTS-Typen | T-060 | low, medium, medium, medium, low |
| 3 | T-066 Fehler-Mapping, T-067 Fake-Client, T-068 camt/MT940, T-069 Vormerkungen, T-070 Retry | T-063/T-065 bzw. T-060 | medium, low, medium, medium, medium |
| 4 | T-071 Bankzugang, T-072 Read-only-Guard, T-073 FinTS-Adapter, T-074 Sync-Persistenz | jeweilige Welle 2/3 | medium, low, medium, medium |
| 5 | T-075 Auftragsabruf bei positivem Gate, T-076 Sync-Orchestrierung, T-077 SPEC-Zurueckstellung bei negativem Gate | Gate/Abhaengigkeiten | medium, medium, high |
| 6 | T-078 TAN-Pause/Resume | T-076 | medium |
| 7 | T-079 Auftragsbestand bei positivem Gate, T-080 Geheimnis-Leckagetests, T-081 Sync-Integration, T-082 Live-Test-Doku | T-075/T-078 bzw. T-078 | medium, medium, medium, low |
| 8 | T-083 M3-Abnahme und Aufraeumen | gewaehlter Gate-Zweig sowie T-060..T-074, T-076, T-078, T-080..T-082 | medium |

Alle Builder-Tasks laufen mit DeepSeek V4.1 Flash, Effort max. Alle medium/high Tasks erhalten vor `task-done`
eine unabhaengige Verifier-Pruefung mit Claude Sonnet 5.5, Effort medium. Low-Risk-Tasks koennen nach ihrem
Verifikationsbefehl direkt abgeschlossen werden. FinTS bleibt lesend; Tests verwenden ausschliesslich Fake-Clients
und Mocks, echte Bankzugriffe und Secrets sind ausgeschlossen. T-077 ist high risk und braucht `task-approve`.

## M4 Taskplan (G-005, T-084 bis T-107)

DEV-Branch `m4/develop`. Abnahme: `validate.py m4` = m0..m3 plus `roundtrip` (erweitert), `perf`, `concurrency` und
API-E2E (`pytest -m api_e2e`). Browser-E2E folgt mit der UI in M5; M4 weist die Ende-zu-Ende-Fachlogik ueber ein
zusammenhaengendes Szenario gegen einen echten Uvicorn-Prozess nach (T-106).

Befunde aus der Planung, die Tasks ausloesen:
- `transaction.search_text` wird bisher nur von `demo.py` befuellt; Import und Sync lassen die Spalte leer (T-087).
- Herkunft der Kennzeichen (F-ABS-01) hat keine Spalte, der JSON-Export ist dadurch nicht verlustfrei (T-085).
- Bank hat weder Icon (F-KTO-10) noch Versionsspalte (F-CON-02); Exportprofile (F-EXP-03) fehlen im Schema (T-085).
- `SyncService` haelt die DB-Session waehrend der TAN-Pause offen (Improve-Queue, T-099).
- Es gibt keine Anmeldung; N-SEC-04 gehoert zu M10. T-086 legt eine Auth-Naht `require_user` an allen
  `/api`-Routen an, in M4 ohne Pruefung (Entscheidung in `decisions.md`).
- REST fuer Import, Vorlagen, Sync und Auftraege (Services aus M2/M3) entsteht in M4 (T-099, T-100), weil M5/M6
  reine Frontend-Milestones sind.

| Welle | Tasks | Abhaengig von | Risiko |
|---|---|---|---|
| 1 | T-084 validate m4, Formatcheck, Roundtrip-Skript auslagern | - | low |
| 2 | T-085 Migration 0003, T-086 API-Grundgeruest | T-084 | medium, medium |
| 3 | T-087 Suchspalte + Backfill 0004, T-088 Konten/Gruppen, T-099 Sync-REST + Session-Fix, T-102 Sitzungen | T-085 bzw. T-086 | medium, medium, medium, low |
| 4a | T-092 Suche, T-094 Kennzeichen/Notiz/Batch, T-095 Abstimmungsuebersicht, T-100 Import-/Vorlagen-/Auftraege-REST | Welle 3 | medium |
| 4b | T-089 Konto loeschen, T-090 Banken + Icons, T-091 FinTS-Assistent, T-101 SSE | Welle 3 | medium |
| 5 | T-093 Buchungsliste, T-096 Dubletten-Aufloesung, T-097 Export JSON/MD, T-104 Concurrency-Block | T-092 bzw. T-094 bzw. T-101 | medium |
| 6 | T-098 CSV-Export + Profile, T-103 Perf-Block | T-097 bzw. T-093 | medium |
| 7 | T-105 Roundtrip-Block erweitert, T-106 API-E2E-Szenario | Welle 4-6 | medium |
| 8 | T-107 M4-Abnahme und Aufraeumen | alle T-084..T-106 | medium |

Hinweise:
- Wellen 4a und 4b sind voneinander unabhaengig; die Teilung begrenzt nur die Zahl paralleler Builder auf vier.
- `scripts/validate.py` aendern T-084, T-103, T-104, T-105 und T-106; Eintraege in `STAGE_M4` nacheinander committen.
- T-086 legt `tests/unit/test_api_contract.py` als Guardrail an: jede aendernde Route braucht einen Eintrag
  (Version, Setz-Semantik, Anlage oder Aktion), jede Listenroute ein `limit`. Jeder Folgetask erweitert die Tabelle.
- Service-Funktionen fuer Kennzeichen, Notiz, Abstimmung und Suche nehmen `origin` bzw. Grenzen als Parameter,
  damit M9 (MCP) dieselbe Schicht nutzt (D10), ohne MCP vorwegzunehmen.
- Nicht in M4: Fehler-Mapping-Pflege (F-SYN-09, M7), Icon-Web-Abruf (F-KTO-08, M7), Badge ungepruefter Buchungen
  (F-KTO-09, M7), Anmeldung (N-SEC-04, M10).
- Owner-Eingabe offen: Finanzblick-CSV-Beispiel fuer das Standard-Exportprofil (T-098 baut bis dahin unbelegt).
- Routing wie M3: Builder DeepSeek V4.1 Flash (Effort max), Verifier Claude Sonnet 5.5 (Effort medium) fuer alle
  medium-Tasks; T-084 und T-102 sind low und schliessen nach gruenem Verifikationsbefehl ab.

## M4-Entlastung (Planer, 2026-11-26)

Ziel: Builder (DeepSeek Flash) entlasten, ohne laufende Tasks T-085/T-086 oder Implementierungsdateien anzufassen.
Die CLI kann `depends_on` bestehender Tasks nicht aendern. Darum bleiben T-094, T-099 und T-106 als **Abschlusstasks**
(Status `blocked`, damit sie nicht geclaimt werden; alle Abhaengigen T-091/096/101/104/105/107 bleiben korrekt verdrahtet).
Neue Etappentasks tragen die Umsetzung.

| Abschlusstask | Etappen (Reihenfolge, Abhaengigkeiten) | Risiko | Verifier |
|---|---|---|---|
| T-094 | T-108 (Kern, checked/reconciled, Detail; dep T-086,T-087) -> T-109 (Notiz, externe Referenz) -> T-110 (Batch, Regression F-ABS-06) | je medium | je Etappe fokussiert auf Etappen-DoD |
| T-099 | T-111 (Session-Freigabe an der TAN-Pause; dep T-086) -> T-112 (REST, Runner, Waechter, Protokoll, Events) | je medium | je Etappe fokussiert; Leckage-Scan in T-112 |
| T-106 | T-113 (Rahmen + Szenario A; dep T-088,T-090,T-093,T-095,T-100,T-101,T-110) -> T-115 (Szenario B; dep T-113,T-089,T-091,T-096,T-098,T-102,T-112) | je low (nur Testcode) | nur auf Anforderung; Abschluss-Review bei T-106 |

T-114 ist eine versehentlich angelegte Platzhalter-Task (cancelled), ersetzt durch T-115.

Freigabeverfahren Abschlusstask (Lead): sind alle Etappen `done`, `python hx.py task-set finanzuebersicht <T> pending`, dann
claimen. Der Abschlusstask baut nichts neu: er fuehrt seinen unveraenderten Verifikationsplan aus (Gesamttests, ruff, mypy),
bei T-106 ergaenzt er `scripts/validate.py` (Check api-e2e in STAGE_M4, drei gruene Laeufe hintereinander, unter 3 Minuten).
Verifier des Abschlusstasks prueft nur Integration und Querschnitt (Checkliste AGENTS.md), nicht erneut die Etappendiffs.
Der urspruengliche DoD-Text der Abschlusstasks ist die Summe der Etappen-DoDs und gilt fuer die Abnahme weiter.
Solange ein Abschlusstask `blocked` bleibt, wartet T-107 korrekt; T-091, T-101, T-104 warten auf T-099 (Abschluss),
T-096, T-104, T-105 auf T-094 (Abschluss).

Beobachtung ohne Teilung (nicht angelegt):
- T-097 (Export JSON/Markdown): Beobachtung. Teilung nur, wenn Versuch 1 fehlschlaegt oder der Builder den Kontext
  sprengt. Vorbereiteter Schnitt: (a) JSON-Export + Schema-Validierung + Dateiname, (b) Markdown + POST /api/export.
- T-098 (CSV-Export, Profile, Vorlage): Beobachtung. Vorbereiteter Schnitt: (a) CSV-Optionen, Kodierungen,
  Formel-Injection-Entscheidung, (b) Profile-CRUD, Standardprofil, Importvorlage, Roundtrip-Test.
  Bei Teilung gilt dasselbe Muster (Original wird Abschlusstask, Freigabe durch den Lead), weil T-098/T-105 verdrahtet bleiben.
- Gemeinsames Risiko beider: Datei `services/export.py` wird von T-097 und T-098 nacheinander geaendert (kein Parallelbetrieb).

Parallelitaet nach der Zerlegung: T-111 startet schon nach T-086 und laeuft parallel zu T-108; T-108 braucht T-087.
`scripts/validate.py` aendern weiterhin nur T-084, T-103, T-104, T-105 und T-106 (nicht die Etappen T-113/T-115).

## M5 Taskplan (G-006, T-116 bis T-141)

DEV-Branch `m5/develop`. Abnahme: `validate.py m5` = m0..m4 plus Block `frontend` (ESLint, `tsc --noEmit`, Vitest,
`vite build`) und Block `e2e` (pytest-playwright, Chromium, Desktop 1440x900 und Mobile 390x844 mit Touch).
Abnahmeplan von Anfang an in Bloecke zerlegt (jeder Befehl < 300 s, Improve-Queue M4).

Befunde aus der Planung, die Tasks ausloesen:
- `frontend/` existiert noch nicht; `docs/design.md` fehlt (F-DES-09). M5 baut beides von null (T-116, T-120).
- Kein Entwicklungsmodus-Schalter: F-UI-05 ("Demo-Daten laden") und F-DES-10 (`/design`) brauchen ihn. Demo-Daten
  gibt es nur als CLI (`python -m finue demo`), nicht als Route (T-117).
- FastAPI liefert `frontend/dist` noch nicht aus (D6 Produktion, Grundlage der Browser-E2E) (T-119).
- `GET /api/accounts/{id}/standing-orders` liefert keine Vorschau "naechste 30/60/90 Tage" mit Summe und erwartetem
  Saldo (F-AUF-01). Die Berechnung gehoert in die Service-Schicht (M9 nutzt sie, D10) (T-118).

Abgrenzung zu M6/M7 (nichts davon in M5 bauen, auch keine toten Schaltflaechen):
- M6: Suchfeld, Zeitraum-/Sortier-/Abstimmungsfilter, Auswahlleiste mit Summe und Batch, Sync-Symbol und TAN-Dialog,
  Import-/Export-Dialoge, Konfliktdialog mit beiden Staenden (F-CON-02). In M5 meldet ein 409 nur "Wurde
  zwischenzeitlich geaendert" und laedt den Datensatz neu.
- M7: Kontenpflege, Anlage-Assistenten, Dubletten-UI, Wisch-Aktionen, Auswahlmodus per Langdruck, Herunterziehen,
  Web-App-Manifest. Die drei Startseiten-Aktionen (F-UI-05) fuehren in M5 auf eigene Routen mit Hinweis "folgt"
  (FinTS M7, Offline-Konto M7, Restore M8); "Demo-Daten laden" funktioniert im Entwicklungsmodus.
- Checkbox je Zeile (F-BUC-04) wird gerendert und haelt lokalen Auswahlzustand; Auswahlleiste und Summe folgen in M6.

Entscheidungen fuer `decisions.md` (traegt der jeweilige Task ein):
- D6-Ergaenzung (T-116): React Router (Library-Modus) fuer Verlaufseintraege je Navigationsschritt (F-MOB-05),
  `@tanstack/react-virtual` fuer F-BUC-06, Vitest fuer reine TS-Funktionen (Formatierung, Zuordnung von Ereignissen),
  `axe-core` als npm-Paket fuer F-DES-11 (Einspielen aus `node_modules`, keine fremde Anfrage). **Alle npm-Abhaengigkeiten
  installiert nur T-116**; Folgetasks aendern `package.json`/Lockfile nicht (Merge-Schutz).
- Zeitraum der Auftrags-Vorschau (30/60/90) ist eine Anzeige-Einstellung im Browser (`localStorage`), wie das Theme.
- Entwicklungsmodus ueber Einstellung `dev_mode` (Standard aus); Frontend fragt ihn ueber `GET /api/app-info` ab,
  nicht ueber `import.meta.env`, weil die E2E-Tests den Produktionsbuild gegen einen Server im Entwicklungsmodus fahren.

| Welle | Tasks | Abhaengig von | Risiko |
|---|---|---|---|
| 1 | T-116 Frontend-Geruest + Block `frontend`, T-117 Dev-Modus/App-Info/Demo-Route, T-141 volle IBAN in der Kontenliste | - | low, medium, low |
| 2 | T-119 SPA-Auslieferung `frontend/dist`, T-120 Design-Tokens + `docs/design.md`, T-121 API-Client + Formatierung | T-117 bzw. T-116 | medium, low, low |
| 3 | T-122 Playwright-Infrastruktur + Stufe m5, T-123 Basiskomponenten I, T-124 App-Shell + Routing + Theme | T-116/T-119 bzw. T-120/T-121 | low, low, low |
| 4 | T-125 Basiskomponenten II (Bottom-Sheet, adaptives Menue), T-118 Auftrags-Vorschau (Backend), T-127 Kontenliste | T-120 bzw. - bzw. T-123/T-124 (+ Gate T-141) | low, medium, low |
| 5 | T-126 SSE-Anbindung, T-129 Buchungsliste I, T-130 Detailbereich | T-121/T-124 bzw. Welle 3-4 | medium, low, medium |
| 6 | T-128 Seite `/design`, T-131 Nachladen + virtuelles Scrollen, T-132 Marker-Umschalten in der Zeile | T-117/T-123..T-125 bzw. T-129 bzw. T-129/T-130 (+ Gate T-126) | low, low, medium |
| 7 | T-134 Gruppenansicht, T-135 Auftragsbereich, T-136 Leerzustaende | T-127/T-129 bzw. T-118/T-129/T-130 bzw. T-117/T-127/T-129 | low, low, low |
| 8 | T-133 Design-Pruefungen F-DES-11, T-137 Touch-Navigation (Stapel, Randwisch, sichere Bereiche), T-138 E2E Desktop Fachablauf | T-122/T-128 bzw. T-125/T-129/T-130 bzw. Welle 5-7 | low, low, medium |
| 9 | T-139 E2E Mobile (F-MOB-15) | T-122, T-136, T-137 | medium |
| 10 | T-140 M5-Abnahme und Aufraeumen | alle T-116..T-139 (+ Gate T-141) | medium |

Umsortierung 2026-11-29 (T-141 dazu): T-118 wird erst von T-135 (Welle 7) gebraucht und rueckt von Welle 1 nach 4;
T-126 rueckt nach 5 (vor T-132, dessen E2E-Test SSE nutzt), T-128 nach 6, T-133 nach 8. Die Task-IDs bleiben gleich.

Hinweise:
- Hoechstens drei Builder je Welle, **jeder in einem eigenen Worktree** (Lehre aus M4: geteilter Index, Fehlclaims).
  Claim gezielt per `task-set <T> running`, nicht per `task-claim`.
- Schnitt nach Dateien: Shell (T-124) legt die Bereichsdateien `frontend/src/routes/AccountsPane.tsx`,
  `TransactionsPane.tsx`, `DetailPane.tsx` und `DesignPage.tsx` als Platzhalter an; Folgetasks ersetzen jeweils
  genau ihre Datei. T-129 legt leere Einschubkomponenten `features/orders/OrdersSection.tsx`,
  `features/empty/EmptyTransactions.tsx` an, T-130 `features/orders/OrderDetail.tsx`; T-135/T-136 fuellen sie.
  Keine gemeinsamen Sammel-Exportdateien (`index.ts`) in `components/`.
- Geteilte Dateien mit Merge-Risiko: `docs/api.md`, `decisions.md`, `tests/unit/test_api_contract.py` (T-117, T-118, T-119, T-141)
  und `scripts/validate.py` (nur T-116 und T-122, nacheinander). Nur hunkweise stagen.
- Verifikation der Frontend-Tasks: `python scripts/validate.py frontend` plus ggf. eigener E2E-Test
  (`uv run pytest tests/e2e/<datei> -m e2e -q`). Jeder Frontend-Task mit UI legt mindestens einen E2E-Test an, sobald
  T-122 vorliegt; Requirement-IDs stehen im Testnamen oder Docstring.
- Routing wie M4: Builder DeepSeek V4.1 Flash (Effort max), Verifier Claude Sonnet 5.5 (Effort medium) fuer alle
  medium-Tasks; low-Tasks schliessen nach gruenem Verifikationsplan ab.
- **Wellen-Gates (nicht in `depends_on`, hx kann Abhaengigkeiten nachtraeglich nicht aendern):**
  - T-122: T-126 bis T-136 schreiben E2E-Tests und brauchen die Playwright-Infrastruktur. Welle 4 startet erst,
    wenn T-122 `done` ist. T-126 prueft SSE per Vitest; der UI-Nachweis liegt in T-132 und T-138.
  - T-126 vor T-132: Der E2E-Test von T-132 prueft die Aktualisierung im zweiten Browserkontext ueber SSE.
  - T-141 vor T-127 und T-140: Die Kontenliste zeigt die volle IBAN.
- **F-KTO-01 (Owner-Freigabe 2026-11-29):** Die UI zeigt die IBAN unmaskiert. `GET /api/accounts` lieferte bisher nur
  `iban_masked`; T-141 ergaenzt das Feld `iban`. **T-127 zeigt `iban` vollstaendig (formatiert in Vierergruppen)**.
  Das gilt abweichend vom DoD-Wortlaut "maskierte IBAN" in T-127; die Task-Datei bleibt unveraendert.
- Offene Owner-Eingaben (keine Blockade): Bank-Icons als Dateien (bis dahin Initialen-Avatar nach F-KTO-08 (3)).

## M6 Taskplan (G-007, T-142 bis T-161)

DEV-Branch `m6/develop`. Abnahme: `validate.py m6` = m0..m5 plus Block `e2e-m6` (Browser-E2E unter `tests/e2e/m6/`).
Der M5-Block `e2e` (177 s) bleibt unveraendert und sammelt `tests/e2e/m6` nicht mit, damit jeder Befehl < 300 s bleibt.
Abnahmeplan in Bloecken (m3, roundtrip, perf, concurrency, api-e2e, frontend, e2e, e2e-m6).

Befunde aus der Planung, die Tasks ausloesen:
- "Alle" (F-SEL-01) bezieht sich auf die ganze gefilterte Liste; die Liste ist paginiert und virtuell. Es fehlt eine Route,
  die alle Treffer als IDs mit Version und Betrag liefert (T-143, begrenzt auf `api_max_batch_size`, mit `truncated`).
- Die UI kann den PIN-Bedarf je Bankzugang nicht erkennen: Kontenliste ohne `store_pin`, keine lesende Liste der
  Bankzugaenge (Improve-Eintrag T-112). T-144 liefert sie und prueft die Sync-Ereignis-Nutzlast (`job_id`).
- Die UI-E2E-Fixture kennt kein Fake-FinTS und keinen Server ohne dev_mode (Improve-Eintraege T-122/T-130). T-142.
- App-weiter Toast fehlt (Improve-Eintrag T-130); Konfliktdialog mit beiden Staenden fehlt (F-CON-02). T-146.

Abgrenzung zu M7 (nichts davon in M6, auch keine toten Schaltflaechen): Kontenpflege und Kontomenue, Anlage-Assistenten,
Dubletten-Aufloesung (Verdachtsdubletten im Import nur als Hinweis), Wisch-Aktionen, Langdruck-Auswahlmodus,
Herunterziehen, Fehler-Mapping-Pflege (F-SYN-09), Badge ungepruefter Buchungen, Statusseite.
F-SYN-01/02/05/08 und F-IMP-02..07 stehen nicht in der M6-Zeile der Tabelle, sind aber die UI-Teile von F-SYN-04 bzw.
F-IMP-01 und werden deshalb hier gebaut.

Entscheidungen fuer `decisions.md` (traegt der jeweilige Task ein):
- T-145: Filter- und Ansichtszustand liegt in der URL (Verlauf, Neuladen, Export der aktuellen Ansicht nach F-EXP-02).
  Suchbegriff oder abweichende Sortierung zeigt eine flache Trefferliste (`/api/search`), sonst bleibt die Tagesliste
  mit Filtern (Listen-API kennt keine Sortierung). Alle Konten unter `/suche`.
- T-154: `note_set` im Batch sendet immer die Versionen der Auswahl (F-CON-02); checked/reconciled ohne Version
  (Setz-Semantik, F-CON-01). Klaert Improve-Eintrag T-110.
- T-151/T-153: PIN und TAN nur im Komponenten-Speicher bis zum Absenden, nie in URL, localStorage oder Query-Cache.

| Welle | Tasks | Abhaengig von | Risiko |
|---|---|---|---|
| 1 | T-142 E2E-Infrastruktur (Block e2e-m6, Fake-FinTS, dev_mode-Schalter), T-143 Auswahl-Aufloesung (Backend), T-144 Bankzugaenge lesend + Ereignis-Nutzlast (Backend) | - | low, medium, medium |
| 2 | T-145 URL-Ansichtszustand, alle M6-Typen, Einschubdateien, T-146 Dialog, app-weiter Toast, Konfliktdialog | T-143/T-144 bzw. - | low, low |
| 3 | T-147 Listen-Toolbar (Suche, Zeitraum, Zusatzfilter), T-148 Suchtreffer (Sortierung, Bereich, Summe), T-149 Abstimmungskopf | T-142/T-145 | low, low, low |
| 4 | T-150 Auswahl-Kern + Auswahlleiste, T-151 Sync-Anstoss + PIN + Jobstatus, T-152 Export-Dialog | T-143/T-148 bzw. T-144/T-146 bzw. T-146/T-147 | low, medium, low |
| 5 | T-153 TAN-Dialog alle Sitzungen, T-154 Auswahl-Detail + Batch, T-155 Import-Assistent I (Datei, Erkennung) | T-151 bzw. T-150/T-152 bzw. T-146/T-147 | medium, medium, low |
| 6 | T-156 Import-Assistent II (Zuordnung, Vorlagen), T-157 Externe Referenz + Konfliktdialog im Detail | T-155 bzw. T-146 | low, medium |
| 7 | T-158 Import-Assistent III (Vorschau, Wiederherstellung, Import, Protokoll) | T-156 | low |
| 8 | T-159 E2E Desktop Fachablauf, T-160 E2E Mobile | Welle 3-7 | medium, medium |
| 9 | T-161 M6-Abnahme und Aufraeumen | alle T-142..T-160 | medium |

Hinweise:
- Hoechstens drei Builder je Welle, jeder in einem eigenen Worktree; Claim gezielt per `task-set <T> running`.
- E2E-Tasks fuehren T-142 in `depends_on` (Lehre aus M5: Wellen-Gate ausserhalb von `depends_on` vermeiden).
- Schnitt nach Dateien: T-145 legt `features/toolbar/ListToolbar.tsx` und `features/search/SearchResults.tsx` als
  Einschub an und aendert als einziger `api/types.ts`/`api/keys.ts`. Menue-Eintraege der Toolbar steckt die Registry
  `features/toolbar/menuEntries.ts` zusammen; T-151 (Sync), T-152 (Export) und T-155 (Import) ergaenzen je eine Zeile
  (T-151 und T-152 in derselben Welle: hunkweise stagen). T-155 legt `StepMapping.tsx`/`StepPreview.tsx` als Einschub an.
- `features/empty/EmptyTransactions.tsx` aendern T-151 (Welle 4) und T-155 (Welle 5) nacheinander;
  `routes/DetailPane.tsx` aendern T-146 (Welle 2) und T-154 (Welle 5); `app/providers.tsx` T-146 und T-153.
- Integrationspruefung je Welle: nach jeder Welle `validate.py frontend`, `e2e` und `e2e-m6` gegen den integrierten Stand
  (Lehre M5: Nahtfehler wie GroupCard/axe erst bei der Abnahme).
- Welle 6/7 sind schmal, weil der Import-Assistent eine Kette ist; T-157 laeuft dort parallel.
- Routing wie M5: Builder DeepSeek V4.1 Flash (Effort max), Verifier Claude Sonnet 5.5 (Effort medium) fuer alle
  medium-Tasks; low-Tasks schliessen nach gruenem Verifikationsplan ab.
- Offene Owner-Eingaben (keine Blockade): Finanzblick-CSV-Beispiel (Standard-Exportprofil bleibt unbelegt).
