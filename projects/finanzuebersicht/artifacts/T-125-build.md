# T-125 Evidenz - M5 Basiskomponenten II

Task: `T-125` (G-006), Risiko `low`. Anforderungen: F-MOB-06, F-MOB-09, F-MOB-12,
F-DES-08, F-DES-09 (und F-DES-03/F-DES-06 ueber Tokens/Fokusrahmen).

## Angebotene Dateien

| Datei | Inhalt |
|---|---|
| `frontend/src/components/ui/hooks/useIsTouch.ts` | Reaktive Auswertung von `(pointer: coarse)` (F-MOB-01) |
| `frontend/src/components/ui/BottomSheet.tsx` | Radix Dialog; faehrt von unten ein, Radius oben `--radius-sheet`, Schliessen per Wischen (Schwelle), Escape und Schliessen-Schaltflaeche, sichere Bereiche unten (F-MOB-06, F-MOB-12) |
| `frontend/src/components/ui/AdaptiveMenu.tsx` | Desktop Radix Dropdown, Touch Bottom-Sheet, Ausloeser immer sichtbar (F-MOB-06, F-MOB-09) |
| `frontend/src/components/ui/Collapsible.tsx` | Radix Collapsible, Aufklappen ueber `grid-template-rows` (F-DES-08) |
| `frontend/src/components/ui/Toast.tsx` | `Toast`/`ToastProvider`/`useToast`; Hinweise (`role="status"`) und Fehler (`role="alert"`, z. B. 409) |
| `frontend/src/components/ui/BottomSheet.test.ts` | Vitest: reine Wisch-Schwellenlogik (F-MOB-06) |
| `frontend/src/components/ui/AdaptiveMenu.test.tsx` | Vitest (SSR): Ausloeser in beiden Eingabemodi sichtbar (F-MOB-09) |
| `docs/design.md` | Abschnitt 9 "Interaktive Komponenten" + Verifikationshinweis |

Kein `package.json`/Lockfile geaendert; keine `index.ts`-Sammeldateien; keine
Aenderung an `routes/DesignPage.tsx` (T-128), `router.tsx`/`App.tsx` (T-124),
`providers.tsx`, `AccountsPane.tsx` (T-127) oder Backend-Dateien (T-118).

## Verifikationsplan

Befehl: `python scripts/validate.py frontend`

```
[OK] frontend: Frontend lint/typecheck/test/build (Vite, React, TS, Tailwind v4, Vitest, T-116)
     - node_modules vorhanden, npm ci uebersprungen; lint, typecheck, test, build bestanden
Ergebnis: bestanden
```

Einzelschritte (alle Exit 0):

- `npm run lint` - ohne Warnungen.
- `npm run typecheck` - `tsc --noEmit` ohne Fehler.
- `npm run test` - Vitest **8 Dateien, 56 Tests** (vorher 6/50; +2 Dateien, +6 Tests).
- `npm run build` - Produktionsbau bestanden.

Belege im erzeugten CSS (`frontend/dist/assets/*.css`):

- `@starting-style{.starting\:translate-y-full{...translate:var(--tw-translate-x) var(--tw-translate-y)}.starting\:grid-rows-\[0fr\]{grid-template-rows:0fr}.starting\:opacity-0{opacity:0}}`
- `transition-duration:var(--duration-slow)` und `transition-timing-function:var(--ease-standard)` vorhanden;
  `--ease-standard`/`--duration-slow`/`--radius-sheet` werden (durch die Referenzen) nicht wegoptimiert.
- `border-top-left-radius` aus `rounded-t-[var(--radius-sheet)]`; `color-mix(in oklab, var(--color-text-primary) 40%, transparent)`
  fuer den Overlay (Light) plus `dark:bg-background/80` (Dark) - keine Literalfarben.

## Hinweise

- Keine Browser-E2E-Datei in T-125: die Komponenten werden erst mit der Seite
  `/design` (T-128, besitzt `routes/DesignPage.tsx` und `tests/e2e/test_design_page.py`)
  sowie den Touch-Gesten (T-137/T-139) sichtbar und bedienbar; bis dahin gaebe es
  keine erreichbare Angriffsflaeche im gebauten Frontend. Testabdeckung liefert
  stattdessen Vitest (Wischschwelle) und der SSR-Rendertest (Ausloeser beider Modi).
- `useToast` liefert den Toast an Aufrufer; das Einbinden von `ToastProvider` in die
  Shell (z. B. `providers.tsx`/`App.tsx`) ist nicht Teil von T-125.

## Ergebnis

Verifikationsplan gruen (Exit 0), Risiko `low` - kein separater Verifier.
