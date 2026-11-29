# T-123 Build-Evidenz: Basiskomponenten I

Task: T-123 (M5, G-006, F-DES-*, F-MOB-02, F-KTO-08 Stufe 3, Risiko low).
DEV-Branch `m5/develop`. Abhaengigkeiten: T-120 (Design-Tokens), T-121 (Formatierung).
Keine Aenderung an `package.json`/Lockfile, keine `index.ts`-Sammeldateien, keine
fremden Serveranfragen, keine M6/M7-Funktionen (plan.md Abschnitt M5, Abgrenzung).

## Neu angelegte Dateien

| Datei | Inhalt | Anforderung |
|---|---|---|
| `frontend/src/components/ui/focusRing.ts` | `focusRing` (Fokusrahmen ueber `--color-accent`), `touchHitArea` (unsichtbare Trefferflaeche 48 px im Touch-Modus), `cn` | F-DES-06, F-MOB-02 |
| `frontend/src/components/ui/Button.tsx` | Varianten primaer/sekundaer/geist, Radius Schaltflaeche, Touch-Mindesthoehe 48 px, `disabled`-Zustand | F-DES-03, F-MOB-02 |
| `frontend/src/components/ui/IconButton.tsx` | Pflicht-`label` als `aria-label`, sichtbar 40 px, Trefferflaeche im Touch-Modus unsichtbar auf 48 px erweitert | F-MOB-02, F-DES-07 |
| `frontend/src/components/ui/Card.tsx` | Radius 16, Innenabstand 16, Schatten Light/`none` Dark (Token), aktiver Zustand mit Akzentrand | F-DES-03, F-DES-04 |
| `frontend/src/components/ui/Badge.tsx` | Pille; Varianten Zaehler (`count`) und Statusmarke (`status`), Toene neutral/akzent/erfolg/fehler/warnung | F-DES-03, F-DES-05 |
| `frontend/src/components/ui/Skeleton.tsx` | Platzhalter in Form des Inhalts, Pulse nur ohne "Bewegung reduzieren" (`motion-safe:`) | F-DES-08 |
| `frontend/src/components/ui/Amount.tsx` | `tabular-nums`, Vorzeichen immer (via `formatAmount`), Erfolg/Fehler-Farbe, `whitespace-nowrap`, Groessen normal/kopf/gesamt | F-DES-01, F-DES-02, F-DES-05 |
| `frontend/src/components/ui/BankAvatar.tsx` | rund; Bild aus `iconUrl` sonst Initialen-Avatar mit aus dem Banknamen deterministisch abgeleiteter Token-Farbe; reine Helfer `avatarInitials`/`avatarTone` exportiert | F-KTO-08 (3), F-DES-03 |
| `frontend/src/components/ui/Checkbox.tsx` | sichtbares Kaestchen klein (Radius Eingabefeld), Trefferflaeche im Touch-Modus unsichtbar auf 48 px erweitert, Fokusrahmen ueber Tokens | F-BUC-04, F-MOB-02, F-DES-06 |
| `frontend/src/components/ui/BankAvatar.test.ts` | Vitest der reinen Funktionen (Initialen, stabile Farbableitung) | F-KTO-08 (3) |

Kein `index.ts`; Komponenten werden spaeter direkt aus ihrer Datei importiert.

## Fokussierte Evidenz (alle Exit 0)

- `python scripts/validate.py frontend` - **bestanden** (lint, typecheck, test, build).
- `npm run lint` (ESLint) - ohne Fehler und Warnungen.
- `npm run typecheck` (tsc --noEmit) - ohne Fehler.
- `npm run test` (Vitest) - **5 Dateien, 46 Tests bestanden** (davon 4 neue in `BankAvatar.test.ts`).
- `npm run build` (vite build) - erfolgreich (16 Module).

Reproduktion: `projects/finanzuebersicht/artifacts/T-123-verify-1795950642.json`.

## Token-Nachweis im gebauten CSS

Im erzeugten `dist/assets/index-*.css` sind die verwendeten Token-Utilities
emittiert: `amount-nums`, `rounded-card`/`rounded-control`/`rounded-pill`,
`bg-surface-3`/`bg-accent`/`bg-success`/`bg-warning`, `text-on-accent`,
`shadow-card`, `motion-safe:animate-pulse` sowie die Touch-Variante als
`@media (pointer:coarse)` mit `.touch\:min-h-12` und den unsichtbaren
Trefferflaechen-`after`-Regeln (`.touch\:after\:size-12`, `-translate-x/y-1/2`).

## Hinweis zum Verifikationsplan (geteilter Arbeitsbaum)

Der Arbeitsbaum wird parallel von T-122 (Playwright-Infrastruktur, `scripts/validate.py`,
`pyproject.toml`, `tests/e2e/`) und T-124 (App-Shell, `frontend/src/app/`, `routes/`)
bearbeitet. Ein erster Evidenzlauf traf einen halb geschriebenen Fremdstand und war
rot; der Wiederholungslauf war gruen. E2E-Nachweise (plan.md: "sobald T-122 vorliegt")
entfallen, weil T-122 noch `pending` ist; der reine Vitest-Nachweis deckt den
DoD-Wortlaut ("Vitest fuer die reinen Funktionen").
