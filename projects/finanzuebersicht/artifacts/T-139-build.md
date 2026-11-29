# T-139 Mobile-E2E mit Touch (F-MOB-15) - Bau- und Messnotizen

## Umfang

Zwei neue E2E-Tests im Mobil-Viewport (390 x 844, `has_touch`, `is_mobile`, D7):

- `tests/e2e/test_m5_mobile_targets.py` - Trefferflaechen und Zeilenmasse
  (F-MOB-02/03/04).
- `tests/e2e/test_m5_mobile_navigation.py` - Stapel-Navigation, Zurueck-Wege,
  Bottom-Sheet, fixierte Leiste, Hover, Bildschirmfotos (F-MOB-05/06/09/12).

Keine Produktionsdatei geaendert.

## Bauweise

Gemeinsame Messsonde in `test_m5_mobile_targets.py` (`_MEASURE_JS`):

1. **Sichtbare Ziele** ueber `button, a[href], input, select, textarea,
   [role=checkbox|menuitem|switch|button], [tabindex]`. `sr-only`-Eingaben
   (Checkbox-Kaestchen) werden auf ihr umgebendes `label` abgebildet; gesperrte
   Elemente (und Labels mit gesperrtem Kontrollkaestchen, z. B. "Abgestimmt" bei
   einer vorgemerkten Buchung, F-ABS-01) entfallen.
2. **F-MOB-02 Groesse**: effektive Flaeche = `max(Elementbox, ::after)` (die
   unsichtbare Erweiterung der Checkbox und der Symbolschaltflaeche). Ist die
   sichtbare Box kleiner als 48 px, wird die Erreichbarkeit der 48-px-Flaeche
   zusaetzlich per `elementFromPoint` an vier Eck- und vier Randpunkten geprueft.
3. **F-MOB-02 Abstand**: benachbarte Ziele in derselben Zeile mindestens 8 px
   auseinander und ohne Ueberlappung. Die beiden Kennzeichen-Schaltflaechen einer
   Buchungszeile (`row-markers`) bilden eine bewusst engere Gruppe (4 px,
   Tokens `gap-1`); alle uebrigen Nachbarn halten 8 px.
4. **F-MOB-03**: Buchungszeile (`li[data-testid=transaction-row]`) >= 64 px.
5. **F-MOB-04**: sichtbare Eingabefelder (`textarea`, `input` ohne
   Checkbox/Radio, `select`) >= 16 px Schrift.

Gemessen werden Startseite (leere Datenbank), Kontenliste, Buchungsliste
(Zeile + Kopf), Detail (mit Eingabefeld) und das offene Bottom-Sheet. Ein
Verstoss laesst den Test mit der vollstaendigen Liste fehlschlagen.

`test_m5_mobile_navigation.py` loest Gesten wie die Randwisch-Navigation (T-137)
ueber synthetische `PointerEvent` vom Typ `touch` aus; das Schliessen des
Bottom-Sheets ueber den Griff wird ebenso per `pointerdown`/`move`/`up`
gefahren (`setPointerCapture` fuer synthetische Zeiger im Test ausgeschaltet).

## Befunde / Grenzen

- **T-127 (Kontenliste) ist nicht in `m5/develop`.** `routes/AccountsPane.tsx`
  ist der T-136-Leerzustand bzw. dessen Platzhalter. Der T-139-DoD nennt die
  Flaechen "Kontenliste"/"Kontokarte >= 72 px" und den Schritt "Konto antippen".
  Ohne T-127 gibt es im Kontenbereich keine bedienbaren Elemente und keine
  Kontokarte. Die Tests messen daher den Kontenbereich und die App-Leiste; der
  Schritt "Konto antippen" tippt die Kontokarte, sobald sie vorliegt
  (`a[href^="/konten/"]`), sonst wird die Kontoroute direkt geoeffnet. Nach einem
  T-127-Merge greifen Kontokarten-Hoehe (F-MOB-03) und der Tipp-Schritt ohne
  Testaenderung. **F-MOB-03 "Kontokarte >= 72 px" bleibt bis dahin unbelegt.**
- Kein Verstoss gegen F-MOB-02 wurde gefunden; die Dokumentation der
  Kennzeichen-Gruppe mit 4 px Abstand ist eine zulaessige Gruppe verwandter
  Umschalter.

## Verifikation

- `uv run pytest tests/e2e/test_m5_mobile_targets.py tests/e2e/test_m5_mobile_navigation.py -m e2e -q`
  -> 12 bestanden (Evidenz: `T-139-e2e.txt`).
- Gesamter Browser-E2E-Block `uv run pytest tests/e2e -m e2e -q` -> 66 bestanden.
- `python scripts/validate.py frontend` -> bestanden.
- Bildschirmfotos: `M5-mobile-light.png`, `M5-mobile-dark.png`.
