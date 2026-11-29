# T-126 Evidenz: SSE-Anbindung im Frontend (F-UI-07, F-CON-04)

Datum: 2026-11-29, Branch `m5/develop`, Risiko medium.
Nachtrag nach Verifier-FAIL: Der Nachweis in `tests/e2e/test_sse_ui.py` wurde auf
einen echten, beobachtbaren Refetch umgestellt (vorher nur Verbindungsaufbau);
zusaetzlich Hook-Test und Negativkontrolle.

## Umfang

Neu/geaendert (nur eigener Scope):

- `frontend/src/api/events.ts`: reine Funktion `eventToQueryKeys(type, payload)`
  fuer alle Ereignisarten (`transaction.changed`, `account.changed`, `group.changed`,
  `account.deleted`, `duplicate.changed`, `import.finished`, `sync.status`,
  `sync.tan_required`, `sync.tan_answered`, `resync`); `resync` und unbekannte Typen
  laden alles neu (`RELOAD_ALL`); zusaetzlich `SSE_EVENT_TYPES`.
- `frontend/src/hooks/useServerEvents.ts`: oeffnet `EventSource` auf `/api/events`
  und invalidiert je Ereignis ueber den Query-Client. Die Verdrahtung liegt in der
  injizierbaren Funktion `connectServerEvents` (Quelle, Sichtbarkeits- und
  Online-Ziel injizierbar), damit sie ohne Browser testbar ist. Wiederverbindung
  ueber den Browser-Standard der `EventSource` (`Last-Event-ID`; die Quelle wird bei
  Fehlern bewusst nicht geschlossen); Rueckfall-Neuladen bei `visibilitychange`
  (Tab sichtbar) und `online` (F-CON-04). Reine Helfer `parseSseEvent`,
  `invalidateForEvent`.
- `frontend/src/app/providers.tsx`: `ServerEventsBridge` haengt `useServerEvents`
  innerhalb des `QueryClientProvider` ein (einzige Aenderung dort).
- `frontend/src/api/events.test.ts`: Vitest je Ereignisart plus Helfer.
- `frontend/src/hooks/useServerEvents.test.ts` (neu): fokussierter Hook-Test ohne
  DOM - Abonnement, Invalidierung, `resync`, Rueckfall (`visibilitychange`/`online`),
  Aufraeumen, Grenze "unbekanntes benanntes Ereignis nicht abonniert".
- `tests/e2e/test_sse_ui.py`: Browser-E2E, zwei Sitzungen.

Nicht geaendert: `package.json`/Lockfile, `keys.ts`, `types.ts`, `queryClient.ts`,
`client.ts`, Routen/Panes, Backend, SPEC.md.

## Korrigierter Nachweis (Kern der Verifier-Auflage)

`tests/e2e/test_sse_ui.py::test_zweiter_kontext_aktualisiert_ohne_neuladen` am
**aktiven** Query der Buchungsliste (T-129, `/konten/{id}`):

1. Kontext A laedt `/konten/{accountId}` → aktive Abfrage
   `['transactions','account',{id},{period:'all'}]` und eine dauerhafte
   `/api/events`-Verbindung (`Accept: text/event-stream`).
2. In Kontext A wird **vor** dem Ausloesen auf einen neuen Refetch
   `GET /api/accounts/{id}/transactions` gewartet (`expect_request`).
3. Kontext B setzt per API das Kennzeichen `geprueft`
   (`PUT /api/transactions/{id}/checked`, Setz-Semantik) → Server meldet
   `transaction.changed`.
4. Belegt danach: neue Liste-Anfrage in A erfolgt, Dokument **nicht** neu geladen
   (`navigation.length == 1`), **keine** zweite Ereignisverbindung
   (`/api/events`-Anfragen == 1), und die Liste zeigt eine `geprueft`-Marke mehr
   (die Marke stammt nur aus dem neu geladenen Listenstand).

**Negativkontrolle:** Mit voruebergehend entferntem `<ServerEventsBridge />` und
Neubau schlagen beide E2E-Tests fehl (`Page.expect_request: Timeout`) - der Test
ist also sensitiv fuer die SSE-Verdrahtung und besteht nicht durch einen
Fokus-/Sichtbarkeits-Refetch. Danach wieder hergestellt und neu gebaut.

## Verifikationsplan

`python scripts/validate.py frontend` (Exit 0):

```
[OK] frontend: Frontend lint/typecheck/test/build (Vite, React, TS, Tailwind v4, Vitest, T-116)
     - node_modules vorhanden, npm ci uebersprungen; lint, typecheck, test, build bestanden
Ergebnis: bestanden
```

Einzelbelege (frontend/): `npm run lint` und `npm run typecheck` ohne Ausgabe;
`npm test` (Vitest) = **10 Testdateien, 82 Tests bestanden**; `npm run build` bestanden.

## Browser-E2E

- `uv run pytest tests/e2e/test_sse_ui.py -m e2e -q` = **2 passed** (14,8 s).
- `python scripts/validate.py e2e` (relevanter Block) = **17 gesammelt; 17 passed**
  (84,1 s), bestanden.
- `uv run ruff check`/`ruff format --check tests/e2e/test_sse_ui.py` = sauber.

## Randbefunde (dokumentiert in `improve.md`)

- **Unbekannte benannte Ereignisse:** Nur die in `SSE_EVENT_TYPES` gefuehrten
  Ereignisse werden abonniert; `EventSource` kennt keinen Platzhalter. Ein spaeter
  neu eingefuehrter benannter Typ erreicht den Hook nicht (Rahmen ohne
  `event`-Feld kommen als `message` und werden ueber die Nutzlast zugeordnet).
- **HTTP-Fehlerstatus und Reconnect:** Bei einem HTTP-Fehlerstatus (z. B. 401)
  schliesst der Browser die `EventSource` endgueltig und verbindet nicht von selbst
  neu (anders als beim reinen Netzabbruch). Fuer diesen Fall traegt die
  Rueckfall-Regel (Tab-Rueckkehr, `online`) die Aktualisierung; fuer M10 (Sitzungen)
  ggf. eine gezielte Reconnect-Strategie ergaenzen.

## Requirements

F-UI-07 (Aenderungen aus anderen Sitzungen erscheinen ohne manuelles Neuladen),
F-CON-04 (SSE-Benachrichtigung, betroffene Daten nachladen, ohne Verbindung beim
Tab-Zurueckkehren neu laden). `sync.tan_*` in M5 nur als Invalidierung; der
TAN-Dialog folgt M6.

## Offen / Abgrenzung

- Das Umschalten der Marke in der Zeile selbst (F-BUC-04) folgt mit T-132; dieser
  Nachweis prueft die SSE-Wirkung ueber Refetch und Anzeige-Marke.
- Risiko medium: unabhaengige `verifier`-Pruefung.
