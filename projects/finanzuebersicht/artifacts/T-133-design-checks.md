# T-133 Design-Pruefungen F-DES-11 (Evidenz)

Umgebung: Windows, `m5/develop`, gemeinsamer Arbeitsbaum (paralleler Builder T-137).
Kein Bankzugriff, keine echten Zugangsdaten (D8, N-SEC-01/02).

## Umgesetzt

- Neu `tests/e2e/test_design_checks.py` (4 Tests, `pytest.mark.e2e`): fuer Hell und
  Dunkel auf `/design` und auf `/` (mit Demo-Daten) je axe-core aus
  `frontend/node_modules/axe-core/axe.min.js` per `add_script_tag` (Regeln
  `wcag2a`, `wcag2aa`, `wcag21aa`, `wcag22aa`) mit **0 Verstoessen**,
  `document.fonts` enthaelt geladenes `Inter Variable` aus eigener Herkunft als
  WOFF2, alle Anfragen same-origin. Auf `/design` zusaetzlich berechneter
  `border-radius` der Karte = `16px` und der Schaltflaeche = `12px` ueber
  `data-testid`, sichtbarer Fokusrahmen nach `Tab` (`:focus-visible` mit
  Schatten) und Bildschirmfotos.
- `frontend/src/routes/DesignPage.tsx`: `data-testid="design-card"` und
  `data-testid="design-button"` an der ersten Karte bzw. Schaltflaeche des
  Katalogs (nur Test-Haken, DoD verlangt die Radienpruefung "ueber data-testid").
- Bildschirmfotos `projects/finanzuebersicht/artifacts/M5-design-light.png` und
  `M5-design-dark.png` (vom Test erzeugt).

Keine Kontrastaenderung in `tokens.css` noetig: axe-core meldet bei den
F-DES-11-Regeln 0 Verstoesse; die rechnerischen AA-Werte aus
`frontend/src/styles/contrast.test.ts`/`docs/design.md` bleiben unveraendert.

## Nachweise (Exit 0)

- `uv run pytest tests/e2e/test_design_checks.py -m e2e -q` = **4 passed** (29,66 s).
- `frontend`: `tsc --noEmit` (typecheck) = 0; Vitest **12 Dateien, 90 Tests** = 0;
  `vite build` = 0 (Bundle enthaelt nur `inter-latin-wght-normal` und
  `inter-latin-ext-wght-normal`, F-DES-01); ESLint auf der eigenen Datei
  (`npx eslint src/routes/DesignPage.tsx`) = 0.

## Fremdbefund (geteilter Arbeitsbaum, nicht T-133)

`python scripts/validate.py frontend` ist rot **nur** durch die noch unfertige
Parallelarbeit T-137 (`frontend/src/app/StackNavigator.tsx`, untracked):
ESLint `react-hooks/refs` ("Cannot access ref value during render", Zeile 177),
10 Fehler. Die T-133-Dateien sind sauber (ESLint der eigenen Datei Exit 0);
typecheck/Vitest/build sind mit dem fremden Zwischenstand gruen. Nach dem
Commit/der Fertigstellung von T-137 wird der planweite Block wieder gruen.
