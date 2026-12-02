# T-147 Listen-Toolbar: Suchfeld, Zeitraumfilter, Zusatzfilter (F-SUC-01/04/07, F-ABS-04)

Status: umgesetzt; Verifikationsplan gruen. Kein Commit (Koordinator integriert).

## Umfang

Die Listen-Toolbar der Buchungsansicht (`routes/TransactionsPane.tsx` bindet sie
bereits unter dem Kopf ein) ist gefuellt. Sie wirkt auf die Tagesliste von Konto
und Gruppe:

- **Suchfeld** `type=search`, `enterKeyHint=search`, mit Entprellung
  (`SEARCH_DEBOUNCE_MS = 250`): das Eingetippte wird verzoegert als `q` in die URL
  geschrieben (F-SUC-01); ein Deep-Link/Zurueck/Chip spiegelt den Wert zurueck ins
  Feld.
- **Zeitraum-Menue** (`PeriodMenu`): 30 / 90 / 365 (Standard) / laufendes Jahr /
  Vorjahr / frei von-bis / alle (F-SUC-04). "frei von-bis" blendet zwei **native
  Datumsfelder** von/bis in der Toolbar ein.
- **Zusatzfilter** (`FilterMenu`): abgestimmt ja/nein/alle, geprueft ja/nein/alle,
  nur mit Notiz (F-SUC-07, F-ABS-04).
- **Sichtbare Kennzeichnung aktiver Filter**: Zaehler am Filter-Symbol (Badge) und
  eine Chip-Reihe je aktivem Filter (Zeitraum, geprueft, abgestimmt, Notiz,
  Suche) mit je einer Entfernen-Schaltflaeche; **"Filter zuruecksetzen"** setzt
  auf den Standard zurueck.
- **"..."-Menue** (`ToolbarMenu`): nimmt die Eintragsliste als Prop. Die Registry
  `features/toolbar/menuEntries.ts` ist der Erweiterungspunkt; T-151 (Sync),
  T-152 (Export) und T-155 (Import) ergaenzen je eine Zeile. Aktuell leer, daher
  ist der Ausloeser deaktiviert (keine tote Funktion, keine Vorwegnahme).
- **Adaptiv**: Desktop Radix-Dropdown, Touch (`pointer: coarse`) Bottom-Sheet
  (`AdaptiveMenu`/`BottomSheet`, F-MOB-06); Ausloeser immer sichtbar (F-MOB-09).

## Dateien

- neu: `frontend/src/features/toolbar/menuEntries.ts` (Registry + Eintragstyp)
- neu: `frontend/src/features/toolbar/PeriodMenu.tsx`
- neu: `frontend/src/features/toolbar/FilterMenu.tsx`
- neu: `frontend/src/features/toolbar/ToolbarMenu.tsx`
- gefuellt: `frontend/src/features/toolbar/ListToolbar.tsx` (vorher leerer Einschub aus T-145)
- neu: `tests/e2e/m6/test_toolbar_filters.py` (7 Tests)

Nicht angefasst: `api/types.ts`, `api/keys.ts` (allein T-145), `SearchResults.tsx`
(T-148), `TransactionsHeader.tsx` (T-149), `package.json`/Lockfile. Keine
M7-Funktion.

## Entscheidungen / Hinweise

- Der URL-Zustand stammt aus `features/view/useViewParams.ts` (T-145). Das
  Tippen schreibt mit `replace`, Filterwechsel als neuer Verlaufseintrag
  (F-MOB-05). Fuer **mehrfeldrige** Wechsel (Zeitraum zugleich mit von/bis) nutzt
  die Toolbar `parseViewState`/`serializeViewState` aus T-145 plus
  `useSearchParams` in **einem** Schritt - dieselbe Naht wie `SortMenu` (T-148).
  Grund: die ViewParams bieten nur Einzelfeld-Setzer; beim Umschalten auf "frei
  von-bis" darf kein Zwischenzustand ohne Datum entstehen (der Server verlangt
  mindestens eines, sonst 422). T-145-Dateien bleiben unveraendert.
- Nur Design-Tokens (F-DES-09), Touch-Masse ueber `touch:` (F-MOB-02), Symbole
  nur Lucide, UI-Texte Deutsch.

## Evidenz

- `T-147-frontend.txt`: `python scripts/validate.py frontend` -> bestanden
  (lint/typecheck/Vitest/build).
- `T-147-vitest.txt`: `npm run test` -> 16 Dateien, 121 Tests bestanden.
- `T-147-e2e.txt`: `uv run pytest tests/e2e/m6/test_toolbar_filters.py -m e2e -q`
  -> 7 passed (39-43 s).
- `T-147-e2e-m6.txt`: `python scripts/validate.py e2e-m6` -> bestanden
  (25 gesammelt; M6 gruen, integrierter Stand mit T-142/T-145/T-148/T-149).

Die 7 E2E-Tests: Zeitraumwechsel aendert die Liste (all->30, F-SUC-04);
Filter abgestimmt=nein und mit Notiz samt Chips, Zaehler und Zuruecksetzen
(F-ABS-04/F-SUC-07); freier Zeitraum von/bis (2024) aendert die Liste
(F-SUC-04); Zustand in URL und nach Neuladen (F-EXP-02); Browser-Zurueck stellt
den vorigen Zeitraum wieder her (F-MOB-05); Suche schreibt entprellt `q`
(F-SUC-01); Touch: Filter-Menue als Bottom-Sheet (F-MOB-06).

## Offene Befunde

- Das "..."-Menue ist in dieser Welle bewusst **deaktiviert**: die Registry ist
  leer, T-151/T-152/T-155 fuellen sie. Sobald die erste Zeile steht, ist der
  Ausloeser automatisch aktiv.
- Der Demo-Bestand liegt auf `DEMO_BASE_DATE = 2024-01-01` und faellt aus dem
  Standardzeitraum `365` (bekannter Improve-Eintrag T-145). Die E2E-Tests oeffnen
  die Liste daher mit `?period=all` bzw. setzen den Zeitraum gezielt; die
  Standard-Zeitraumfalle der M5-E2E-Tests bleibt bestehen (nicht Gegenstand von
  T-147).
- Die Touch-Variante ist ueber die `touch:`-Klassen und einen Bottom-Sheet-E2E
  belegt; die breite Mobil-Abnahme (fixierte Leisten, sichere Bereiche) deckt
  T-160 ab.
