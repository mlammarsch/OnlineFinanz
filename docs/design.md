# Design-System Finanzuebersicht

Verbindliche Referenz fuer die Oberflaeche. Alle Werte liegen als zentrale
Design-Tokens in `frontend/src/styles/tokens.css`; Komponenten verwenden
ausschliesslich diese Tokens und tragen keine festen Farben, Radien oder
Abstaende ein (F-DES-09). Grundlage: `SPEC.md` Abschnitt "Design" (F-DES-01..09)
und "Mobile und Touch-Bedienung" (F-MOB-01..04).

Tailwind CSS v4, CSS-first (D6): Die `@theme`-Tokens erzeugen die Utilities
(`bg-surface-1`, `rounded-card`, `text-balance`, ...). Dark-Werte ueberschreiben
dieselben `--color-*`-Variablen unter der Klasse `.dark` auf `<html>`, die
Touch-Werte unter `@media (pointer: coarse)`.

## 1. Schriften (F-DES-01, F-DES-02, F-MOB-04)

Inter Variable wird ueber `@fontsource-variable/inter` **self-hosted** ausgeliefert
(WOFF2, nur Latin und Latin-Extended, `font-display: swap`, Fallback-
Systemschrift). Es geht keine Anfrage an Google oder andere fremde Server
(N-SEC-05). Token: `--font-sans`.

| Token | Wert | Bedeutung |
|---|---|---|
| `--text-small` | 0.8125rem (13 px) | Zusatztext, Hinweise, Datum |
| `--text-body` | 0.9375rem (15 px) | Fliesstext Desktop; Touch 1rem (16 px) |
| `--text-input` | 0.9375rem (15 px) | Eingabefelder; Touch 1rem (16 px, F-MOB-04) |
| `--text-balance` | 1.625rem (26 px) | Saldo im Kopf (F-DES-02: 24-28 px) |
| `--text-total` | 1.875rem (30 px) | Gesamtsaldo (F-DES-02: 28-32 px) |
| `--leading-tight` / `--leading-normal` | 1.4 / 1.5 | Zeilenhoehen (F-DES-02) |
| `--font-weight-normal` | 400 | Fliesstext |
| `--font-weight-semibold` | 600 | Kontoname, Gegenpartei |
| `--font-weight-bold` | 700 | Ueberschriften, Gesamtsaldo |

Hoechstens drei Schriftstaerken (F-DES-02). Betraege, Salden, Daten und IBANs
immer mit `tabular-nums` (Utility `amount-nums`), damit sie buendig untereinander
stehen (F-DES-01).

## 2. Farben (F-DES-05)

Alle Farben existieren fuer Light und Dark. Der Modus wird ueber die Klasse
`.dark` auf `<html>` gesetzt (Theme-Umschalter), nicht ueber
`prefers-color-scheme`, damit der Nutzer waehlen kann.

| Token | Light | Dark | Bedeutung / Verwendung |
|---|---|---|---|
| `--color-background` | `#f6f6f3` | `#131310` | App-Hintergrund hinter den Flaechen |
| `--color-surface-1` | `#ffffff` | `#1d1d19` | Karten und Panels (F-DES-04) |
| `--color-surface-2` | `#efefeb` | `#272722` | Eingebettete/erhoehte Flaeche |
| `--color-surface-3` | `#e4e4de` | `#33332c` | Chips, Skeletons, gedrueckte Flaechen |
| `--color-text-primary` | `#1b1b18` | `#f3f3ef` | Fliesstext, Betraege neutral |
| `--color-text-secondary` | `#56564d` | `#b7b7ad` | Zusatztext, Datum, Quelle |
| `--color-line` | `#d5d5ce` | `#3c3c35` | Trennlinien, Raster, Kartenrand |
| `--color-accent` | `#c2410c` | `#fb923c` | Akzent Orange (F-DES-05), Aktionen, Fokus |
| `--color-on-accent` | `#ffffff` | `#1b1b18` | Beschriftung auf dem Akzent |
| `--color-success` | `#0f6b33` | `#4ade80` | Positive Betraege (immer mit `+`) |
| `--color-error` | `#b42318` | `#f87171` | Negative Betraege (immer mit `-`) |
| `--color-warning` | `#7a5008` | `#fbbf24` | Warnungen, Hinweise |

Betraege bleiben zusaetzlich am Vorzeichen erkennbar; die Farbe allein traegt die
Bedeutung nicht (F-DES-05). `--color-accent` ist ein Bedienelement-/Marken-Token;
als Fliesstext auf einer Flaeche `surface-2`/`surface-3` stattdessen
`--color-text-primary` verwenden.

### Kontraste nach WCAG 2.2 AA (F-DES-06)

Rechnerisch geprueft von `frontend/src/styles/contrast.test.ts` (vergleicht
Text gegen Hintergrund und die drei Flaechen). Mindestwerte: Text 4,5:1,
Bedienelemente/grosse Schrift 3:1.

| Vordergrund | Light (bg / s1 / s2 / s3) | Dark (bg / s1 / s2 / s3) |
|---|---|---|
| `text-primary` | 15.94 / 17.26 / 14.97 / 13.52 | 16.73 / 15.20 / 13.49 / 11.44 |
| `text-secondary` | 6.84 / 7.41 / 6.43 / 5.80 | 9.21 / 8.37 / 7.42 / 6.29 |
| `success` | 6.12 / 6.62 / 5.74 / 5.19 | 10.68 / 9.70 / 8.61 / 7.30 |
| `error` | 6.07 / 6.57 / 5.70 / 5.15 | 6.73 / 6.11 / 5.42 / 4.60 |
| `warning` | 6.51 / 7.05 / 6.12 / 5.52 | 11.15 / 10.13 / 8.99 / 7.62 |
| `accent` (Bedienelement, >= 3:1) | 4.78 / 5.18 / 4.49 / 4.06 | 8.22 / 7.47 / 6.63 / 5.62 |
| `on-accent` auf `accent` | 5.18 | 7.63 |
| `line` auf `surface-1` | 1.47 | 1.52 |

Alle Textwerte erreichen mindestens 4,5:1; der Akzent als Bedienelement
mindestens 3:1. Fokusrahmen nutzen `--color-accent` (sichtbar fuer
Tastaturbedienung, F-DES-06).

## 3. Radien (F-DES-03)

| Token | Wert | Verwendung |
|---|---|---|
| `--radius-card` | 1rem (16 px) | Karten und Panels |
| `--radius-control` | 0.75rem (12 px) | Schaltflaechen und Eingabefelder |
| `--radius-sheet` | 1.5rem (24 px) | Bottom-Sheets (obere Kanten) |
| `--radius-pill` | 9999px | Badges, Chips, Filter, Bank-Icons/Avatare (rund) |

Keine eckigen Kanten ausser Tabellen-Trennlinien.

## 4. Flaechen, Tiefe und Abstand (F-DES-04)

Light hebt Karten durch Flaechenfarbe und einen weichen, flachen Schatten ab
(`--shadow-card`); Dark hebt durch hellere Flaechenstufen (`surface-2`,
`surface-3`) ab, `--shadow-card` wird dort auf `none` gesetzt. Innenabstand
mindestens 16 px pro Karte, 12 px Abstand zwischen Karten. Alle Abstaende folgen
dem 4-px-Raster (`--spacing: 0.25rem`).

## 5. Bewegung (F-DES-08)

Uebergaenge fuer Aufklappen, Seitenwechsel und Bottom-Sheets dauern 150-250 ms
(`--duration-fast: 150ms`, `--duration-slow: 250ms`, `--ease-standard`). Bei
`prefers-reduced-motion: reduce` werden die Dauern auf 0 gesetzt und Animationen
unterdrueckt. Beim Laden zeigen Skeletons die spaetere Form (nicht Drehsymbole).

## 6. Touch-Modus (F-MOB-01..04)

Massgeblich ist das Eingabegeraet (`pointer: coarse`), nicht die Breite. In
Komponenten adressiert die Variante `touch:` diese Faelle
(`@custom-variant touch (@media (pointer: coarse))`).

| Token | Wert | Regel |
|---|---|---|
| `--tap-target-min` | 48px | Trefferflaeche je bedienbarem Element (F-MOB-02) |
| `--tap-target-gap` | 8px | Abstand zwischen benachbarten Zielen (F-MOB-02) |
| `--row-height` | 64px | Buchungszeile im Touch-Modus (F-MOB-03) |
| `--account-card-height` | 72px | Kontokarte im Touch-Modus (F-MOB-03) |

Im Touch-Modus steigen `--text-body` und `--text-input` auf 16 px (F-MOB-04,
verhindert Auto-Zoom); der Viewport sperrt den Zoom nicht. Ist ein sichtbares
Element kleiner als 48 px, wird die Trefferflaeche unsichtbar erweitert.

## 7. Symbole (F-DES-07)

Nur Lucide (`lucide-react`), Linien-Symbole mit gleicher Strichstaerke. Keine
gemischten Symbolquellen.

## 8. Komponentenregeln (F-DES-09, F-MOB-09)

- Nur Tokens: keine Literalfarben (`#...`, `rgb(...)` ausser in Token-Definitionen),
  keine Literalradien oder -abstaende in Komponenten.
- Keine Funktion nur per Mouseover (F-MOB-09): bedienbare Elemente sind im
  Touch-Modus immer sichtbar.
- Dark-Mode ueber `.dark` auf `<html>`; Komponenten lesen die `--color-*`-Tokens
  und wechseln dadurch automatisch.
- UI-Texte Deutsch, Bezeichner im Code Englisch.

## 9. Interaktive Komponenten (F-DES-08, F-MOB-06, F-MOB-09, F-MOB-12)

- **Bottom-Sheet** (`components/ui/BottomSheet.tsx`, Radix Dialog): faehrt von
  unten ein (Radius oben `--radius-sheet`), schliesst per Wischen nach unten
  (`SHEET_DISMISS_THRESHOLD_PX` = 96 px), per Escape und ueber die sichtbare
  Schliessen-Schaltflaeche. Der untere Rand folgt `env(safe-area-inset-bottom)`
  (F-MOB-12); der Einfahr-Uebergang nutzt `--duration-slow`/`--ease-standard`.
- **AdaptiveMenu** (`components/ui/AdaptiveMenu.tsx`): Desktop Radix-Dropdown,
  Touch (`pointer: coarse`) dasselbe Menue als Bottom-Sheet; der Ausloeser ist
  immer sichtbar (F-MOB-09). Eintraege mindestens 48 px hoch.
- **Collapsible** (`components/ui/Collapsible.tsx`, Radix): Aufklappen ueber
  `grid-template-rows` von `0fr` auf `1fr` in 150-250 ms, ohne feste Hoehen
  (F-DES-08).
- **Toast/useToast** (`components/ui/Toast.tsx`): Hinweise (`role="status"`) und
  Fehler (`role="alert"`, z. B. 409), automatisches Ausblenden nach 5 s, manuell
  schliessbar; sichere Bereiche unten beachtet (F-MOB-12).
- **useIsTouch** (`components/ui/hooks/useIsTouch.ts`): reaktive Auswertung von
  `(pointer: coarse)` (F-MOB-01); Entscheidungsgrundlage des adaptiven Menues.

Alle Uebergaenge nutzen die Bewegungstokens und entfallen bei
`prefers-reduced-motion` (F-DES-08).

## 10. Verifikation

- `frontend/src/styles/contrast.test.ts` berechnet die Kontrastwerte direkt aus
  `tokens.css` (einzige Quelle) und prueft die Mindestwerte, die Struktur der
  Stufen, die Touch-Masse und die Inter-Auslieferung (F-DES-01..09, F-MOB-01..04).
- `frontend/src/components/ui/BottomSheet.test.ts` prueft die reine
  Wisch-Schwellenlogik des Bottom-Sheets (F-MOB-06).
- Der validate-Block `frontend` fuehrt ESLint, `tsc --noEmit`, Vitest und den
  Produktionsbau aus (`python scripts/validate.py frontend`).

## 11. Kontenliste (F-KTO-01..03, F-UI-01)

Die Kontenliste liegt in `frontend/src/features/accounts/` und ersetzt den
Platzhalter `frontend/src/routes/AccountsPane.tsx` (T-127). Abweichend vom
DoD-Wortlaut zeigt die Karte die **volle** IBAN (Owner-Freigabe 2026-11-29,
Gate T-141), formatiert in Vierergruppen mit `amount-nums` (F-DES-01).

- **AccountsHeader**: Ueberschrift `Konten`, Gesamtsaldo in `--text-total`
  (`Amount` size `total`, F-DES-02) und eine Info-Schaltflaeche, die per
  Klick/Tippen die Zusammensetzung (`AccountTotal`: eingerechnet, nicht
  eingerechnet, Fremdwaehrungen getrennt) erklaert - Desktop als Popover, im
  Touch-Modus als Bottom-Sheet; nie nur per Mouseover (F-KTO-02, F-MOB-06/09).
- **AccountCard**: `BankAvatar`, Name, volle IBAN in Vierergruppen, Zeit des
  letzten Syncs (`Clock`) und Saldo; die aktive Karte traegt den Akzentrand
  (`Card` `active`). Die ganze Karte ist ein Link auf `/konten/{id}`; im
  Touch-Modus mindestens `--account-card-height` (72 px, F-MOB-02/03).
- **GroupCard**: gestapelte Bankkennzeichen (bis drei, dann `+N`), Name,
  Kontenzahl und Summe (Fremdwaehrung getrennt, T-088-Regel); der Kopf ist ein
  Link auf `/gruppen/{id}`, ein eigener Umschalter klappt die Mitglieder auf und
  zu. Der Aufklapp-Zustand liegt je Gruppe unter dem `localStorage`-Schluessel
  `finue.accounts.group.{id}` (F-KTO-03).
- Beim Laden zeigen Skeletons die spaetere Form, ein Ladefehler wird mit
  Klartext und Wiederholung gemeldet (F-DES-08). Der Kopf traegt seit M6 den
  Sync-Anstoss (`SyncButton`, F-SYN-01/02); ein Kontomenue bleibt M7.
- `tests/e2e/test_accounts_pane.py` prueft gegen Demo-Daten Gesamtsaldo, Karten,
  Gruppe auf/zu (mit gemerktem Zustand) und Navigation (Desktop und Mobil).

## 12. Interaktionen M6 (F-SUC, F-SEL, F-SYN, F-IMP, F-EXP, F-CON)

Die M6-Interaktionen liegen in eigenen Merkmalen unter `frontend/src/features/`.
Alle Flaechen nutzen nur Design-Tokens (F-DES-09), Symbole aus Lucide (F-DES-07)
und sind im Touch-Modus mindestens 48 px gross (F-MOB-02).

- **Listen-Toolbar** (`features/toolbar/ListToolbar.tsx`): Suchfeld, Zeitraum,
  Filter (geprueft/abgestimmt/Notiz/Status) und Sortierung; der Ansichtszustand
  liegt in der URL (`features/view/useViewParams.ts`, F-EXP-02). Im Touch-Modus
  oeffnen Filter und Sortierung als Bottom-Sheet (`AdaptiveMenu`, F-MOB-06).
- **Trefferliste** (`features/search/SearchResults.tsx`): flache Liste bei
  Suchbegriff oder abweichender Sortierung (`GET /api/search`, F-SUC-01..03).
- **Auswahl** (`features/selection/`): Kontrollkaestchen je Zeile (F-SEL-01),
  Auswahlleiste (Desktop ueber der Liste, Touch unten fixiert am sicheren Bereich,
  F-SEL-02/F-MOB-12) und Auswahl-Detailbereich mit Summe und Batch-Aktionen
  (F-DET-02/F-SEL-03/F-CON-03).
- **Dialoge**: Export (`features/export/ExportDialog.tsx`, im Touch-Modus
  bildschirmfuellend, F-EXP-01/F-MOB-13), Import-Assistent
  (`features/import/ImportWizard.tsx`, F-IMP-01..07), Sync-Status mit PIN- und
  TAN-Dialog (`features/sync/`, F-SYN-01/02/04/08) und der 409-Konfliktdialog mit
  beiden Staenden (`components/ui/ConflictDialog.tsx`, F-CON-02). Geheimnisse
  (PIN, TAN) werden nie in URL oder Browser-Speicher abgelegt (N-SEC-02).
- **Abstimmung** (`features/reconciliation/ReconciliationSummary.tsx`): Kopf und
  "abgestimmt"-Kennzeichen je Zeile (F-ABS-02..05).

Verifikation: Die Browser-E2E-Tests unter `tests/e2e/m6` (Block `e2e-m6`) decken
die Interaktionen ab; die Kontrastwerte prueft
`frontend/src/styles/contrast.test.ts`.
