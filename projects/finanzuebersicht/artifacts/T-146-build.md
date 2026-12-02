# T-146 M6 Dialog-Baustein, app-weiter Toast und Konfliktdialog (F-CON-02)

Risiko: low. Arbeitsbaum `m6/develop`. Claim per `python hx.py task-set finanzuebersicht T-146 running`.

## Umfang

Neu:

- `frontend/src/components/ui/Dialog.tsx` - generischer Dialog auf Radix `Dialog`.
  Desktop: zentriertes Panel, Radius 16 (`rounded-card`, F-DES-03), `max-h` mit
  `dvh`. Touch (`pointer: coarse`): `inset-0` + `h-dvh` (bildschirmfuellend),
  `rounded-none`, Kopf mit Titel und Schliessen-Schaltflaeche, scrollender Inhalt
  (`flex-1 overflow-y-auto`) und feste Aktionsleiste unten
  (`env(safe-area-inset-bottom)`, F-MOB-12); Schaltflaechen in voller Breite ueber
  `touch:w-full`. Uebergang `duration-[var(--duration-slow)]`/`ease-standard` und
  `starting:*`; `motion-reduce:transition-none` (F-DES-08). Escape schliesst
  (Radix), Optionen `trigger`/`open`/`onOpenChange`, `footer`; `DialogClose`
  (Radix `Dialog.Close` als `asChild`) schliesst auch ohne gesteuerte `open`.
- `frontend/src/components/ui/ConflictDialog.tsx` - Konfliktdialog mit beiden
  Staenden (F-CON-02). Klartext `CONFLICT_TEXT` = "Wurde zwischenzeitlich auf
  einem anderen Geraet geaendert."; je abweichendem Feld "Ihr Stand" und
  "Aktueller Stand" nebeneinander (`grid-cols-2`, Touch `grid-cols-1`);
  Auswahlen "Meinen Stand uebernehmen" (erneut mit aktueller Version senden) und
  "Aktuellen Stand behalten"; generisch ueber die Feldliste `ConflictField`.
  Reine Funktion `diffFields` (nur abweichende Felder, Reihenfolge erhalten).
- `frontend/src/components/ui/ConflictDialog.test.ts` - Vitest (node, ohne DOM)
  fuer `diffFields` (Auswahl, Reihenfolge, Gleichstand, leere Liste) und den
  Klartext.

Geaendert:

- `frontend/src/app/providers.tsx` - `ToastProvider` app-weit in den
  Wurzel-Providern (Improve-Eintrag T-130); umschliesst das App-Baum innerhalb
  des Themas.
- `frontend/src/routes/DetailPane.tsx` - lokalen `ToastProvider` entfernt
  (der Toast kommt jetzt app-weit); Konflikt-Hinweis unveraendert.
- `frontend/src/routes/DesignPage.tsx` - Abschnitt "Dialoge" mit Dialog-Ausloeser
  (Titel/Beschreibung/Aktionsleiste) und Konfliktdialog (Beispielfelder);
  beide Spalten (Hell/Dunkel) zeigen ihn.
- `tests/e2e/test_design_page.py` - neuer Test
  `test_design_dialoge_und_konfliktdialog` (F-CON-02, F-DES-10): oeffnet den
  Dialog und prueft Titel/Aktionsleiste/Escape; oeffnet den Konfliktdialog und
  prueft Klartext, beide Staende je Feld und beide Auswahlen.

Nicht geaendert (abgegrenzt): `package.json`/Lockfile, `api/types.ts`,
`api/keys.ts`, `scripts/validate.py`, `tests/e2e/conftest.py`, `tests/e2e/m6/`,
`docs/entwicklung.md` (T-142/T-143 parallel im Arbeitsbaum, unangetastet).
Keine M7-Funktion, keine Integration in das Buchungsdetail (folgt in T-157).
Nur Design-Tokens (F-DES-09), Symbole nur Lucide (F-DES-07), keine Fremdanfragen.

## Verifikationsplan (Harness)

1. `python scripts/validate.py frontend`
   → `[OK] frontend: ... lint, typecheck, test, build bestanden` (Exit 0).
   Vorlauf einzeln: `npm run lint` (0), `npm run typecheck` (0),
   `npm run test` = **14 Dateien, 101 Tests** (zuvor 13/96; +1 Datei/+5 Tests),
   `npm run build` = **2355 Module**, Bundle `index-*.js` 512,73 kB
   (bestehende Chunk-Warnung, unveraendert). Evidenz
   `artifacts/T-146-frontend.txt`.
2. `uv run pytest tests/e2e/test_design_checks.py tests/e2e/test_design_page.py -m e2e -q`
   → **7 passed** (37,47-45,86 s). Evidenz `artifacts/T-146-e2e.txt`.

Zusatz (nicht Teil des Plans, Guardrails):
`uv run pytest tests/unit/test_frontend_review_guard.py tests/unit/test_requirement_refs.py -q`
= **5 passed** (F-DES-09 keine px-/Farb-Literale, F-DES-07 nur Lucide, N-SEC-05).

## Befunde / Hinweise

- **Touch-Layout nur ueber Klassen belegt.** Der Plan faehrt Desktop-E2E; die
  bildschirmfuellende Touch-Variante (feste Aktionsleiste, volle Breite,
  sichere Bereiche) nutzt die `touch:`-Variante wie `BottomSheet`/`AdaptiveMenu`
  (T-125-Muster) und wird vom spaeteren Mobil-E2E (T-160) gegen das echte Geraet
  geprueft.
- **Fremdartefakte regeneriert.** `test_design_checks.py` schreibt bei jedem Lauf
  `artifacts/M5-design-light.png`/`-dark.png` neu. Da die Designseite um den
  Abschnitt "Dialoge" gewachsen ist, zeigen die Bilder jetzt auch diesen
  Abschnitt (Git-Status: beide PNG geaendert). Unvermeidbare Folge des
  Plan-Befehls; keine inhaltliche Aenderung an T-133.
- **Arbeitsbaum geteilt.** Im Baum liegen unfertige Aenderungen von T-142
  (`scripts/validate.py`, `tests/e2e/conftest.py`, `tests/e2e/app_factory.py`) und
  T-143 (`backend/finue/{api,services}/search.py`, `docs/api.md`,
  `tests/unit/test_api_contract.py`, `tests/unit/test_search_selection.py`);
  diese wurden nicht angefasst.
- **Kein Commit.** Der Koordinator integriert den gemeinsamen Arbeitsbaum.
