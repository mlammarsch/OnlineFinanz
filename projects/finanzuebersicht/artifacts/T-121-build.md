# T-121 Build-Evidenz: API-Client, Fehlerformat, TanStack Query, deutsche Formatierung

Task: T-121 (M5, G-006, F-UI-04, Risiko low). DEV-Branch `m5/develop`.
Abhaengigkeit: T-116 (Frontend-Geruest, npm-Abhaengigkeiten). Keine Aenderung an
`package.json`/Lockfile, keine `index.ts`-Sammeldateien, keine fremden Serveranfragen.

## Neu angelegte Dateien

| Datei | Inhalt | Anforderung |
|---|---|---|
| `frontend/src/api/types.ts` | Handgeschriebene Typen nur fuer die in M5 genutzten Routen: app-info, Konten (inkl. Gesamtsaldo), Gruppen, Buchungsliste (Konto/Gruppe), Einzelbuchung samt Kennzeichen/Notiz, Auftraege mit Vorschau, SSE-Ereignisse | F-UI-04 |
| `frontend/src/api/client.ts` | fetch-Wrapper (`credentials: same-origin`, JSON), `ApiError {status, code, message, details, current}`, `ConflictError` (409 mit `current`) | F-UI-04, F-CON-02 |
| `frontend/src/api/queryClient.ts` | TanStack-Query-Konfiguration (staleTime, Retry-Politik: kein Retry bei 4xx ausser 408/429, begrenzt bei Netz/5xx) | D6, F-UI-04 |
| `frontend/src/api/keys.ts` | Query-Keys je Ressource mit Wurzel-Schluessel (`root`) als Grundlage der SSE-Invalidierung | F-UI-04, F-UI-07 |
| `frontend/src/lib/format.ts` | `formatAmount` (deutsch, Vorzeichen immer +/-), `formatDate` (TT.MM.JJJJ), `formatDateTime`, `formatIban` (Vierergruppen), Zeitzone Europe/Berlin | F-UI-04, F-DES-05, N-OPS-06 |
| `frontend/src/api/client.test.ts` | Vitest: Erfolg, Abfrageparameter, JSON-Koerper, 204, 409 (`ConflictError` mit `current`), 422 (`details.errors`), Nicht-JSON-Fehler, Netzwerkfehler (Status 0), Abbruch | F-UI-04, F-CON-02 |
| `frontend/src/lib/format.test.ts` | Vitest: Null/positiv/negativ/Tausender/Fremdwaehrung, Datum/Zeit (Europe/Berlin, Mitternachtswechsel), IBAN-Gruppierung | F-UI-04, F-DES-05 |

## Fokussierte Evidenz (eigener Scope, alle Exit 0)

- `npm run typecheck` (tsc --noEmit) - ohne Fehler.
- `npm run lint` (ESLint) - ohne Fehler.
- `npx vitest run src/api/client.test.ts src/lib/format.test.ts` - **2 Dateien, 19 Tests bestanden**.
- `npm run build` (vite build) - erfolgreich (16 Module, `dist/assets/index-*.js`).

Formatierungsbelege: `formatAmount(123456,'EUR') == '+1.234,56\u00A0€'`,
`formatAmount(-5000,'EUR') == '-50,00\u00A0€'`, `formatAmount(0,'EUR') == '+0,00\u00A0€'`,
`formatDate('2026-01-05') == '05.01.2026'`,
`formatDateTime('2026-06-30T22:30:00Z') == '01.07.2026, 00:30'` (Europe/Berlin),
`formatIban('DE89370400440532013000') == 'DE89 3704 0044 0532 0130 00'`.

## Hinweis zum Verifikationsplan (geteilter Arbeitsbaum)

`python scripts/validate.py frontend` fuehrt `npm run test` ueber den gesamten
Frontend-Bestand aus. Zum Zeitpunkt des Commits liegen im gemeinsamen Arbeitsbaum
die noch unfertigen Dateien des parallelen Tasks T-120
(`frontend/src/styles/contrast.test.ts` und das temporaere `frontend/src/styles/_debug.test.ts`),
die den Testlauf rot machen; die T-121-Dateien sind davon unabhaengig und gruen.
`task-done` wird erst ausgefuehrt, wenn die Stufe `frontend` fremdbedingt wieder
gruen ist.
