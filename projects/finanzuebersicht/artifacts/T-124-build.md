# T-124 Build: App-Shell, Routing, responsives Spaltenlayout und Theme-Umschalter

Milestone M5, Goal G-006, Risiko low. Anforderungen: F-UI-01 (Layout),
F-UI-02 (Theme), F-UI-03 (responsiv 3/2/1 Spalten), F-UI-04 (deutsch, keine
fremden Anfragen). Grundlage: T-120 (Tokens) und T-121 (API-Client,
Formatierung). Kein M6/M7-Funktionsumfang.

## Umsetzung

### Shell und Routing (`frontend/src/app/`)

- `App.tsx`: Wurzel - `Providers` (Query-Client, Theme) um `BrowserRouter` um
  `AppRoutes`. React Router im Library-Modus (D6), jeder Navigationsschritt ist
  ein eigener Verlaufseintrag (Grundlage F-MOB-05, Ausbau T-137).
- `router.tsx`: alle DoD-Routen `/`, `/konten/:accountId`,
  `/konten/:accountId/buchung/:transactionId`, `/gruppen/:groupId`,
  `/gruppen/:groupId/buchung/:transactionId`, `/design`,
  `/einrichten/fints`, `/einrichten/offline`, `/wiederherstellen`; dazu ein
  Catch-all `*` -> `/`. Jede Shell-Route zeigt dieselbe dreispaltige Huelle; der
  aktive Bereich ergibt sich aus den Routenparametern.
- `providers.tsx`: `QueryClientProvider` (geteilte Instanz aus
  `api/queryClient.ts`), `ThemeProvider`, `ThemeSwitcher`, `Providers`. Die
  reine Aufloesung `resolveTheme(preference, systemPrefersDark)` und
  `isThemePreference` liegen hier und werden ohne DOM getestet.

### Responsives Spaltenlayout (F-UI-03)

Drei Bereiche in einer Flex-Zeile, Sichtbarkeit ueber Tailwind-Breakpoints
(md = 768 px, xl = 1280 px) und Tokens:

- `>= 1280 px` (xl): drei Spalten - Konten (feste Breite), Buchungen (flexibel),
  Details (feste dritte Spalte, `xl:static xl:w-96 xl:border-l`).
- `768-1279 px` (md): zwei Spalten (Konten | Buchungen); Details als von rechts
  einfahrende Seitenleiste (`absolute ... md:max-w-sm shadow-card`), per
  Schaltflaeche in der Kopfleiste ein-/ausblendbar und beim Wechsel auf eine
  Buchung automatisch offen.
- `< 768 px`: eine Spalte je Route; nur der aktive Bereich ist sichtbar.

Zurueck-Schaltflaeche oben links in der Kopfleiste, nur in der
Einspaltenansicht (`md:hidden`) und nur wenn es eine Elternroute gibt
(Buchung -> Liste, Liste -> Kontenliste); Ziel ist die jeweilige Elternroute
(F-UI-03, F-MOB-05).

### Theme (F-UI-02)

Standard `system` (folgt der Systemeinstellung), Umschalter Hell/Dunkel/System
mit sichtbarer Beschriftung (`aria-pressed`), Wahl in `localStorage`
(`finue.theme`), Anwendung als Klasse `.dark` auf `<html>` (Wirkung ueber
`tokens.css`). Ein Inline-Skript in `index.html` setzt die Klasse vor dem ersten
Bild (kein Aufblitzen). Touch-Ziele des Umschalters und der Zurueck-
Schaltflaeche: `touch:min-h-12 touch:min-w-12` (F-MOB-02).

### Bereichs-Platzhalter (Inhalte folgen in T-127/T-129/T-130/T-128)

`frontend/src/routes/AccountsPane.tsx`, `TransactionsPane.tsx`,
`DetailPane.tsx`, `DesignPage.tsx`, `SetupPlaceholder.tsx`: je ein Skeleton in
Form der spaeteren Inhalte (F-DES-08), ausschliesslich Tokens. Keine
Schaltflaechen und keine Daten - nichts aus M6/M7. `SetupPlaceholder` traegt den
Hinweis "Dieser Assistent folgt in einer spaeteren Version" und deckt die drei
Startseiten-Aktionen ab (F-UI-05-Einstieg, ohne die Aktionen selbst zu bauen).

## Tests und Verifikation

`python scripts/validate.py frontend` -> Exit 0
(`node_modules vorhanden, npm ci uebersprungen; lint, typecheck, test, build
bestanden`).

Einzelschritte:

- `npm run lint` (ESLint, react-hooks v7): ohne Befund.
- `npm run typecheck` (`tsc --noEmit`): ohne Befund.
- `npm run test` (Vitest, Umgebung node): 6 Dateien, 50 Tests gruen, darunter
  `frontend/src/app/theme.test.ts` (Theme-Aufloesung F-UI-02: system folgt dem
  System, manuelle Wahl erzwingt, ungueltige localStorage-Werte verworfen).
- `npm run build` (Vite): erfolgreich; gebuendelt werden weiterhin nur
  `inter-latin-wght-normal` und `inter-latin-ext-wght-normal` (F-DES-01 belegt).
  Die erzeugte CSS enthaelt `@media (pointer:coarse)` (Touch-Variante) sowie die
  Breakpoint-Klassen `md:flex`, `md:hidden`, `xl:flex`, `xl:static` und
  `touch:h-18/touch:min-h-12`.

## Bewusst nicht enthalten

- Kein Such-, Filter-, Sync-, Import-/Export-, Auswahl- oder Detailverhalten
  (M6/M7). Die Bereichsdateien sind Platzhalter.
- Keine Aenderung an `package.json`/Lockfile (alle Abhaengigkeiten liefert
  T-116); keine `index.ts`-Sammeldateien.
- Keine fremden Anfragen (Schrift lokal, Symbole nur Lucide).

## Dateien

- neu: `frontend/src/app/App.tsx`, `app/providers.tsx`, `app/router.tsx`,
  `app/theme.test.ts`
- neu: `frontend/src/routes/AccountsPane.tsx`, `TransactionsPane.tsx`,
  `DetailPane.tsx`, `DesignPage.tsx`, `SetupPlaceholder.tsx`
- geaendert: `frontend/src/main.tsx` (Import `./app/App`), `frontend/index.html`
  (Inline-Theme-Skript, `color-scheme`)
- entfernt: `frontend/src/App.tsx` (minimaler Geruest-Platzhalter aus T-116,
  ersetzt durch `app/App.tsx`)
