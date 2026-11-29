# T-116 Frontend-Geruest (Vite, React, TS strict, Tailwind v4) und validate-Block `frontend`

Milestone M5 (G-006), Risiko `low`, DEV-Branch `m5/develop`. Evidenz zum Abschluss.

## Umfang (DoD)

- `frontend/` mit Vite + React + TypeScript (strict), Tailwind CSS v4 **CSS-first**
  (`@import "tailwindcss"` in `src/styles/app.css`), ESLint (flat config,
  typescript-eslint, react-hooks), Vitest.
- Alle fuer M5 noetigen npm-Abhaengigkeiten installiert; `package-lock.json` committet.
- npm-Skripte `lint`, `typecheck` (`tsc --noEmit`), `test` (`vitest run`), `build`.
- `vite.config.ts` mit Proxy `/api` -> `http://127.0.0.1:8000` (auch SSE, ungepuffert).
- `index.html` mit `lang="de"`, Viewport ohne Zoom-Verbot und `viewport-fit=cover` (F-MOB-04).
- `src/main.tsx` rendert die minimale App "Finanzuebersicht"; ein Vitest-Beispieltest.
- `scripts/validate.py`: neuer Block `frontend` in `BLOCKS` und `IMPLEMENTED`
  (`npm ci` nur ohne `node_modules`, dann lint/typecheck/test/build; mehrzeilige
  Fehlerausgabe), **keine** Stufe `m5`.
- `decisions.md`: D6-Ergaenzung. `docs/entwicklung.md`: Abschnitt Frontend.

## Angelegte/geaenderte Dateien

Neu unter `frontend/`: `package.json`, `package-lock.json`, `.gitignore`, `index.html`,
`tsconfig.json`, `vite.config.ts`, `eslint.config.js`, `src/main.tsx`, `src/App.tsx`,
`src/vite-env.d.ts`, `src/styles/app.css`, `src/lib/example.ts`, `src/lib/example.test.ts`.

Geaendert: `scripts/validate.py`, `projects/finanzuebersicht/decisions.md`,
`docs/entwicklung.md`.

## npm-Abhaengigkeiten (aus package.json)

dependencies: `react`, `react-dom`, `react-router` (Library-Modus), `@tanstack/react-query`,
`@tanstack/react-virtual`, `@radix-ui/react-collapsible`, `@radix-ui/react-dialog`,
`@radix-ui/react-dropdown-menu`, `lucide-react`, `@fontsource-variable/inter`.

devDependencies: `typescript`, `vite`, `@vitejs/plugin-react`, `tailwindcss`,
`@tailwindcss/vite`, `eslint`, `@eslint/js`, `typescript-eslint`,
`eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`, `globals`, `vitest`,
`@types/react`, `@types/react-dom`, `axe-core`.

`popover` und `tooltip` (Radix) sind bewusst **nicht** enthalten (D6-Ergaenzung).

## Verifikationsplan (alle Exit 0)

| Befehl | Ergebnis |
|---|---|
| `python scripts/validate.py frontend` | `[OK] frontend ... - node_modules vorhanden, npm ci uebersprungen; lint, typecheck, test, build bestanden`; Ergebnis: bestanden |
| `uv run pytest tests/unit/test_validate_stage_m4.py -q` | `5 passed` |
| `uv run ruff check scripts` | `All checks passed!` |
| `uv run ruff format --check scripts` | `4 files already formatted` |

Einzelbefehle im frontend/-Verzeichnis (ausgefuehrt waehrend der Pruefung):

| Befehl | Ergebnis |
|---|---|
| `npm ci` | `added 273 packages ... found 0 vulnerabilities` (Lockfile synchron) |
| `npm run lint` | Exit 0 (keine Befunde) |
| `npm run typecheck` | Exit 0 (`tsc --noEmit`) |
| `npm run test` | `Test Files 1 passed (1)`, `Tests 1 passed` |
| `npm run build` | `vite v8.4.0 ... built in 296ms`; `dist/assets/index-*.css` 6.94 kB mit Tailwind-Utilities (`p-6`, `text-2xl`, `font-semibold`) und lokalem Inter-Font |

## Hinweise

- Gemeinsamer Arbeitsbaum: nur der eigene Hunk in `docs/entwicklung.md` (Abschnitt
  Frontend) wurde gestaged; der parallel entstandene Abschnitt "Entwicklungsmodus"
  (T-117) bleibt unangetastet.
- Kein echter Bankzugriff, keine Secrets, keine M6/M7-Funktionalitaet.
