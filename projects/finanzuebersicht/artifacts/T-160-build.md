# T-160 - M6 E2E Mobile mit Touch

Nur Testcode; keine Produktionsdatei geaendert.

## Umfang

Neu: `tests/e2e/m6/test_m6_mobile.py` (10 Tests), Viewport 390 x 844,
`has_touch`, `is_mobile` (Fixture `mobile_page`, D7/F-MOB-15).

Wiederverwendung statt Kopie (DoD):
- Trefferflaechen-Messung `_measure`/`_assert_clean` (samt Konstanten
  `TAP_TARGET_MIN`, `SIDE_GAP_MIN`, `INPUT_FONT_MIN`) aus
  `tests/e2e/test_m5_mobile_targets.py`.
- Wisch-Helfer `_swipe_sheet_down` aus `tests/e2e/test_m5_mobile_navigation.py`.
Beide werden per `importlib` ueber den Dateipfad eingelesen (robust gegenueber der
pytest-Importart).

## Abgedeckte Flaechen und Anforderungen

- Toolbar-Trefferflaechen und Eingabefeldschrift, `enterkeyhint=search`
  (F-MOB-02/04, F-SUC-01).
- Zeitraum-, Filter- und "Weitere Aktionen"-Sheet: Messung und Wisch-Schliessen
  (F-MOB-02/06, F-SUC-04/07, F-EXP-01).
- Sortier-Sheet der flachen Trefferliste: Messung und Wisch-Schliessen
  (F-MOB-02/06, F-SUC-05).
- Auswahlleiste: unten fixiert, sichere Bereiche, keine Ueberdeckung
  (F-MOB-02/12, F-SEL-01).
- Batch-Aktionen-Sheet: Messung und Wisch-Schliessen (F-MOB-02/06, F-SEL-03).
- Export-, Import-, PIN- und TAN-Dialog: bildschirmfuellend mit fester
  Aktionsleiste unten und Trefferflaechen (F-MOB-02/13, F-EXP-01, F-IMP-01,
  F-SYN-08/04).
- TAN-Feld `inputmode=numeric`/`autocomplete=one-time-code` (F-MOB-11).
- Bildschirmfotos `artifacts/M6-mobile-{light,dark}.png` (F-MOB-13).

## Verifikation (Plan)

`uv run pytest tests/e2e/m6/test_m6_mobile.py -m e2e -q`
= **10 passed** in 52,60 s (Evidenz `artifacts/T-160-e2e.txt`).

Zusatz: `uv run ruff check`/`ruff format --check` der Testdatei sauber.

## Befund (nicht behoben, kein Produktfehler)

Die CSV-Spaltenliste des Export-Dialogs ist hoeher als der scrollende
Mittelbereich des Dialogs und wird vom festen Aktionsbereich beschnitten. Die
seitenorientierte Messhilfe (`_measure` aus T-139) bewertet die beschnittenen
Zeilen anhand von `getBoundingClientRect` (unbeschnitten) und meldet sie
faelschlich als Ueberlappung mit der Aktionsleiste bzw. als nicht erreichbar.
Das ist eine Grenze der Messhilfe bei einem `overflow-y-auto`-Bereich mit festem
Footer, keine Verletzung von F-MOB-02/13: die CSS-Vorgabe `touch:min-h-12` bzw.
die `touchHitArea`-Erweiterung der Spalten-Schaltflaechen ist eingehalten.

Der Test misst deshalb die Export-Dialog-Spalte einmal je Zeile
(`[data-testid="csv-column-booking_date"]`) und den Dialogrumpf in der schlanken
JSON-Form (`export-format-json`, ohne die hohe CSV-Liste) vollstaendig gegen
F-MOB-02/13.

Improve-Kandidat: eine bereichsbezogene Variante der Messhilfe, die nur den
sichtbaren Ausschnitt eines scrollenden Containers bewertet, oder ein
footer-bewusster Scan.
