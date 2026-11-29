# T-127 Build-Evidenz: Kontenliste (Gesamtsaldo, Kontokarten, Gruppen)

Task: T-127 (M5, G-006, F-KTO-01..03 Anzeige, F-UI-01, Risiko low).
DEV-Branch `m5/develop`. Abhaengigkeiten: T-123 (Basiskomponenten I), T-124
(App-Shell/Routing), Gate T-141 (volle IBAN). Keine Aenderung an
`package.json`/Lockfile, keine `index.ts`-Sammeldateien, keine fremden
Serveranfragen, keine M6/M7-Funktionen (plan.md, Abgrenzung).

## Umsetzung

Fachkomponenten unter `frontend/src/features/accounts/`; der Platzhalter
`frontend/src/routes/AccountsPane.tsx` wird ersetzt.

| Datei | Inhalt | Anforderung |
|---|---|---|
| `features/accounts/useAccounts.ts` | `useAccounts` (`GET /api/accounts`) und `useGroups` (`GET /api/groups`) ueber die zentralen Query-Keys | F-KTO-01/02/03, F-UI-04 |
| `features/accounts/AccountsHeader.tsx` | Kopf `Konten`, Gesamtsaldo (`Amount` size `total`, 30 px) und Info-Schaltflaeche: Desktop-Popover, im Touch-Modus Bottom-Sheet, Ausloeser per Klick/Tippen | F-KTO-02, F-DES-02, F-MOB-06/09 |
| `features/accounts/AccountCard.tsx` | `BankAvatar`, Name, **volle IBAN in Vierergruppen**, letzter Sync (`Clock`), Saldo; aktive Karte hervorgehoben; ganzer Karte als Link auf `/konten/{id}`; Touch >= 72 px | F-KTO-01, F-KTO-02, F-MOB-02/03/05 |
| `features/accounts/GroupCard.tsx` | gestapelte Icons (bis 3, dann `+N`), Name, Kontenzahl, Summe (Fremdwaehrung getrennt, T-088); Kopf-Link auf `/gruppen/{id}`; Auf-/Zuklappen mit Zustand in `localStorage` (`finue.accounts.group.{id}`) | F-KTO-03, F-MOB-05 |
| `routes/AccountsPane.tsx` | komponiert Kopf, Kontokarten ohne Gruppe und Gruppen; Skeleton beim Laden, Klartext-Fehler mit Wiederholung | F-UI-01, F-DES-08 |

Die **volle IBAN** weicht bewusst vom DoD-Wortlaut ("maskierte IBAN") ab:
plan.md M5 haelt fest, dass T-127 `iban` vollstaendig in Vierergruppen zeigt
(Owner-Freigabe 2026-11-29, Gate T-141); die Task-Datei bleibt unveraendert.
Bewusst NICHT enthalten: Sync-Symbol und Kontomenue (M6/M7). Nur
Design-Tokens (F-DES-09); Symbole nur Lucide (F-DES-07); keine Funktion nur
per Mouseover (F-MOB-09).

## Tests

`tests/e2e/test_accounts_pane.py` (pytest-Marker `e2e`, Demo-Daten F-UI-05):

- `test_kontenliste_desktop_uebersicht`: Kopf `Konten`, Gesamtsaldo gleich der
  API (`GET /api/accounts`), Kontokarten mit Namen, volle IBAN
  `DE02 1203 0000 0000 2020 51`, Gruppe mit `3 Konten` (F-KTO-01..03).
- `test_gruppe_auf_und_zu_mit_gemerktem_zustand`: Auf-/Zuklappen, Zustand
  ueberlebt ein Neuladen (`localStorage`), `aria-expanded` (F-KTO-03).
- `test_navigation_zu_konto_und_gruppe`: Karte -> `/konten/{id}`, Gruppenkopf ->
  `/gruppen/{id}` (F-MOB-05).
- `test_kontokarte_touchgroesse_mobil`: Kontokarte im Touch-Modus >= 72 px
  (F-MOB-02); belegt zusaetzlich `(pointer: coarse)`.

Der Netzwerkwaechter der Page-Fixtures meldet fremde Anfragen, Konsolen- und
Seitenfehler als Testfehler; kein Bankzugriff, keine echten Daten (D8).

## Verifikationsplan (low, beide Exit 0)

| # | Befehl | Ergebnis |
|---|---|---|
| 1 | `python scripts/validate.py frontend` | bestanden (lint, typecheck, test, build) |
| 2 | `uv run pytest tests/e2e/test_accounts_pane.py -m e2e -q` | 4 passed |

Reproduktion: `projects/finanzuebersicht/artifacts/T-127-verify-1795954752.json`
(von `hx.py task-done` erneut ausgefuehrt: `validate.py frontend` bestanden,
`4 passed, 1 warning in 19.51s`).

## Abgrenzung / Risiko

- Nur die im DoD genannten Dateien plus Docs-Abschnitt 11 in `docs/design.md`;
  `package.json`/Lockfile unveraendert.
- Keine Secrets; Demo- und Test-IBANs sind oeffentliche, frei erfundene
  Testnummern (N-OPS-01, N-SEC-02).
- Risiko low: Abschluss nach gruenem Verifikationsplan ohne separaten Verifier.
