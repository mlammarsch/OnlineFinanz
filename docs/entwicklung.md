# Lokale Entwicklung

Kurzanleitung fuer den lokalen Start (N-OPS-01). Voraussetzungen: Python 3.12 und
[uv](https://docs.astral.sh/uv/); fuer das Frontend zusaetzlich Node.js (`frontend/`).

Alle folgenden Befehle laufen im Projektwurzelverzeichnis. Die Entwicklungsdatenbank ist
`data/dev.db`; `DATABASE_URL` wird explizit gesetzt, weil ein relativer SQLite-Pfad sonst
gegen das jeweilige Prozess-Arbeitsverzeichnis aufgeloest wird und schnell eine zweite Datei
entsteht.

## Backend

```powershell
uv sync                              # Abhaengigkeiten installieren
$env:DATABASE_URL = "sqlite:///data/dev.db"
uv run python -m finue demo --reset  # Schema migrieren und Demo-Daten anlegen
uv run python -m finue serve         # Server starten (genau ein Worker, D3)
```

Der Server laeuft danach auf `http://127.0.0.1:8000`; Gesundheitspruefung unter
`http://127.0.0.1:8000/api/health`.

## Entwicklungsmodus

Der Entwicklungsmodus steuert die Startseiten-Aktion **Demo-Daten laden**
(F-UI-05). Er ist eine Server-Einstellung und per Umgebungsvariable
`FINUE_DEV_MODE` aktiv (Standard aus):

```powershell
$env:FINUE_DEV_MODE = "1"   # Entwicklungsmodus an (Standard: aus)
```

Bei aktivem Modus laedt `POST /api/dev/demo` den Demo-Bestand ueber
`finue.demo` - aber nur in eine noch leere Datenbank (sonst 409). Ohne
Entwicklungsmodus antwortet die Route 404. Das Frontend fragt den Schalter ueber
`GET /api/app-info` ab (`{version, dev_mode, has_accounts}`), nicht ueber
`import.meta.env`, damit die E2E-Tests den Produktionsbuild gegen einen Server im
Entwicklungsmodus fahren koennen. Details in `docs/api.md`.

## Frontend

Voraussetzung: Node.js mit npm. Alle Befehle laufen im Verzeichnis `frontend/`.

```powershell
npm ci        # Abhaengigkeiten aus package-lock.json installieren
npm run dev   # Vite-Entwicklungsserver auf http://127.0.0.1:5173
```

Der Entwicklungsserver leitet alle Aufrufe unter `/api` per Proxy an den
Backend-Server auf `http://127.0.0.1:8000` weiter; das gilt auch fuer
Server-Sent Events (`GET /api/events`, F-UI-07), deren Antwort nicht gepuffert
wird. Backend und Frontend werden parallel gestartet.

Weitere Skripte:

```powershell
npm run lint       # ESLint (flat config, typescript-eslint, react-hooks)
npm run typecheck  # tsc --noEmit
npm run test       # Vitest
npm run build      # Produktionsbau nach frontend/dist
```

Der Block `frontend` in `scripts/validate.py` fuehrt diese vier Schritte aus und
stellt die Abhaengigkeiten nur bei fehlendem `frontend/node_modules` per `npm ci`
aus dem Lockfile her.

## E2E-Tests (Browser)

Die Browser-E2E-Tests laufen mit pytest-playwright gegen Chromium (Desktop
1440x900 und Mobil 390x844 mit Touch, D7). Chromium wird einmalig lokal
installiert und liegt nicht im Repo:

```powershell
uv run playwright install chromium   # Chromium fuer die E2E-Tests installieren
```

```powershell
python scripts/validate.py e2e       # Browser-E2E (Server + Chromium) ausfuehren
```

Der Block `e2e` in `scripts/validate.py` startet je Test einen Uvicorn-Prozess mit
genau einem Worker (D3), temporaerer Datenbank, Entwicklungsmodus (`FINUE_DEV_MODE=1`)
und dem gebauten `frontend/dist`; die Infrastruktur (Server, Desktop-/Mobil-Fixture,
Demo-Daten, Netzwerkwaechter) liegt in `tests/e2e/conftest.py`. Das Frontend wird
einmal je Sitzung gebaut, wenn `frontend/dist` fehlt oder aelter als `src` ist. Ein
Standardlauf deselektiert die E2E-Tests (`addopts`); sie laufen nur auf Anforderung.

## Produktionsbetrieb

Im Produktionsbetrieb liefert FastAPI das gebaute Frontend selbst aus (D6); ein
separater Webserver ist nicht noetig (ein Worker-Prozess, D3).

```powershell
cd frontend
npm ci            # Abhaengigkeiten aus package-lock.json installieren
npm run build     # Produktionsbau nach frontend/dist
cd ..
uv run python -m finue serve   # Server startet, liefert /api und frontend/dist
```

FastAPI liefert die Dateien aus dem Verzeichnis `frontend_dist`
(Standard `frontend/dist` relativ zum Arbeitsverzeichnis). Es muss `index.html`
enthalten; fehlt das Verzeichnis, startet die App ohne statische Auslieferung
(nur API). Im Container laesst sich der Pfad per Umgebungsvariable
`FRONTEND_DIST` ueberschreiben.

Alle Nicht-`/api`- und Nicht-`/mcp`-Pfade ohne passende Datei liefern
`index.html`, damit das Client-Routing (z. B. `/konten/3`, `/design`) auch beim
direkten Aufruf funktioniert. `/api/*` und `/mcp/*` bleiben unberuehrt:
unbekannte Pfade erhalten weiterhin den 404 im JSON-Fehlerformat. Dateien unter
`/assets` werden lange gecacht (Inhalts-Hash im Namen), `index.html` nie.

## VS Code

- Task **Demo-Daten** legt den Demo-Bestand an (entspricht `uv run python -m finue demo --reset`).
- F5 startet die Launch-Konfiguration **Backend uvicorn** auf `http://127.0.0.1:8000` gegen
  dieselbe Entwicklungsdatenbank `data/dev.db` (`DATABASE_URL=sqlite:///data/dev.db`).
- F5 startet die Launch-Konfiguration **Frontend (npm run dev)** den Vite-Entwicklungsserver
  (`cwd = ${workspaceFolder}/frontend`, `npm run dev`) auf `http://127.0.0.1:5173`; der Proxy
  leitet `/api` an das Backend weiter. Fuer die volle Oberflaeche Backend und Frontend parallel
  starten (N-OPS-01).
- Launch und Task laufen beide im Projektwurzelverzeichnis (`cwd = ${workspaceFolder}`) und
  setzen `DATABASE_URL` identisch; so oeffnen F5 und der Task garantiert dieselbe Datei.
  Die Launch-Konfiguration setzt zusaetzlich `PYTHONPATH=${workspaceFolder}/backend`.
