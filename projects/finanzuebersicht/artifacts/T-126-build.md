# T-126 Evidenz: SSE-Anbindung im Frontend (F-UI-07, F-CON-04)

Datum: 2026-11-29, Branch `m5/develop`, Risiko medium.

## Umfang

Neu/geaendert (nur eigener Scope):

- `frontend/src/api/events.ts` (neu): reine Funktion `eventToQueryKeys(type, payload)`
  fuer alle Ereignisarten (`transaction.changed`, `account.changed`, `group.changed`,
  `account.deleted`, `duplicate.changed`, `import.finished`, `sync.status`,
  `sync.tan_required`, `sync.tan_answered`, `resync`); `resync` und unbekannte Typen
  laden alles neu (`RELOAD_ALL`); zusaetzlich `SSE_EVENT_TYPES`.
- `frontend/src/hooks/useServerEvents.ts` (neu): `EventSource` auf `/api/events`,
  Invalidierung je Ereignis ueber den Query-Client; Wiederverbindung ueber den
  Browser-Standard der `EventSource` (der Browser sendet `Last-Event-ID` selbst,
  die Quelle wird bei Fehlern bewusst nicht geschlossen); Rueckfall-Neuladen bei
  `visibilitychange` (Tab sichtbar) und `online` (F-CON-04). Reine Helfer
  `parseSseEvent` und `invalidateForEvent`.
- `frontend/src/app/providers.tsx`: `ServerEventsBridge` haengt `useServerEvents`
  innerhalb des `QueryClientProvider` ein (einzige Aenderung dort).
- `frontend/src/api/events.test.ts` (neu): Vitest je Ereignisart plus Helfer.
- `tests/e2e/test_sse_ui.py` (neu): Browser-E2E, zwei Sitzungen.

Nicht geaendert: `package.json`/Lockfile, `keys.ts`, `types.ts`, `queryClient.ts`,
`client.ts`, Routen/Panes, Backend.

## Verifikationsplan

`python scripts/validate.py frontend` (Exit 0):

```
[OK] frontend: Frontend lint/typecheck/test/build (Vite, React, TS, Tailwind v4, Vitest, T-116)
     - node_modules vorhanden, npm ci uebersprungen; lint, typecheck, test, build bestanden
Ergebnis: bestanden
```

Einzelbelege (frontend/):

- `npm run lint` = keine Ausgabe (keine Fehler/Warnungen)
- `npm run typecheck` (`tsc --noEmit`) = keine Ausgabe
- `npm test` (Vitest) = **9 Testdateien, 74 Tests bestanden**
- `npm run build` (vite build) = bestanden

## Browser-E2E (Nachweis der Verdrahtung)

`uv run pytest tests/e2e/test_sse_ui.py -m e2e -q` = **2 passed** (17,46 s):
die App baut genau eine dauerhafte Verbindung zu `GET /api/events`
(`Accept: text/event-stream`) auf; eine via `POST /api/accounts` ausgeloeste
Aenderung in Sitzung B erreicht Sitzung A, ohne dass A das Dokument neu laedt
oder die Ereignisverbindung neu aufbaut.

Attribution `validate.py e2e` (Block, rot): **17 passed, 1 error**; der Fehler
liegt ausschliesslich in der fremden, noch unfertigen Datei
`tests/e2e/test_detail_pane.py` (T-130, untracked) - Teardown-Waechter meldet
einen 409 als Konsolenfehler. `tests/e2e/test_sse_ui.py` ist gruen.

## Requirements

F-UI-07 (Aenderungen aus anderen Sitzungen erscheinen ohne manuelles Neuladen),
F-CON-04 (SSE-Benachrichtigung, betroffene Daten nachladen, ohne Verbindung beim
Tab-Zurueckkehren neu laden). `sync.tan_*` in M5 nur als Invalidierung; der
TAN-Dialog folgt M6.

## Offen / Abgrenzung

- Die zellgenaue UI-Wirkung (Marker in der Zeile) weist `plan.md` T-132
  (`tests/e2e/test_row_markers.py`) zu; bis dahin prueft `test_sse_ui.py` die
  Verdrahtung und das Neuladen-Verhalten der Sitzung.
- Risiko medium: unabhaengige `verifier`-Pruefung folgt auf dem committeten Stand.
