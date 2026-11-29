# T-120 Design-Tokens Light/Dark, Touch-Variante und docs/design.md (F-DES-01..09, F-MOB-01..04)

Risiko low. Verifikationsplan: `python scripts/validate.py frontend`.

## Ergebnis

`python scripts/validate.py frontend` -> **bestanden** (node_modules vorhanden,
npm ci uebersprungen; lint, typecheck, test, build bestanden), Exit 0.

Einzelschritte (alle Exit 0), im `frontend/`-Verzeichnis:

| Schritt | Ergebnis |
|---|---|
| `npm run lint` | clean (nach T-121-Commit `a3bebb3`) |
| `npm run typecheck` (`tsc --noEmit`) | clean |
| `npm run test` (`vitest run`) | 4 Dateien, 42 Tests gruen |
| `npm run build` (`vite build`) | 16 Module, `dist/` erzeugt |

Der Build buendelt **nur** die zwei Schriften der zulaessigen Zeichensaetze:

```
dist/assets/inter-latin-wght-normal-Dx4kXJAl.woff2       48.25 kB
dist/assets/inter-latin-ext-wght-normal-DO1Apj_S.woff2   85.06 kB
dist/assets/index-*.css
dist/assets/index-*.js
```

Damit ist F-DES-01 belegt (Inter self-hosted, nur Latin und Latin-Extended,
keine fremde Server-Anfrage; N-SEC-05). Kein weiterer WOFF2-/Cyrillic-/Greek-
Satz im Buendel.

## Kontraste (WCAG 2.2 AA, F-DES-06)

`frontend/src/styles/contrast.test.ts` liest `frontend/src/styles/tokens.css`
als Rohtext von der Platte (einzige Quelle) und rechnet die Kontrastwerte selbst
nach. Geprueft werden Light und Dark:

- `text-primary`, `text-secondary`, `success`, `error`, `warning` gegen
  `background`, `surface-1`, `surface-2`, `surface-3` -> **>= 4,5:1**
  (Minimum: Light `error` auf `surface-3` = 5,15; Dark `error` auf `surface-3` = 4,60).
- `accent` gegen alle vier Flaechen -> **>= 3:1** (Bedienelement, F-DES-06).
- `on-accent` auf `accent` -> **>= 4,5:1** (Light 5,18; Dark 7,63).
- `line` ist von `surface-1` unterscheidbar.

Zusaetzlich prueft der Test die Struktur: drei Schriftstaerken, feste
Schriftstufen, vier Radien, 4-px-Raster, `.dark`-Variante, Deckungsgleichheit der
Light-/Dark-Farbtoken, Bewegung 150-250 ms plus `prefers-reduced-motion`,
Touch-Variante `@media (pointer: coarse)`, Touch-Masse 48/8/64/72 px,
Eingabefelder >= 16 px im Touch-Modus und die `amount-nums`-Utility (F-DES-01..09,
F-MOB-01..04).

## Dateien

- `frontend/src/styles/tokens.css` (neu): alle Tokens, Dark-Klasse, Touch- und
  Reduced-Motion-Varianten, Inter-`@font-face` (Latin/Latin-Ext), `amount-nums`.
- `frontend/src/styles/contrast.test.ts` (neu): Kontrast- und Strukturtests.
- `docs/design.md` (neu): Tokens mit Bedeutung, Kontrasttabelle, Komponentenregeln.
- `frontend/src/styles/app.css`: importiert `tokens.css` (Tailwind v4 CSS-first).
- `frontend/src/main.tsx`: breiter `@fontsource-variable/inter`-Gesamtimport
  entfernt; die Schrift liefert `tokens.css` (nur Latin/Latin-Ext, F-DES-01).

## Hinweise

- `frontend/src/api/client.ts` (T-121) war zwischenzeitlich lint-rot; nach dem
  T-121-Commit `a3bebb3` ist der Block gruen. Keine fremde Datei geaendert.
- Vitest liefert fuer `./tokens.css?raw` einen leeren String (CSS-Mock), daher
  liest der Test die Datei zur Laufzeit ueber `node:fs` (siehe improve.md).
