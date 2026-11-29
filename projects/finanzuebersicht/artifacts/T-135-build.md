# T-135 Evidenz - Bereich Termin- und Dauerauftraege mit Vorschau und Detail

Datum: 2026-11-29
Task: T-135 (M5, G-006), Risiko low, Voraussetzung T-118 (8c8e4a1), T-129, T-130
Branch: m5/develop (gemeinsamer Arbeitsbaum, Claim per `task-set T-135 running`)

## Umfang

Fuellt den Auftragsbereich und das Auftrags-Detail (F-AUF-01..03, F-AUF-04/05)
und ergaenzt die dazu noetige Integration (Route + Detailbereich):

Neu:
- `frontend/src/features/orders/ordersSettings.ts` - Anzeige-Einstellung
  Vorschauzeitraum 30/60/90 in `localStorage` (F-AUF-01), reine Funktionen +
  Hook.
- `frontend/src/features/orders/useStandingOrders.ts` - React-Query-Abfrage
  `GET /api/accounts/{id}/standing-orders?horizon_days=...`; nur Lesen
  (F-AUF-03), Helfer `findOrder`.
- `frontend/src/features/orders/ordersSettings.test.ts` - Vitest der reinen
  Funktionen (F-AUF-01).
- `tests/e2e/test_orders_section.py` - 6 Browser-E2E-Tests (F-AUF-01/02/03/05).

Geaendert (gefuellt):
- `frontend/src/features/orders/OrdersSection.tsx` - zugeklappter Bereich je
  FinTS-Konto: Kopf "Termin- und Dauerauftraege" mit immer sichtbarem Zeitraum
  ("naechste 30 Tage"), Summe in Klammern (negativ, aus `projection`) und
  erwartetem Saldo; Zeitraumwahl per AdaptiveMenu; aufgeklappt Stand mit
  Zeitstempel (F-AUF-04) und Liste (Empfaenger, IBAN, Zweck, Betrag, Art,
  Intervall, naechste/erste/letzte Ausfuehrung, Server-Sortierung); Klick oeffnet
  das Detail; `unavailable` zeigt den festen Klartext; Datei-Konto ohne Bereich.

Integration (fuer F-AUF-03, ausdruecklich von T-130 offen gelassen:
"der Route-Zustand fuer Auftraege existiert noch nicht"):
- `frontend/src/app/router.tsx` - neue Route
  `/konten/:accountId/auftrag/:orderId`; Shell behandelt `orderId` als Detail.
- `frontend/src/routes/DetailPane.tsx` - rendert den Auftrag im Detailbereich.
- `frontend/src/api/types.ts` - `StandingOrder` um `first_execution` und
  `last_execution` ergaenzt (das DTO aus T-118 liefert beide; ohne sie waere der
  Anzeigetyp falsch und F-AUF-02 nicht darstellbar). `package.json`/Lockfile
  unveraendert.

Keine Schreibaktion, keine M6/M7-Funktion, keine Aenderung an `SPEC.md`.

## Vorbedingung: T-118 im Arbeitsbaum auf den verifizierten Stand gebracht

Der Arbeitsbaum trug einen **nicht verifizierten** T-118-Zwischenstand
(positiv zaehlende Summe, nicht portable Sortierung); die T-118-Unit-Tests waren
rot (3 failed). Nach Vorgabe "T-118 ist auf dem verifizierten Stand 8c8e4a1 PASS"
wurden die drei abweichenden T-118-Dateien per Blob-Hash auf `8c8e4a1`
ausgerichtet (unstag ed, nicht Teil dieses Commits):

- `backend/finue/api/standing_orders.py`
- `backend/finue/services/standing_orders.py`
- `tests/unit/test_standing_order_projection.py`

Beleg: `uv run pytest tests/unit/test_standing_order_projection.py
tests/unit/test_api_contract.py -q` = 29 passed (vorher 3 failed).

## Verifikationsplan (vollstaendig ausgefuehrt, alle gruen)

- `python scripts/validate.py frontend` =
  lint, typecheck, test, build bestanden (13 Vitest-Dateien, 96 Tests).
- `uv run pytest tests/e2e/test_orders_section.py -m e2e -q` = 6 passed.

## Zusatz: E2E-Regression (keine Seiteneffekte)

- Buchungsliste/Detail/Gruppe/Smoke/Row-Marker: 25 passed.
- Touch-Navigation/SSE/Leerzustaende/Design-Checks/Design-Seite: 19 passed.

## Naechste Schritte / Handoff

- T-118 (`8c8e4a1`) in `m5/develop` mergen; danach sind die drei oben genannten
  Backend-Dateien Teil von `main` und der T-135-Stand deckt sich mit dem Baum.
- T-138 (E2E Desktop Fachablauf) kann den Auftragsbereich im Gesamtablauf
  mitnehmen (F-AUF-01..03 sind hier bereits einzeln per Browser belegt).
- Improve-Kandidat (siehe queues.md): verifizierten Vorgaengerstand vor dem
  Start einer abhaengigen Welle in den Arbeitsbaum mergen.

## Hinweise

- Der Kopf zeigt den Zeitraum, die negative Summe und den erwarteten Saldo wie
  in Mockup 1; die Summe stammt unveraendert aus `projection` (T-118).
- Bedienelemente (Auf-/Zuklappen, Zeitraumwahl) sind immer sichtbar und im
  Touch-Modus mindestens 48 px hoch (F-MOB-02); keine Funktion nur per
  Mouseover (F-MOB-09). Nur Design-Tokens (F-DES-09), Symbole nur Lucide
  (F-DES-07).
