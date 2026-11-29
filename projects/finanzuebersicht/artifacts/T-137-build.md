# T-137 Touch-Navigation (M5, F-MOB-05, F-MOB-12) - Baunachweis

Risiko low. Claim gezielt per `python hx.py task-set finanzuebersicht T-137 running`.

## Umfang

Navigation der Einspaltenansicht als Stapel gemaess F-MOB-05 (Konten -> Buchungen
-> Details, Slide-Uebergang, Wischen vom linken Rand, Zurueck-Schaltflaeche,
eigener Verlaufseintrag je Schritt) und sichere Bereiche gemaess F-MOB-12
(`env(safe-area-inset-*)` fuer Kopf und Leisten, Abstand am Listenende). Basis:
T-125 (Basiskomponenten II, `useIsTouch`, Wischschwellen), T-129 (Buchungsliste),
T-130 (Detailbereich), T-122 (Playwright-Infrastruktur). Keine M7-Wischaktionen,
kein Auswahlmodus - nur Navigation.

Neu/geaendert (nur eigener Scope):

- `frontend/src/app/StackNavigator.tsx` (neu): Stapel-Container der drei
  Bereiche. Unter 768 px (`max-width: 767px`) traegt der Container einen an den
  Verlaufseintrag (`location.key`) gebundenen Schluessel, sodass jeder Schritt
  neu einfahert; die Richtung stammt aus dem Navigationstyp (`stackDirection`:
  `POP` -> `back` = von links, `PUSH`/`REPLACE` -> `forward` = von rechts). Der
  erste Verlaufseintrag wird nicht animiert. Der Uebergang nutzt
  `@starting-style` (`starting:translate-x-full` / `starting:-translate-x-full`)
  ueber `--duration-slow` (250 ms) und `--ease-standard`; `motion-reduce`
  schaltet ihn ab (F-DES-08). Ab 768 px bleibt die Spaltenhuelle unveraendert
  (Tablets behalten ihre Touch-Groessen ueber die Variante `touch:`, F-MOB-01).
  Die Randwisch-Erkennung ist als reine Funktion gekapselt
  (`isInEdgeZone`, `shouldNavigateBack`, Startzone 24 px, Schwelle 48 px) und
  loest bei einer Wisch-Geste vom Typ `touch` `history.back()` aus
  (`navigate(-1)`), aber nur einspaltig.
- `frontend/src/app/router.tsx`: `<StackNavigator>` umschliesst die drei
  Bereiche. Der Kopf traegt die sicheren Bereiche oben und an den Seiten
  (`pt-[calc(var(--spacing)*2+env(safe-area-inset-top))]`, analog links/rechts,
  F-MOB-12). Die Zurueck-Schaltflaeche oben links (`data-testid="stack-back"`)
  geht jetzt im Verlauf zurueck (`navigate(-1)`, wenn ein voriger Eintrag
  existiert) und faellt bei direktem Einstieg ohne Verlauf auf den Elternbereich
  zurueck.
- `frontend/src/features/transactions/TransactionList.tsx`: Der Scrollbereich
  traegt am Listenende Abstand fuer die sichere Unterkante
  (`pb-[calc(var(--spacing)*6+env(safe-area-inset-bottom))]`), damit die letzte
  Buchung nicht unter dem Home-Indikator verschwindet (F-MOB-12).
- `frontend/src/app/StackNavigator.test.ts` (neu): Vitest der reinen
  Randwisch-Erkennung (Zone, Schwelle, Bewegung nach links, abweichende Werte)
  und der Richtungszuordnung (`stackDirection`). Requirement-IDs F-MOB-05 in den
  Beschreibungen.
- `tests/e2e/test_touch_navigation.py` (neu): sechs Browser-Tests im
  Mobil-Viewport (390 x 844, `has_touch`, `is_mobile`) mit Demo-Bestand -
  eigene Verlaufseintraege (Konten -> Buchungen -> Details, Browser-Zurueck),
  Zurueck-Schaltflaeche oben links, Einspalten-Stapel mit Vorwaerts-Slide,
  Wisch vom linken Rand loest Zurueck aus, Wisch ausserhalb der Startzone loest
  nicht aus, sichere Bereiche an Kopf und Listenende. Requirement-IDs
  F-MOB-05/F-MOB-12 in den Docstrings.

Nur Design-Tokens (F-DES-09), Symbole aus Lucide (F-DES-07), `package.json`/
Lockfile unveraendert, keine `index.ts`-Sammeldateien.

## Verifikation

Plan (Exit 0):

- `python scripts/validate.py frontend` -> `[OK] ... lint, typecheck, test,
  build bestanden`. Vitest: 12 Dateien, 91 Tests (vorher 11/85; +1 Datei, +6
  Tests).

Ergaenzende Belege (nicht im Task-Plan, zur Regressionssicherheit):

- `uv run pytest tests/e2e/test_touch_navigation.py -m e2e -q` -> `6 passed`
  (26,01 s).
- `uv run pytest tests/e2e/test_smoke_ui.py tests/e2e/test_transactions_pane.py
  tests/e2e/test_detail_pane.py -m e2e -q` -> `15 passed` (58,13 s).
- `python scripts/validate.py e2e` -> `44 gesammelt; 44 passed` (159,97 s),
  keine Regression durch Kopf-/Shell-Aenderung.

Hinweise: Die Randwisch-Geste wird im Browser-Test als Zeigerereignis vom Typ
`touch` synthetisch ausgeloest (Playwright kennt keine eigene Wisch-Geste); der
Waechter der `mobile_page`-Fixture prueft fremde Anfragen und Konsolenfehler.
Kein Bankzugriff, keine echten Daten (D8, N-SEC-02). Die Richtung `back` wird
im UI-Test nicht erzwungen, weil der zurueckliegende Eintrag im Test der erste
ist; die Zuordnung `POP` -> `back` ist als reine Funktion (`stackDirection`)
per Vitest belegt.

Offen: Risiko low, kein separater `verifier`. Kein Push.
