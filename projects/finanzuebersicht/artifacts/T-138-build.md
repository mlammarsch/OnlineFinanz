# T-138 Bau- und Verifikationsnachweis (M5, E2E Desktop Fachablauf + Layout)

Nur Testcode. Neu: `tests/e2e/test_m5_desktop_flow.py` (4 Tests, `pytest.mark.e2e`).
Keine Produktionsdatei geaendert.

## Inhalt

1. `test_fachablauf_desktop_vom_leeren_bestand` - der komplette Desktop-Ablauf der
   DoD: leere DB -> Startseite (F-UI-05) -> Demo laden (F-UI-05) -> Konto waehlen
   -> Kopf/Vormerkungen/Tagesgruppen (F-BUC-01..03) -> Auftragsbereich aufklappen
   (F-AUF-01/02) -> Buchung oeffnen + Notiz speichern (F-DET-01) -> "geprueft" in
   der Zeile setzen (F-BUC-04, F-ABS-01, F-CON-01) -> zweiter Browserkontext sieht
   die Aenderung ueber den Ereignisstrom ohne Neuladen und ohne zweite Verbindung
   (F-UI-07) -> Gruppenansicht mit Kontokennzeichnung (F-BUC-05).
2. `test_layout_drei_zwei_eine_spalte_f_ui_03` - sichtbare Bereiche bei 1440 /
   1024 / 700 px Breite = 3 / 2 / 1 (F-UI-01, F-UI-03).
3. `test_theme_wahl_bleibt_nach_neuladen_f_ui_02` - Hell/Dunkel umschalten, die
   Wahl ueberlebt das Neuladen (F-UI-02); Bildschirmfotos.
4. `test_deutsche_formate_f_ui_04` - Datum TT.MM.JJJJ, Tagessumme in Klammern,
   Betrag mit gesetztem Vorzeichen und deutschen Trennzeichen (F-UI-04, F-DES-05).

Bestehende Bausteine werden wiederverwendet: die T-122-Fixture (`e2e_server`,
`desktop_page`, `demo_data`, Netzwerk-/Konsolenwaechter), T-126-SSE (Ereignisstrom
`/api/events`), T-131-Virtualisierung (vorgemerkte Zeilen als stabile Zeilen),
T-132-Zeilenmarker, T-134-Gruppenansicht, T-135-Auftragsbereich und
T-136-Leerzustand. Keine M6/M7-Funktion (kein Suchfeld, keine Auswahlleiste, kein
Dialog, kein Auswahlmodus, keine Wisch-Geste).

## Befund (nicht behoben, nur Testcode-Scope)

Die anklickbare Kontenliste (T-127, F-KTO-01..03) liegt zum Zeitpunkt dieses Tasks
**nicht** in `m5/develop`; der Kontenbereich (`routes/AccountsPane.tsx`) zeigt fuer
einen gefuellten Bestand weiter den Platzhalter. Der DoD-Schritt "Konto waehlen"
wird deshalb ueber die Kontoroute `/konten/{id}` ausgefuehrt (deterministisch ueber
`GET /api/accounts`, Konto "Demo Girokonto"). Sobald T-127 gemergt ist, kann der
Schritt durch einen Klick auf die Kontokarte ersetzt werden; die uebrigen Schritte
bleiben unveraendert. Kein Fremd-Scope beruehrt.

## Verifikation (Verifikationsplan, Exit 0)

`uv run pytest tests/e2e/test_m5_desktop_flow.py -m e2e -q` = **4 passed**
(19,58 s, deutlich unter dem DoD-Budget von 120 s). Keine fremden Anfragen und
keine Konsolen-/Seitenfehler (Waechter der Page-Fixture `desktop_page`).

Bildschirmfotos: `projects/finanzuebersicht/artifacts/M5-desktop-light.png` und
`M5-desktop-dark.png` (Desktop 1440x900).

Rohausgabe: `projects/finanzuebersicht/artifacts/T-138-e2e.txt`.
