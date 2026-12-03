# API-Konventionen

Verbindliche Konventionen der REST-API der Finanzuebersicht. Grundgeruest und
Guardrail stammen aus T-086; jeder weitere API-Task haelt sich daran.

## Grundlagen

- Alle fachlichen Routen liegen unter `/api`. Die zentrale Registrierung ist
  `backend/finue/api/routes.py`; Folge-Tasks ergaenzen dort je eine Zeile.
- Auth-Naht: jede `/api`-Route ausser `/api/health*` haengt an der Dependency
  `require_user` (`backend/finue/api/deps.py`). In M4 prueft sie noch nichts
  (der Owner kommt ohne Nachweis durch); mit gesetztem `auth_required` liefert
  sie 401. Die echte Anmeldung folgt mit N-SEC-04 in M10 (siehe
  `projects/finanzuebersicht/decisions.md`).
- Betraege gehen als `amount_cents` (ganzzahlig, mit Vorzeichen) plus `currency`
  (ISO 4217, dreistellig gross) ueber die Leitung. Datumswerte sind ISO
  `JJJJ-MM-TT`, Zeitstempel ISO 8601 mit Zeitzone.
- Kein rohes Daten-SQL (N-DB-01); Zugriffe laufen ueber SQLAlchemy.

## Fehlerformat

Jede Fehlerantwort hat die Form:

```json
{ "code": "not_found", "message": "Die angeforderte Ressource wurde nicht gefunden.", "details": {} }
```

- `code`: stabile englische Kennung (Code-Bezeichner), z. B. `not_found`,
  `validation_error`, `conflict`, `payload_too_large`, `unauthorized`,
  `method_not_allowed`, `domain_error`, `internal_error`.
- `message`: deutscher Klartext.
- `details`: Objekt mit maschinenlesbaren Zusatzangaben (`{}` wenn leer).

Statuszuordnung:

| Status | code | Ausloeser |
|---|---|---|
| 401 | `unauthorized` | fehlende Anmeldung (aktiv ab N-SEC-04/M10) |
| 404 | `not_found` | unbekannte Ressource oder Route |
| 405 | `method_not_allowed` | Methode an der Route nicht zulaessig |
| 409 | `conflict` | optimistisches Sperren, Version passt nicht (F-CON-02) |
| 413 | `payload_too_large` | Upload ueber der konfigurierten Grenze |
| 422 | `validation_error` | Schema-/Parameterfehler, deutsch uebersetzt |
| 422 | `domain_error` | Fachfehler aus der Service-Schicht |
| 500 | `internal_error` | unerwarteter Fehler, ohne interne Details (N-SEC-02) |

### 409 mit aktuellem Stand (F-CON-02)

Aendernde Anfragen senden die bekannte Version mit (`VersionedRequest.version`).
Passt sie nicht mehr, antwortet der Server mit 409 und dem aktuellen Stand:

```json
{
  "code": "conflict",
  "message": "Der Datensatz wurde zwischenzeitlich auf einem anderen Geraet geaendert.",
  "details": {},
  "current": { "id": 1, "name": "Giro", "version": 7 }
}
```

`current` ist ein DTO des aktuellen Stands. Die UI zeigt beide Staende und
laesst den Nutzer waehlen.

### Validierungsfehler (422)

```json
{
  "code": "validation_error",
  "message": "Die Anfrage ist ungueltig.",
  "details": { "errors": [ { "field": "limit", "message": "Feld ist erforderlich" } ] }
}
```

Feldmeldungen sind deutsch; der Feldpfad laesst das Ortspraefix (`body`,
`query`, …) weg.

## Paginierung (SPEC F-MCP-11)

Listenantworten nutzen den Umschlag:

```json
{ "items": [ ... ], "next_cursor": "o50" }
```

- `limit`: Standard 50, hoechstens 200 (`api_default_page_size`,
  `api_max_page_size` in `finue/config.py`). Ungueltige Werte sind 422.
- `next_cursor`: undurchsichtiger Cursor der naechsten Seite; `null` am Ende.
  Der Helfer steht in `backend/finue/api/pagination.py`. Die Buchungsliste
  (T-093) nutzt denselben Umschlag und dieselbe `limit`-Pruefung
  (`resolve_limit`), traegt aber einen Keyset-Cursor aus Buchungstag und ID
  (siehe Abschnitt "Buchungsliste").

## Batch-Aktionen (F-CON-03)

Batch-Aufrufe liefern je Eintrag ein Ergebnis; Konflikte brechen den Rest nicht
ab:

```json
{
  "results": [
    { "id": 1, "outcome": "geaendert" },
    { "id": 2, "outcome": "unveraendert" },
    { "id": 3, "outcome": "konflikt", "current": { "id": 3, "version": 9 }, "message": "..." },
    { "id": 4, "outcome": "fehler", "message": "Unbekanntes Konto" }
  ]
}
```

`outcome` ist einer von `geaendert`, `unveraendert`, `konflikt`, `fehler`
(F-CON-03). Die Modelle stehen in `backend/finue/api/conventions.py`. Ein Batch
hat hoechstens `api_max_batch_size` (Standard 1000) Eintraege.

## Aenderungsherkunft

Aenderungen ueber die REST-API tragen die Herkunft `ui` (`REST_ORIGIN` in
`backend/finue/api/conventions.py`, F-ABS-01/02). MCP nutzt `mcp`, der
Datei-Import `import` (siehe `finue/services/export_schema.py`).

## Konten und Gruppen (F-KTO)

Die Fachlogik liegt in `backend/finue/services/accounts.py`; die Router
`backend/finue/api/accounts.py` und `backend/finue/api/groups.py` uebersetzen
nur HTTP. Beide Router bringen ihr `prefix="/api"` und die Auth-Naht selbst mit.

### IBAN-Darstellung (F-KTO-01)

Seit der Owner-Freigabe vom 2026-11-29 zeigt F-KTO-01 die IBAN unmaskiert. Die
**Kontenliste** (`GET /api/accounts`) liefert je Konto die volle `iban` (ohne
Leerzeichen) und zusaetzlich die unveraenderte `iban_masked` fuer bestehende
Nutzer (API-E2E, spaeter MCP); die UI zeigt `iban`. Ohne IBAN sind beide Felder
`null`. Die Maskenregel (nur noch fuer `iban_masked`) bleibt unveraendert: Die
ersten vier Zeichen (Laenderkennung und Pruefziffern) und die letzten vier
Zeichen bleiben sichtbar, alle Zeichen dazwischen werden durch je ein `*`
ersetzt; Leerzeichen werden vorher entfernt. Beispiele:
`DE89370400440532013000` → `DE89**************3000`, `DE12` → `****`. Die
**Detailansicht** (`GET /api/accounts/{id}`) liefert dieselbe volle `iban`
(F-KTO-04). Auch die Kontoliste des FinTS-Anlage-Assistenten
(`POST /api/bank-accesses/{id}/accounts`, Feld `created`) traegt `iban` neben
`iban_masked`.

### Gesamtsaldo und Fremdwaehrung (F-KTO-02)

Die Liste liefert oben den Gesamtsaldo mit seiner Zusammensetzung:

```json
{
  "items": [ ... ],
  "total": {
    "currency": "EUR",
    "amount_cents": 100000,
    "included": [ { "id": 1, "name": "Giro", "currency": "EUR", "amount_cents": 100000 } ],
    "excluded": [ { "id": 2, "name": "Darlehen", "currency": "EUR", "amount_cents": 500000 } ],
    "foreign": [ { "currency": "USD", "amount_cents": 25000, "account_ids": [3] } ]
  },
  "next_cursor": null
}
```

`total.amount_cents` summiert nur die einfliessenden Konten in der Buchwaehrung;
`excluded` sind die Konten mit `include_in_total=false`. Konten in einer anderen
Waehrung werden unter `foreign` **getrennt ausgewiesen und nicht addiert**
(Regel in `projects/finanzuebersicht/decisions.md`). Archivierte Konten zaehlen
nicht mit (F-KTO-06). Dieselbe Regel gilt fuer die Gruppensumme.

### Badge ungepruefter Buchungen (F-KTO-09)

`GET /api/accounts` und `GET /api/groups` liefern je Konto bzw. Gruppe
`unchecked_count`: die Anzahl der Buchungen ohne Kennzeichen "geprueft". Die
Zaehlung liegt in `backend/finue/services/accounts.py`
(`unchecked_counts_by_account`) und erfolgt in **einer** gruppierten Abfrage je
Liste (kein N+1, N-DB-01). Regeln (Herleitung in
`projects/finanzuebersicht/decisions.md`):

- Zusammengefuehrte Buchungen (`merged=true`, F-DUP-04) zaehlen **nicht**.
- Vorgemerkte Buchungen (`status='vorgemerkt'`) zaehlen **mit**, solange sie
  nicht geprueft sind: Sie stehen in der Buchungsliste (F-BUC-02) und tragen
  dasselbe Kennzeichen wie gebuchte Buchungen (F-BUC-04).
- Der Gruppenwert summiert die aktiven Mitgliedskonten (F-KTO-06); archivierte
  Konten und ihre Buchungen zaehlen nicht.
- Eine Aenderung am Kennzeichen "geprueft" loest `transaction.changed` aus
  (T-108, F-CON-04); das Ereignis invalidiert in der UI die Ressourcenwurzeln
  `accounts` und `groups` (`frontend/src/api/events.ts`), sodass das Badge ohne
  Neuladen nachzieht (F-UI-07).

### Endpunkte

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/accounts` | Kontenliste mit Gesamtsaldo; `?archived=true` liefert nur archivierte (F-KTO-01/02/06) |
| POST | `/api/accounts` | Offline-Konto anlegen, `source=datei`, optionaler Ankersaldo (F-KTO-05b) |
| GET | `/api/accounts/{id}` | Kontodetails mit voller IBAN (F-KTO-04) |
| PATCH | `/api/accounts/{id}` | Details pflegen mit `version` (F-KTO-04, F-CON-02) |
| POST | `/api/accounts/{id}/archive` | Archivieren mit `version` (F-KTO-06) |
| POST | `/api/accounts/{id}/restore` | Wiederherstellen mit `version` (F-KTO-06) |
| DELETE | `/api/accounts/{id}?version=n` | Konto loeschen mit vollstaendiger Bereinigung (F-KTO-07) |
| GET | `/api/groups` | Gruppen mit Mitgliedern, Kontenzahl, Summe (F-KTO-03) |
| POST | `/api/groups` | Gruppe anlegen (F-KTO-03) |
| PUT | `/api/groups/order` | Neuordnung als ID-Liste `{"ids": [...]}` (F-KTO-03) |
| PATCH | `/api/groups/{id}` | Umbenennen mit `version` (F-KTO-03, F-CON-02) |
| DELETE | `/api/groups/{id}?version=n` | Loeschen; Konten bleiben mit `group_id=null` (F-KTO-03) |
| GET | `/api/accounts/{id}/reconciliation` | Abstimmungsuebersicht eines Kontos (F-ABS-03) |
| GET | `/api/groups/{id}/reconciliation` | Abstimmungsuebersicht einer Gruppe, Fremdwaehrung getrennt (F-ABS-03) |
| GET | `/api/accounts/{id}/transactions` | Buchungsliste eines Kontos mit Vormerkungen und Tagessalden (F-BUC-01..04) |
| GET | `/api/groups/{id}/transactions` | Buchungsliste einer Gruppe mit Kontokennzeichnung je Zeile (F-BUC-05) |
| GET | `/api/banks` | Banken-Stammdaten auflisten (F-KTO-10) |
| POST | `/api/banks` | Bank anlegen; keine Vorbelegung ohne belegte Quelle (F-KTO-10) |
| GET | `/api/banks/{id}` | Banken-Stammdaten ansehen (F-KTO-10) |
| PATCH | `/api/banks/{id}` | Stammdaten pflegen mit `version` (F-KTO-10, F-CON-02) |
| DELETE | `/api/banks/{id}?version=n` | Bank loeschen; nur ohne Bankzugaenge (F-KTO-10) |
| GET | `/api/accounts/{id}/icon` | Konto-Icon als PNG mit `ETag` (F-KTO-11) |
| PUT | `/api/accounts/{id}/icon?version=n` | Konto-Icon hochladen (PNG/JPEG/WebP) (F-KTO-11) |
| DELETE | `/api/accounts/{id}/icon?version=n` | Konto-Icon entfernen (F-KTO-11) |
| GET | `/api/banks/{id}/icon` | Bank-Icon als PNG mit `ETag` (F-KTO-10/11) |
| PUT | `/api/banks/{id}/icon?version=n` | Bank-Icon hochladen (PNG/JPEG/WebP) (F-KTO-11) |
| DELETE | `/api/banks/{id}/icon?version=n` | Bank-Icon entfernen (F-KTO-11) |
| POST | `/api/banks/{id}/icon/fetch?version=n` | Bank-Icon einmalig von der hinterlegten Website laden (F-KTO-08, N-SEC-05) |

`iban` wird beim Anlegen und Pflegen per Modulo-97-Pruefziffer validiert
(F-KTO-04); `source` ist beim Offline-Konto fest `datei`. Icon-Verweise
(`icon_url`) zeigen auf `/api/accounts/{id}/icon` bzw. `/api/banks/{id}/icon`
(F-KTO-11).

### Abstimmungsuebersicht (F-ABS-03)

Die Fachlogik liegt in `backend/finue/services/reconciliation.py` (MCP nutzt
dieselbe Schicht, D10); der Router `backend/finue/api/reconciliation.py`
uebersetzt nur HTTP. `GET /api/accounts/{id}/reconciliation` liefert:

```json
{
  "account_id": 1,
  "currency": "EUR",
  "opening_balance_cents": 4000,
  "opening_balance_derived": true,
  "reconciled_balance_cents": 8000,
  "unreconciled_count": 1,
  "unreconciled_sum_cents": 2000,
  "balance_cents": 10000,
  "difference_cents": 2000
}
```

Regeln (Herleitung in `projects/finanzuebersicht/decisions.md`):

- `reconciled_balance_cents` = massgeblicher Anfangssaldo plus Summe der
  abgestimmten, gebuchten und **nicht** zusammengefuehrten Buchungen.
- `unreconciled_count`/`unreconciled_sum_cents` = Anzahl und Summe der
  gebuchten, nicht zusammengefuehrten, nicht abgestimmten Buchungen.
- Vorgemerkte Buchungen (`status='vorgemerkt'`) und zusammengefuehrte
  Buchungen (`merged=true`, F-DUP-04) zaehlen in **keiner** Kennzahl mit
  (F-ABS-01/F-ABS-03).
- `difference_cents` = `balance_cents` minus `reconciled_balance_cents`; fehlt
  der Banksaldo (`balance_cents=null`), ist die Differenz `null`.
- `opening_balance_derived` zeigt an, ob der Anfangssaldo aus dem Banksaldo
  abgeleitet wurde (FinTS-Konto ohne Ankersaldo).

`GET /api/groups/{id}/reconciliation` liefert dieselben Felder plus
`group_id`, `member_count` und `foreign` (je Fremdwaehrung ein Aggregat wie
oben). Es zaehlen nur die aktiven Mitglieder; die Summe fuehrt nur die
Buchwaehrung, andere Waehrungen werden unter `foreign` getrennt ausgewiesen und
nicht addiert (T-088-Regel). Der Banksaldo eines Aggregats ist `null`, wenn
mindestens ein Mitglied keinen Banksaldo fuehrt.

### Konto loeschen (F-KTO-07)

`DELETE /api/accounts/{id}?version=n` entfernt das Konto mit vollstaendiger
Bereinigung in **einer** Transaktion: Buchungen samt Notizen und Vormerkungen,
Import-Laeufe mit ihren Fehlern, Termin-/Dauerauftraege, Dublettenentscheidungen
des Kontos und die kontogebundenen Audit-Eintraege. Kontogebundene
Importvorlagen (F-IMP-05) bleiben erhalten und verlieren nur `account_id`
(`null` → kontounabhaengig). Der Bankzugang bleibt bestehen, auch wenn er danach
kein Konto mehr hat: Zugangsdaten werden nie still geloescht. Erfolg ist
`204 No Content` ohne Koerper; das Ereignis `account.deleted` traegt die
Konto-ID. Den vorherigen, verlustfreien JSON-Export (F-EXP-04) bietet die UI im
Bestaetigungsdialog an und prueft ihn im API-E2E (T-106).

Ein veralteter `version`-Wert liefert 409 mit dem aktuellen Konto (`current`).
Laeuft fuer den Bankzugang des Kontos gerade ein Sync, antwortet der Server
ebenfalls 409 mit deutschem Klartext (F-SYN-11); das Konto bleibt unveraendert.
Die Entscheidung zu Audit-Eintraegen und Bankzugang steht in
`projects/finanzuebersicht/decisions.md`.

## Banken-Stammdaten und Icons (F-KTO-10/11)

Die Fachlogik liegt in `backend/finue/services/banks.py` (Stammdaten) und
`backend/finue/services/icons.py` (Verarbeitung und Speicherung); die Router
`backend/finue/api/banks.py` und `backend/finue/api/icons.py` uebersetzen nur
HTTP. Beide bringen ihr `prefix="/api"` und die Auth-Naht selbst mit.

### Banken-Stammdaten (F-KTO-10)

`blz` besteht aus genau acht Ziffern. `fints_url` ist optional und **nur**
per HTTPS erlaubt (N-SEC-05); `website` ist optional und muss ein http(s)-Ziel
mit Host sein. Aenderungen tragen `version` und liefern bei veraltetem Stand 409
mit `current` (F-CON-02). **Es werden keine Banken vorbelegt**: laut SPEC sind nur
Endpunkte mit belegter Quelle zulaessig, und eine solche liegt nicht vor
(`projects/finanzuebersicht/decisions.md`). `DELETE /api/banks/{id}?version=n`
loescht nur, wenn die Bank **keinen Bankzugang** hat; sonst 409 mit deutschem
Klartext und `details.access_count`. Ereignis: `bank.changed` (F-CON-04).

```json
{ "id": 1, "blz": "10000000", "name": "Beispielbank", "website": null,
  "fints_url": "https://fints.example", "has_icon": false, "icon_url": null, "version": 1 }
```

### Icon-Upload (F-KTO-11)

`PUT /api/accounts/{id}/icon?version=n` bzw. `/api/banks/{id}/icon?version=n`
liest die rohen Bildbytes aus dem Anfragekoerper (der deklarierte Content-Type
ist unerheblich). Regeln:

- erlaubt sind PNG, JPEG und WebP; **SVG ist ausgeschlossen** (Skript-Risiko);
- hoechstens **512 KB**, geprueft **vor** dem Dekodieren → sonst 413
  `payload_too_large`;
- Typpruefung am **Inhalt** (Signatur plus Pillow-`verify`); Fremdinhalt → 422
  `domain_error` im Klartext;
- Schutz gegen Dekompressionsbomben ueber eine Pixelgrenze (`MAX_PIXELS`);
- Skalierung auf **128 x 128 px** mit erhaltenem Seitenverhaeltnis, Speicherung
  als **PNG** in `account.icon`/`bank.icon` samt `icon_mime` (also im Backup, kein
  Zusatzverzeichnis im Volume).

`GET` liefert das gespeicherte PNG (`image/png`) mit `ETag`; passt ein
`If-None-Match`, antwortet der Server `304 Not Modified`. Ohne gespeichertes Icon
liefert `GET` 404. Upload und Loeschen pruefen `version` (F-CON-02) und melden
`account.changed` bzw. `bank.changed` (F-CON-04).

### Icon aus dem Web laden (F-KTO-08, N-SEC-05)

`POST /api/banks/{id}/icon/fetch?version=n` laedt das Bank-Icon **einmalig auf
ausdrueckliche Aktion** von der in den Stammdaten hinterlegten Website und
speichert es ueber dieselbe Pipeline wie der Upload. Es gibt **keinen** Abruf
beim Anzeigen. Die Fachlogik liegt in
`backend/finue/services/bank_icon_fetch.py`. Regeln (SSRF-gehaertet):

- nur **https** und nur Port 443; Website-Host aus `website` (F-KTO-10); der
  Hostname wird **IDNA-normalisiert** (Punycode), ein ungueltiger Name wird vor
  dem Netz abgelehnt,
- Reihenfolge: zuerst `<link rel="icon">`/`apple-touch-icon` der Startseite
  **auf demselben Host**, sonst `/favicon.ico`; ein Icon-Link auf einen fremden
  Host wird uebersprungen,
- eine **Gesamt-Deadline von 10 s** fuer den ganzen Abruf (Verbindung,
  Kopfzeilen, Koerper und alle Weiterleitungen); ein langsam troepfelnder
  Antwortstrom kann den einen Worker nicht binden,
- Weiterleitungen hoechstens **3**, ausschliesslich auf den gleichen Host (sonst
  Abbruch), Antwort hoechstens **512 KB**,
- DNS wird selbst aufgeloest, ressourcenbegrenzt (feste Thread-Zahl, begrenzte
  Queue) und mit der verbleibenden Deadline; **jede** aufgeloeste Adresse muss
  oeffentlich sein (kein privates, Loopback-, Link-Local- oder reserviertes
  Netz), und der Transport verbindet auf die gepruefte IP (schuetzt vor
  DNS-Rebinding und bindet SNI/Host-Header an denselben Namen),
- eine ungueltige Adresse (auch fehlerhafte IPv6-Syntax) in Website,
  Weiterleitung oder Icon-Link fuehrt zu einem kontrollierten Fehler bzw. wird
  uebersprungen (nie ein 500),
- die geladenen Bytes laufen durch die Icon-Pipeline (F-KTO-11); Favicons
  duerfen zusaetzlich **ICO** sein, SVG bleibt abgelehnt, gespeichert wird
  **128 x 128 PNG**,
- Fehler im Klartext (`domain_error`): keine Website hinterlegt, Website nicht
  erreichbar (auch bei DNS-Fehlern), kein Bild gefunden, Format abgelehnt; eine
  zu grosse Antwort liefert 413 `payload_too_large`. Der Client-Text enthaelt
  keine Host-, IP- oder Ausnahmedetails.

Die Route prueft `version` (F-CON-02, 409 mit `current`) und meldet wie der
Upload das Ereignis `bank.changed` (F-CON-04). Es kommt kein neuer HTTP-Client
hinzu: der Standard-Transport nutzt die Standardbibliothek. Der Abruf ist nur
zur Bank-Website erlaubt (N-SEC-05).

## Bankzugaenge lesen (F-SYN-01/08)

Die Fachlogik liegt in `backend/finue/services/bank_access.py`; der Router
`backend/finue/api/bank_accesses.py` uebersetzt nur HTTP.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/bank-accesses` | Bankzugaenge mit PIN-Kennzeichen und aktiven FinTS-Konten, paginiert (F-SYN-01/08) |
| POST | `/api/bank-accesses` | Bankzugang anlegen (F-KTO-05a) |
| PATCH | `/api/bank-accesses/{id}` | TAN-Verfahren waehlen mit Versionspruefung (F-KTO-05a, F-CON-02) |
| POST | `/api/bank-accesses/{id}/discover` | Kontenabruf als Job starten (F-KTO-05a, F-SYN-11) |
| POST | `/api/bank-accesses/{id}/accounts` | Gewaehlte FinTS-Konten anlegen (F-KTO-05a) |

`GET /api/bank-accesses` ist paginiert (`limit`, `cursor`) und liefert
`{ items, next_cursor }`. Je Zugang stehen die sicheren Felder:

```json
{
  "id": 1,
  "name": "Erfundene Testbank",
  "bank_id": 1,
  "bank_name": "Erfundene Testbank",
  "blz": "10000000",
  "store_pin": true,
  "has_stored_pin": true,
  "account_ids": [1, 2],
  "version": 3
}
```

- `store_pin` ist die Option aus F-SYN-08 (PIN verschluesselt speichern oder je
  Sync abfragen); `has_stored_pin` meldet nur, **ob** ein Chiffretext vorliegt.
  Braucht ein Zugang eine interaktive PIN (`store_pin = false` oder kein
  gespeicherter Chiffretext), erkennt die UI den PIN-Bedarf vorab (Improve
  T-112).
- `account_ids` sind die IDs der **aktiven FinTS-Konten** des Zugangs
  (`source = 'fints'`, nicht archiviert), also der per Sync erreichbaren Konten
  (F-SYN-02, F-KTO-06).
- `name` ist der Bankname (ein Zugang fuehrt keinen eigenen Namen). **PIN,
  Benutzerkennung und Dialogdaten erscheinen nie** in der Antwort
  (N-SEC-01..03); der Leckagetest der Liste sichert das.

## Bankfehler-Mapping (F-SYN-05/06/09)

Die Fachlogik liegt in `backend/finue/services/bank_errors.py` (CRUD, Vorrang,
Standard-Reset); der Router `backend/finue/api/bank_errors.py` uebersetzt nur
HTTP und bringt `prefix="/api"` sowie `require_user` selbst mit. Der App-Start
legt die mitgelieferten Standardeintraege idempotent an (`seed_defaults` im
Lifespan); nach dem Start sind sie in der Liste enthalten
(`is_default = true`), sodass Reset und F-SYN-06 von Anfang an greifen.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/bank-errors` | Mapping auflisten, Filter `code` und `blz`, paginiert (F-SYN-09) |
| POST | `/api/bank-errors` | eigenen Eintrag anlegen; Scope-Konflikt 409 (F-SYN-09) |
| PATCH | `/api/bank-errors/{id}` | Eintrag pflegen mit Versionspruefung (F-SYN-09, F-CON-02) |
| DELETE | `/api/bank-errors/{id}?version=n` | eigenen Eintrag loeschen; Standard -> 422 (F-SYN-09) |
| POST | `/api/bank-errors/{id}/reset` | Standard auf den mitgelieferten Stand zuruecksetzen (F-SYN-09) |

Ein Eintrag traegt Code, optionale BLZ, Klartext (`message`),
Handlungsempfehlung (`recommendation`), `retryable` (F-SYN-06),
`is_default` (mitgelieferter Standard), `modified` (Standard weicht vom
mitgelieferten Stand ab, dann stellt `reset` ihn wieder her) und `version`:

```json
{ "id": 2, "code": "9800", "blz": null, "message": "Dialog abgebrochen.",
  "recommendation": "Automatisch erneut versuchen ...", "retryable": true,
  "is_default": true, "modified": false, "version": 1 }
```

- **BLZ-Bindung**: `blz = null` gilt bankuebergreifend; ein gesetzter Wert nur
  fuer diese Bankleitzahl. `GET ?blz=<wert>` filtert genau; `GET ?blz=` (leer)
  selektiert die allgemeinen Eintraege. `GET ?code=<wert>` filtert den Code.
- **Vorrang** (F-SYN-09, `resolve_error`): eigener BLZ-Eintrag, eigener
  allgemeiner Eintrag, Standard-BLZ-Eintrag, allgemeiner Standard, sonst der
  Originaltext der Bank (F-SYN-05). Eigene Eintraege haben also Vorrang vor
  Standardeintraegen; BLZ-spezifische vor allgemeinen.
- **Versionspruefung**: `PATCH` und `DELETE` senden `version`; passt sie nicht,
  antwortet der Server 409 mit `current` (F-CON-02).
- **Standard-Scope gesperrt**: bei einem Standardeintrag sind `code` und `blz`
  per `PATCH` nicht aenderbar (422); `message`, `recommendation` und `retryable`
  bleiben editierbar, damit der Reset den mitgelieferten Eintrag zuverlaessig
  wiederherstellt.
- **Scope-Konflikt**: `POST`/`PATCH` auf ein bereits belegtes `(code, blz)`
  liefert 409 mit deutschem Klartext und dem belegenden Eintrag als `current`.
- **Loeschen**: nur eigene Eintraege; ein Standardeintrag liefert 422
  `domain_error` mit "Standardeintraege lassen sich nur zuruecksetzen.".
- **Zuruecksetzen**: `POST .../reset` gilt nur fuer Standardeintraege
  (eigene -> 422) und stellt Klartext, Handlungsempfehlung und `retryable` aus
  `backend/finue/services/bank_error_defaults.py` wieder her (Setz-Semantik,
  Version erhoeht).
- **Keine Geheimnisse**: alle Felder des Mappings sind geheimnisfrei
  (N-SEC-01..03); die API gibt weder PIN, TAN noch Zugangsdaten aus. Ereignis:
  `bank_error.changed` mit **nur** der ID `bank_error` (F-CON-04).

## Buchungsliste (F-BUC-01..06)

Die Fachlogik liegt in `backend/finue/services/transaction_list.py` (MCP nutzt
dieselbe Schicht, D10); der Router `backend/finue/api/transaction_list.py`
uebersetzt nur HTTP. Filter, Zeitraum und Trefferlogik stammen aus
`services/search.py` (T-092); die Tagesgruppen sind immer nach Buchungstag
absteigend (F-BUC-03). Parameter wie bei der Suche: `q`, `period`
(Standard `365`), `from`/`to`, `checked`, `reconciled`, `with_note`, `limit`,
`cursor`. Sortierparameter gibt es nicht, weil die Tagesgruppierung den
Buchungstag absteigend vorgibt.

```json
{
  "head": {
    "scope": "account",
    "id": 1,
    "name": "Girokonto",
    "currency": "EUR",
    "balance_cents": 109500,
    "icon_url": "/api/accounts/1/icon",
    "account_count": 1
  },
  "pending": {
    "items": [],
    "sum_cents": -700,
    "total_count": 1,
    "balance_with_pending_cents": 108800
  },
  "days": [
    {
      "day": "2026-01-12",
      "sum_cents": 2000,
      "balance_end_cents": 109500,
      "transactions": [
        {
          "id": 42,
          "account_id": 1,
          "account_name": "Girokonto",
          "status": "gebucht",
          "origin": "csv",
          "counterparty": "Max Mustermann",
          "purpose": "Miete Januar",
          "amount_cents": 2000,
          "currency": "EUR",
          "has_note": false,
          "checked": false,
          "reconciled": false,
          "version": 1
        }
      ]
    }
  ],
  "next_cursor": "kMjAyNi0wMS0xMjo0Mg"
}
```

Regeln (Herleitung in `projects/finanzuebersicht/decisions.md`):

- `head.balance_cents` ist der aktuelle Saldo (F-BUC-01). FinTS-Konten fuehren
  den uebernommenen Banksaldo; Datei-Konten bilden ihn aus dem Ankersaldo plus
  den gebuchten Betraegen (Ankerregel T-095).
- `pending` (F-BUC-02) enthaelt die vorgemerkten Buchungen mit `sum_cents` und
  dem `balance_with_pending_cents`; der Bereich erscheint nur auf der ersten
  Seite (ohne `cursor`). `total_count` zaehlt alle (gefilterten) Vormerkungen,
  die Liste ist auf 200 Zeilen begrenzt.
- `days` (F-BUC-03) sind nach Buchungstag absteigend gruppiert. `sum_cents` ist
  die Tagessumme der auf der Seite gezeigten Zeilen; `balance_end_cents` ist der
  Saldo am Tagesende und wird rueckwaerts vom aktuellen Saldo berechnet.
  Tagessalden beruecksichtigen **alle** gebuchten, nicht zusammengefuehrten
  Buchungen (auch von einem Filter ausgeblendete) und bleiben damit bei aktivem
  Filter korrekt; zusammengefuehrte Buchungen fehlen immer (F-DUP-04).
- Jede Zeile traegt `id`, `status`, `origin` (Quelle), `counterparty`,
  vollstaendigen `purpose`, `amount_cents`, `has_note` (Notiz-Marker),
  `checked`, `reconciled` und `version` (F-BUC-04).
- Gruppenansicht (F-BUC-05): Zeilen aller aktiven Mitglieder mit
  `account_id`/`account_name` als Kontokennzeichnung. Der Tagessaldo summiert
  nur die Buchwaehrung (Standard EUR, T-088-Regel); Konten anderer Waehrung
  erscheinen als Zeilen, zaehlen aber nicht in den Tagessaldo.
- Paginierung (F-BUC-06) ist Keyset: `next_cursor` traegt Buchungstag und ID;
  der Einstiegs-Tagessaldo einer Folgeseite kommt aus einem SQL-Aggregat ueber
  die juengeren Buchungen, nicht aus einem Python-Vollscan. Ein Buchungstag
  kann sich ueber Seiten erstrecken; der Tagessaldo bleibt dann gleich.
  Ungueltige Cursor und `limit`-Werte liefern 422 (F-CON-02, SPEC F-MCP-11).

## Einzelbuchung: Detail, Kennzeichen, Notiz und Referenz (F-DET-01, F-ABS-01/02/05, F-CON-01/02)

Die Fachlogik liegt in `backend/finue/services/transaction_edit.py` (MCP nutzt
dieselbe Schicht ueber den Parameter `origin`, D10); der Router
`backend/finue/api/transactions.py` uebersetzt nur HTTP.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/transactions/{id}` | Einzelbuchung mit allen Feldern fuer den Detailbereich (F-DET-01) |
| PUT | `/api/transactions/{id}/checked` | "geprueft" setzen (F-ABS-01/02) |
| PUT | `/api/transactions/{id}/reconciled` | "abgestimmt" setzen (F-ABS-01/02) |
| PUT | `/api/transactions/{id}/note` | Notiz ersetzen mit Versionspruefung (F-CON-02, F-ABS-05) |
| POST | `/api/transactions/{id}/note/append` | Notiz atomar anhaengen (F-CON-01, F-ABS-05) |
| PUT | `/api/transactions/{id}/external-ref` | externe Referenz setzen mit Versionspruefung (F-ABS-05, F-CON-02) |
| POST | `/api/transactions/batch` | Batch-Aktion auf eine Auswahl mit Ergebnis je Buchung (F-CON-03, F-ABS-02) |

```json
{
  "id": 42,
  "account_id": 1,
  "account_name": "Girokonto",
  "status": "gebucht",
  "origin": "csv",
  "counterparty": "REWE Markt",
  "counterparty_iban": "DE02120300000000202051",
  "purpose": "Wocheneinkauf",
  "amount_cents": -4883,
  "currency": "EUR",
  "booking_date": "2026-01-10",
  "value_date": "2026-01-09",
  "note": null,
  "checked": true,
  "checked_at": "2026-01-15T09:00:00Z",
  "checked_origin": "ui",
  "reconciled": false,
  "reconciled_at": null,
  "reconciled_origin": null,
  "external_ref": null,
  "merged": false,
  "version": 2,
  "import_run": {
    "id": 7,
    "kind": "csv",
    "status": "erfolgreich",
    "started_at": "2026-01-10T18:00:00Z",
    "finished_at": "2026-01-10T18:00:01Z"
  }
}
```

Regeln (Herleitung in `projects/finanzuebersicht/decisions.md`):

- `origin` ist die Quelle der Buchung (FinTS `fints`, CSV `csv`, JSON `json`);
  `import_run` ist der juengste Import-Lauf des Kontos mit passender Art
  (FinTS -> `sync`, CSV -> `csv`, JSON -> `json`) oder `null`. Der Bestand
  fuehrt (Stand T-108) noch keine direkte Verknuepfung Buchung -> Lauf.
- `checked_at`/`checked_origin` und `reconciled_at`/`reconciled_origin` sind
  Zeitpunkt und Herkunft der letzten Aenderung des jeweiligen Kennzeichens
  (F-ABS-01); die Herkunft ist `ui` (REST), `mcp` oder `import`.
- Der Body der Kennzeichen-Routen ist `{ "value": true|false, "version": n }`.
  `version` ist optional: mitgesendet prueft der Server optimistisch und liefert
  bei einem veralteten Stand 409 mit dem aktuellen Stand im Feld `current`
  (F-CON-02); ohne `version` gilt reine Setz-Semantik.
- Die Kennzeichen werden **gesetzt**, nicht umgeschaltet (F-CON-01): Ein
  bereits gesetzter Wert liefert denselben Stand ohne Versionssprung, ohne
  neuen Zeitstempel, ohne Audit-Eintrag und ohne Ereignis. Eine echte Aenderung
  hebt `version` um 1, schreibt einen Audit-Eintrag (`source` = Herkunft,
  F-MCP-09) und meldet `transaction.changed`.
- Vorgemerkte Buchungen lassen sich **nicht** abstimmen: `PUT .../reconciled`
  mit `value=true` liefert 422 `domain_error` mit Klartext (F-ABS-01). Das
  "geprueft"-Kennzeichen ist auch bei Vormerkungen setzbar.
- Notiz **ersetzen** (`PUT .../note`): Body `{ "text": "..." | null,
  "version": n }`. `version` ist **Pflicht** (ersetzende Aenderung, F-CON-02);
  ein veralteter Stand liefert 409 mit `current`. `null` oder `""` loeschen die
  Notiz. Derselbe Text aendert nichts (kein Versionssprung, kein Audit).
- Notiz **anhaengen** (`POST .../note/append`): Body `{ "text": "..." }`, ohne
  `version`. Das Anhaengen ist eine **atomare** Operation: der Server haengt per
  **einzelner** UPDATE-Anweisung an, nicht per Read-Modify-Write (F-CON-01);
  zwei gleichzeitige Aufrufe verlieren dadurch keinen Text. Trennzeichen ist ein
  **Zeilenumbruch**; ein leerer oder reiner Leerraum-Text liefert 422
  `validation_error`.
- Externe **Referenz** setzen (`PUT .../external-ref`): Body `{ "value": "..."
  | null, "version": n }`, `version` Pflicht (F-CON-02). `null`/`""` loeschen;
  mehr als 255 Zeichen liefern 422 `domain_error` (F-ABS-05).
- Notiz und externe Referenz sind Teil der normalisierten Suchspalte
  (F-SUC-01, F-ABS-05): jede Aenderung baut `search_text` neu. Jede echte
  Aenderung meldet `transaction.changed` (IDs `account`, `transaction`) und
  schreibt einen Audit-Eintrag (`source` = Herkunft, F-MCP-09).

### Batch-Aktion auf eine Auswahl (F-CON-03, F-ABS-02)

`POST /api/transactions/batch` wendet **eine** Aktion auf eine Buchungsauswahl an
und liefert **je Buchung** ein Ergebnis; ein Konflikt oder Fehler eines Eintrags
bricht den Rest nicht ab (F-CON-03). Der Aufruf nutzt je Eintrag genau den Kern
der Einzelrouten (keine zweite Schreibpfad-Logik).

Body:

- `ids`: Liste der Buchungs-IDs (mindestens eine, keine Duplikate; die
  Ergebnisfolge entspricht der Reihenfolge der Anfrage). Hoechstens
  `api_max_batch_size` (Standard 1000) Eintraege.
- `action`: `checked`, `reconciled`, `note_set` oder `note_append`
  (F-ABS-02, F-SEL-03).
- `value`: Zielwert passend zur Aktion — `checked`/`reconciled`: `true|false`;
  `note_set`: Text oder `null` (loescht die Notiz); `note_append`: nichtleerer
  Text.
- `versions` (optional): Abbildung Buchungs-ID → bekannte Version. Wo eine
  Version angegeben ist, prueft der Server optimistisch; ein veralteter Stand
  wird **je Eintrag** als `konflikt` mit dem aktuellen Stand in `current`
  gemeldet (F-CON-02). Ohne Version gilt reine Setz-Semantik.

```json
{ "ids": [42, 43, 44], "action": "checked", "value": true, "versions": { "43": 5 } }
```

Beispielantwort:

```json
{
  "results": [
    { "id": 42, "outcome": "geaendert" },
    { "id": 43, "outcome": "konflikt", "current": { "id": 43, "version": 2, "checked": false },
      "message": "Die Buchung wurde zwischenzeitlich geaendert." },
    { "id": 44, "outcome": "unveraendert" }
  ]
}
```

`outcome` ist `geaendert` (tatsaechlich geaendert), `unveraendert`
(Setz-Semantik, kein Versionssprung), `konflikt` (veraltete Version; `current`
traegt den aktuellen Stand) oder `fehler` (unbekannte Buchung, Abstimmung einer
Vormerkung, Fachfehler; `message` traegt Klartext). Die Aktionen folgen dem Kern
aus T-108/T-109: `checked`/`reconciled` sind Setz-Semantik (idempotent,
F-CON-01), `note_set` ersetzt, `note_append` haengt atomar an (F-CON-01); je
tatsaechlicher Aenderung entstehen ein Audit-Eintrag und `transaction.changed`
(F-MCP-09, F-CON-04).

## Dublettenaufloesung (F-DUP-03/04/05)

Die Fachlogik liegt in `backend/finue/services/duplicate_resolution.py` (MCP
nutzt dieselbe Schicht, D10); der Router `backend/finue/api/duplicates.py`
uebersetzt nur HTTP.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/duplicates` | Offene Verdachtspaare eines Kontos (`account_id`) oder einer Gruppe (`group_id`) mit Vorschlag (F-DUP-03) |
| POST | `/api/duplicates/merge` | Paar zusammenfuehren, mit `versions` fuer beide Buchungen (F-DUP-05, F-CON-02) |
| POST | `/api/duplicates/{decision_id}/undo` | Zusammenfuehren rueckgaengig machen (F-DUP-05) |
| POST | `/api/duplicates/ignore` | Paar als "keine Dublette" speichern (F-DUP-05) |

### Offene Verdachtspaare (F-DUP-03, F-DUP-05)

`GET /api/duplicates` verlangt **genau** einen Bereich (`account_id` **oder**
`group_id`) und listet gebuchte, nicht zusammengefuehrte Buchungen, die zum
selben Konto gehoeren, denselben Betrag tragen, Buchungstage innerhalb von
+/- 2 Tagen haben und einen abweichenden normalisierten Text (Gegenpartei oder
Verwendungszweck) aufweisen. Vormerkungen nehmen nicht teil (F-DUP-04), und
Paare mit einer Entscheidung (`zusammengefuehrt` oder `verworfen`) fehlen; die
Aufloesung erfolgt **nie automatisch** (F-DUP-05).

```json
{
  "items": [
    {
      "account_id": 1,
      "suggested_keep_id": 42,
      "reason": "fints",
      "keep": { "id": 42, "merged": false, "version": 1, "…": "…" },
      "other": { "id": 43, "merged": false, "version": 1, "…": "…" }
    }
  ],
  "next_cursor": null
}
```

`suggested_keep_id` ist die vorgeschlagene bleibende Buchung: `reason` ist
`"fints"` (FinTS vor Datei) oder `"alter"` (sonst die aeltere). `keep`/`other`
tragen die Anzeigefelder und je Buchung `version` (F-CON-02). Paginiert wie alle
Listen (`limit`, `cursor`, SPEC F-MCP-11).

### Zusammenfuehren (F-DUP-05, F-CON-01/02)

`POST /api/duplicates/merge` mit
`{ "keep_id": 42, "other_id": 43, "versions": { "42": 1, "43": 1 }, "external_ref_choice": null }`.
`versions` ist **Pflicht** und traegt fuer **beide** Buchungen die bekannte
Version; passt eine nicht, liefert der Server 409 `conflict` mit dem aktuellen
Stand der betroffenen Buchung als `current`.

- Die bleibende Buchung behaelt alle Bankfelder (Konto, Status, Datum, Betrag,
  Waehrung, Gegenpartei, Zweck, IBAN, Herkunft).
- Die Notizen werden zusammengefuehrt (eigener Text vorne, beigesteuerter Text
  der anderen Buchung mit Herkunftsvermerk `[FinTS]`/`[CSV]`/`[JSON]` in neuer
  Zeile).
- "geprueft"/"abgestimmt" sind gesetzt, wenn sie bei einer gesetzt waren; ein
  bereits gesetztes Kennzeichen der bleibenden Buchung bleibt unveraendert
  (Wert, Zeitpunkt, Herkunft; F-CON-01).
- Die externe Referenz wird uebernommen. Tragen beide eine **verschiedene**
  Referenz, ist `external_ref_choice` **Pflicht** (422 `domain_error` ohne
  gueltige Wahl).
- Die andere Buchung wird nur als `merged=true` markiert und fehlt danach in
  Liste, Suche, Summen, Salden, Abstimmung und Export (F-DUP-04); Fingerprint
  und Vorkommen-Index bleiben belegt.
- Es entstehen eine `DuplicateDecision` (`zusammengefuehrt`) und ein
  Audit-Eintrag (`duplicate_decision`, Aktion `merged`) mit dem Vorher-Stand
  fuer das Rueckgaengigmachen (F-MCP-09). Ereignis: `duplicate.changed`.

### Rueckgaengig (F-DUP-05, F-CON-02)

`POST /api/duplicates/{decision_id}/undo` stellt beide Buchungen exakt wieder
her (Notiz, Kennzeichen mit Zeitpunkt und Herkunft, externe Referenz, `merged`)
und hebt die Entscheidung auf; das Paar erscheint danach wieder als offen unter
`GET /api/duplicates`. Wurde die bleibende Buchung seither geaendert (abweichende
Version), liefert der Server 409 `conflict` mit dem aktuellen Stand als
`current`. Ereignis: `duplicate.changed`.

### Ignorieren (F-DUP-05)

`POST /api/duplicates/ignore` mit `{ "keep_id": 42, "other_id": 43 }` speichert
"keine Dublette" (`DuplicateDecision` `verworfen`) und aendert den Bestand
nicht. Das Paar wird danach weder in der Liste noch nach erneutem Import oder
Sync erneut vorgeschlagen (die Bestandszählung des Imports beruecksichtigt die
Entscheidung). `versions` ist optional; sind Werte enthalten, prueft der Server
optimistisch (F-CON-02). Ereignis: `duplicate.changed`.

## Suche (F-SUC-01..07, F-ABS-04/05)

`GET /api/search` sucht Buchungen ueber den gemeinsamen Baustein
`backend/finue/services/search.py`, den auch die Buchungsliste (T-093) und der
Export (T-097) nutzen (D10: MCP verwendet dieselbe Schicht).

| Parameter | Bedeutung |
|---|---|
| `q` | Suchtext; mehrere Begriffe werden UND-verknuepft, Gross-/Kleinschreibung egal |
| `scope` | `all` (Standard), `account` (dann `account_id`) oder `group` (dann `group_id`) |
| `account_id` / `group_id` | Bereich bei `scope=account` bzw. `group` (F-SUC-03) |
| `period` | `30`, `90`, `365` (Standard), `current_year`, `previous_year`, `all` oder `custom` (F-SUC-04) |
| `from` / `to` | Von-/Bis-Datum (`JJJJ-MM-TT`) fuer `period=custom` |
| `checked` / `reconciled` | `true`/`false`; ohne Angabe "alle" (F-SUC-07, F-ABS-04) |
| `with_note` | nur Buchungen mit Notiz (F-SUC-07) |
| `status` | `gebucht`/`vorgemerkt`; ohne Angabe beide |
| `sort` | `date` (Standard), `amount` oder `counterparty` (F-SUC-05) |
| `direction` | `asc` oder `desc` (Standard) |
| `limit` / `cursor` | Paginierung wie bei allen Listen (SPEC F-MCP-11) |

Betragsbegriffe wie `48,83`, `48.83`, `-48,83` oder `1.234,56` treffen den
Betrag: mit Vorzeichen exakt, ohne Vorzeichen den Absolutwert (F-SUC-02); sie
lassen sich mit Textbegriffen kombinieren. `%` und `_` im Text sind Literale.
Zusammengefuehrte Buchungen (`merged`) fehlen immer (F-DUP-04); `scope=all` und
`scope=group` zaehlen nur aktive Konten (F-SUC-03). Der "heute"-Bezug der
relativen Zeitraeume kommt aus der injizierbaren Uhr in Europe/Berlin (F-SUC-04).
Die externe Referenz (F-ABS-05) liegt in der Suchspalte und ist damit auffindbar.

```json
{
  "items": [
    {
      "id": 12,
      "account_id": 1,
      "booking_date": "2026-05-01",
      "amount_cents": -4883,
      "counterparty": "Max Mustermann",
      "purpose": "Miete",
      "checked": false,
      "reconciled": false,
      "note": null
    }
  ],
  "next_cursor": "o50",
  "total_count": 123,
  "total_cents": -123456
}
```

`total_count` und `total_cents` beziehen sich auf die gesamte gefilterte Menge,
nicht nur die Seite; `total_cents` ist die vorzeichenbehaftete Summe der Treffer
(bei gemischten Waehrungen nur je Konto/Gruppe aussagekraeftig). Ungueltige
Bereiche oder Zeitraeume liefern 422 mit deutschem Klartext.

### Auswahl aufloesen (F-SEL-01, F-CON-02)

`GET /api/search/selection` bezieht sich auf die gesamte gefilterte Liste (die
Schaltflaeche "Alle" der Auswahl, F-SEL-01). Damit die UI nicht alle Seiten
laden muss, liefert die Leseroute alle Treffer eines Filters als schlanke
Eintraege; die Filterbausteine sind dieselben wie bei `GET /api/search`.

| Parameter | Bedeutung |
|---|---|
| Filterfelder | dieselben Suchparameter wie `GET /api/search`: `q`, `scope`, `account_id`, `group_id`, `period`, `from`, `to`, `checked`, `reconciled`, `with_note`, `status` (ohne `sort`, `direction`, `cursor`) |
| `limit` | optionale Obergrenze der Eintraege; Standard und Maximum ist `api_max_batch_size` (F-CON-03) |

```json
{
  "items": [
    {"id": 12, "version": 2, "amount_cents": -4883, "currency": "EUR", "status": "gebucht"}
  ],
  "total_count": 1234,
  "total_cents": -123456,
  "truncated": true
}
```

`items` traegt je Treffer nur ID, Version (F-CON-02), Betrag, Waehrung und
Status. `total_count` und `total_cents` beziehen sich auf die gesamte gefilterte
Menge (nicht auf `items`); `truncated` ist `true`, sobald mehr Treffer
existieren als geliefert werden (die Auswahl "Alle" wird auf die Batch-Grenze
gekuerzt). Zusammengefuehrte Buchungen fehlen (F-DUP-04); ungueltige Bereiche
oder Zeitraeume liefern 422 mit deutschem Klartext. Die Route aendert keinen
Datenbestand.

## Export (F-EXP-01..06)

Die Fachlogik liegt in `backend/finue/services/export.py`, der Router
`backend/finue/api/export.py` uebersetzt nur HTTP. Der Endpunkt aendert keinen
Datenbestand; er nutzt denselben Filterbaustein wie die Suche
(`services/search.py`) und dasselbe JSON-Schema wie der Import (M2,
`docs/schemas/export-v1.schema.json`). CSV-Optionen und Exportprofile kommen aus
`services/export.py` und `services/export_profiles.py` (T-098, F-EXP-03).

| Methode | Pfad | Zweck |
|---|---|---|
| POST | `/api/export` | Buchungen als JSON, Markdown oder CSV exportieren (F-EXP-01..06) |
| GET | `/api/export-profiles` | Gespeicherte CSV-Exportprofile auflisten, Standard zuerst (F-EXP-03) |
| POST | `/api/export-profiles` | CSV-Exportprofil anlegen (F-EXP-03) |
| GET | `/api/export-profiles/{id}` | CSV-Exportprofil ansehen (F-EXP-03) |
| PATCH | `/api/export-profiles/{id}` | CSV-Exportprofil aendern, mit `version` (F-EXP-03, F-CON-02) |
| DELETE | `/api/export-profiles/{id}?version=` | CSV-Exportprofil loeschen, mit `version` (F-EXP-03, F-CON-02) |

Anfragekoerper (die Filterfelder entsprechen `GET /api/search`):

```json
{
  "format": "csv",
  "scope": "account",
  "account_id": 1,
  "period": "365",
  "checked": null,
  "reconciled": null,
  "with_note": false,
  "sort": "date",
  "direction": "asc",
  "profile_id": 1,
  "csv": {"delimiter": ";", "decimal_separator": "comma", "date_format": "TT.MM.JJJJ", "encoding": "utf-8"}
}
```

- `format`: `json` (Standard), `md` oder `csv`.
- `scope`: `all`, `account` (dann `account_id`), `group` (dann `group_id`),
  `search` (freie Suchtreffer ueber `q`) oder `selection` (explizite
  `transaction_ids`, gegen die Grenze gezaehlt).
- Zeitraum und Filter (`q`, `period`, `from`, `to`, `checked`, `reconciled`,
  `with_note`, `status`, `sort`, `direction`) gelten wie bei der Suche
  (F-EXP-02). Zusammengefuehrte Buchungen fehlen immer (F-DUP-04).
- Bei `format="csv"` waehlt `profile_id` ein gespeichertes Profil; `csv`
  ueberschreibt einzelne Optionen. Erlaubt sind Trennzeichen `;`/`,`/Tabulator,
  Dezimalformat `comma`/`point`, Datumsformat `TT.MM.JJJJ`/`JJJJ-MM-TT`,
  Kodierung `utf-8`/`utf-8-sig`/`cp1252`, `columns` (Auswahl und Reihenfolge)
  und `guard_formulas`. Das Standardprofil ist an den Finanzblick-Export
  angelehnt und **unbelegt** (Owner-Beispieldatei fehlt, SPEC Abschnitt 7).

`?download=false` liefert den Koerper ohne `Content-Disposition`; Markdown kommt
dann als `text/plain` fuer die Zwischenablage (sonst `text/markdown`), CSV als
`text/csv`. Im Standard liefert der Server die Datei mit
`Content-Disposition: attachment; filename="<slug>_<von>_<bis>.<ext>"`; der Name
ist ASCII (Umlaute transkribiert), bei Zeitraum `alle` stammt der Zeitraum aus
Minimum/Maximum der exportierten Buchungen (F-EXP-02). Eine Buchungsmenge ueber
`export_max_rows` wird als 413 mit Klartext abgewiesen. Das JSON folgt
`docs/schemas/export-v1.schema.json` (F-EXP-04); der Vorkommen-Index wird darin
1-basiert ausgegeben (der Bestand fuehrt ihn 0-basiert, F-DUP-02).

### CSV-Details (F-EXP-03, F-EXP-06)

- **Spalten** (Auswahl und Reihenfolge ueber `columns`): `booking_date`,
  `value_date`, `counterparty`, `counterparty_iban`, `purpose`, `amount`,
  `currency`, `note`, `checked`, `reconciled`, `external_ref`, `status`,
  `account`. Die deutschen Kopfzeilen stehen in `CSV_COLUMN_LABELS`. In der
  Gruppenansicht wird `account` vorangestellt, wenn nicht schon gewaehlt.
- **Kodierung**: `utf-8` (Standard), `utf-8-sig` (mit BOM) oder `cp1252`. In
  cp1252 nicht darstellbare Zeichen werden mit `?` ersetzt (Regel in
  `decisions.md`).
- **Formel-Injection**: Freitextzellen mit fuehrenden Zeichen `= + - @`, Tabulator
  oder CR werden mit einem Apostroph entschaerft; Betrag und Datum bleiben
  unveraendert. Die Importvorlage "Eigener CSV-Export" macht die Entschaerfung
  beim Re-Import rueckgaengig, sodass der Roundtrip 0 neue Buchungen ergibt
  (F-EXP-06).

### Importvorlage "Eigener CSV-Export" (F-IMP-05, F-EXP-06)

`seed_default_templates` legt vier Standardvorlagen an: N26, Easybank, PayPal
und "Eigener CSV-Export". Letztere passt zum Standardprofil: Semikolon,
`TT.MM.JJJJ`, Dezimalkomma, UTF-8, und mappt die Fingerprint-Felder
(Buchungstag, Wertstellung, Betrag, Waehrung, Gegenpartei, IBAN Gegenpartei,
Verwendungszweck). Ein CSV-Export mit Standardprofil ergibt beim Re-Import ueber
diese Vorlage 0 neue Buchungen.

## Datei-Import und Auftraege (F-IMP-01..08, F-AUF-02/04/05)

Der Import-Assistent nutzt die M2-Services (`services/import_detect.py` fuer die
Erkennung, `import_preview.build_preview`, `import_run.execute_import`,
`import_templates`); die Router `backend/finue/api/imports.py` und
`backend/finue/api/import_templates.py` uebersetzen nur HTTP.

| Methode | Pfad | Zweck |
|---|---|---|
| POST | `/api/import/detect` | Datei hochladen, Format erkennen (CSV/fremdes JSON/eigenes Format), Vorschlaege (F-IMP-01/02/04) |
| POST | `/api/import/preview` | Vorschau je Zeile (neu/vorhanden/Verdachtsdublette) ohne Schreiben (F-IMP-03/06/07) |
| POST | `/api/import/execute` | Import als Lauf mit Protokoll, Herkunft `import` (F-IMP-06) |
| GET | `/api/import-runs` | Sync- und Datei-Laeufe mit Fehlerzeilen, `?account_id=` und `?kind=sync|csv|json` (F-SYN-07) |
| GET | `/api/import-templates` | Vorlagen auflisten; `?account_id=` schlaegt konto-spezifisch vor (F-IMP-05) |
| POST | `/api/import-templates` | Vorlage anlegen (F-IMP-05) |
| GET/PATCH/DELETE | `/api/import-templates/{id}` | Vorlage ansehen/pflegen/loeschen, Aenderung mit `version` (F-IMP-05, F-CON-02) |
| GET | `/api/accounts/{id}/standing-orders` | Auftragsbereich eines Kontos (F-AUF-02/04/05) |
| GET | `/api/standing-orders` | Auftragsbereiche aller FinTS-Konten, paginiert (F-AUF-04/05) |
| GET | `/api/standing-orders/overview?months=N` | Kontouebergreifende Auftrags-Uebersicht mit Monatssummen (F-AUF-06) |

### Ablauf

`POST /api/import/detect` nimmt die **rohe Datei** als Anfragekoerper und
Korrekturwerte als Query (`encoding`, `delimiter`, `decimal_separator`,
`date_format`, `has_header`, `skip_rows`). Die Antwort enthaelt `kind`
(`csv`/`json`/`own_json`), den `csv`-Vorschlag und einen `token`. Die Bytes
liegen danach nur im Arbeitsspeicher unter diesem `token` (TTL
`api_import_upload_ttl_seconds`); Vorschau und Lauf beziehen sie ueber `token`
statt eines erneuten Uploads.

```json
{ "token": "<token>", "account_id": 1, "mapping": {"Datum": "booking_date", "...": "..."} }
```

- `mapping` ist fuer CSV und fremdes JSON Pflicht (F-IMP-03), entfaellt beim
  eigenen Format (F-IMP-04). `template_id` ersetzt `mapping` und `kind` durch
  eine Vorlage; `format` ueberschreibt Kodierung/Trennzeichen/Kopfzeile.
- Eigenes JSON wird ohne Mapping importiert und behaelt Notizen und Kennzeichen
  (F-IMP-07).
- `restore_flags_for_existing` stellt geprueft/abgestimmt vorhandener Zeilen
  wieder her (F-IMP-07).
- Der Lauf traegt den Status `erfolgreich`/`teilweise`/`fehler` mit Zaehlern
  neu/uebersprungen/Verdacht/fehlerhaft (F-IMP-06, F-SYN-07).

### Upload-Speicher

Der Zwischenspeicher (`services/import_uploads.py`) liegt nur im
Arbeitsspeicher, ist auf `DEFAULT_MAX_ENTRIES` Eintraege begrenzt und laeuft
nach der TTL ab (Entscheidung in `decisions.md`). Ein unbekannter oder
abgelaufener Token liefert 422 `domain_error` mit der Bitte um erneuten Upload.

### Auftraege

`GET /api/accounts/{id}/standing-orders` liefert je Konto `available` (mit
`fetched_at` und Zeilen), `unavailable` (mit dem festen Hinweis "Keine
Auftragsdaten von der Bank verfuegbar", F-AUF-05) oder `none` fuer ein
Datei-Konto ohne Bereich. `GET /api/standing-orders` fuehrt nur FinTS-Konten.
Es gibt **keine** schreibende Route unter `standing-orders` (F-AUF-03).

Jede Zeile traegt die Anzeigefelder nach F-AUF-02: Empfaenger, IBAN,
Verwendungszweck, Betrag, Art, Intervall sowie `next_execution`,
`first_execution` und `last_execution` (bei befristeten Auftraegen). Die Zeilen
sind nach `next_execution` sortiert; Auftraege ohne naechste Ausfuehrung stehen
am Ende.

Der Query `horizon_days` waehlt den Vorschauzeitraum fuer den Kopf des
Auftragsbereichs (F-AUF-01): `30` (Standard), `60` oder `90` Tage. Ein anderer
Wert liefert 422 `validation_error`. Der Zeitraum laeuft von "heute"
(Europe/Berlin, N-OPS-06) bis einschliesslich "heute + horizon_days". Im Zustand
`available` traegt die Antwort das Feld `projection`:

```json
{
  "status": "available",
  "fetched_at": "2026-11-29T08:15:00Z",
  "projection": {
    "horizon_days": 30,
    "sum_cents": -363900,
    "count": 4,
    "expected_balance_cents": -286811
  },
  "orders": [ { "id": 1, "kind": "dauerauftrag", "...": "..." } ]
}
```

- `sum_cents` ist die Summe aller Ausfuehrungen im Zeitraum in ganzen Cent. Ein
  Termin- oder Dauerauftrag ist eine ausgehende Zahlung, sein Beitrag ist daher
  negativ (Mockup 1). `count` ist die Zahl der Ausfuehrungen, nicht der Auftraege.
- `expected_balance_cents` ist der aktuelle Kontosaldo plus `sum_cents`.
- Ein Dauerauftrag wird in seinem Intervall hochgerechnet (monatlich,
  quartalsweise, halbjaehrlich, jaehrlich, woechentlich und "alle N Monate"/
  "alle N Wochen"); der Ausfuehrungstag bleibt erhalten und wird auf den
  Monatsletzten geklemmt (31. -> 28./29./30.). Ein befristeter Auftrag endet mit
  `last_execution`; ein Terminauftrag zaehlt genau einmal.
- Bei `unavailable` und `none` fehlt `projection` (F-AUF-05).

### Kontouebergreifende Uebersicht (F-AUF-06)

`GET /api/standing-orders/overview?months=N` liefert die erwarteten
Auftragsausfuehrungen der aktiven FinTS-Konten je Kalendermonat mit Summe pro
Waehrung, rein lesend (F-AUF-03). `months` ist der Zeitraum in Monaten: Standard
`12`, zulaessig `1`..`24`, sonst 422 `validation_error`. Das Fenster beginnt mit
dem laufenden Monat ("heute" aus der Uhr, Europe/Berlin, N-OPS-06) und endet mit
dem letzten Tag des letzten Monats; der erste Eintrag ist der laufende Monat.
Archivierte Konten (F-KTO-06) und Datei-Konten sind ausgenommen. Die Berechnung
baut auf `finue/services/standing_orders.py` (`orders_overview`,
`execution_dates`) auf; die Auftraege aller betrachteten Konten werden in
**einer** Abfrage geladen (kein N+1).

```json
{
  "months": 12,
  "start": "2026-12-02",
  "end": "2027-11-30",
  "items": [
    {
      "month": "2026-12",
      "total_count": 2,
      "totals": [ { "currency": "EUR", "sum_cents": -363900, "count": 2 } ],
      "executions": [
        {
          "account_id": 1,
          "account_name": "Giro",
          "order_id": 4,
          "kind": "dauerauftrag",
          "counterparty": "Vermieter",
          "amount_cents": 120000,
          "currency": "EUR",
          "date": "2026-12-01"
        }
      ],
      "truncated": false
    }
  ]
}
```

- `totals` ist die Summe je Waehrung in ganzen Cent; ein Termin- oder
  Dauerauftrag ist eine ausgehende Zahlung, der Beitrag ist daher negativ
  (Konvention wie F-AUF-01). Fehlt die Auftragswaehrung, gilt die Kontowaehrung.
  Andere Waehrungen werden getrennt ausgewiesen und nicht addiert (T-088-Regel).
- `executions` traegt Konto, Empfaenger, Betrag und Ausfuehrungsdatum (F-AUF-06);
  ein Auftrag ohne Betrag traegt `amount_cents: null` bei und zaehlt 0.
- `total_count` und `totals` decken **alle** Ausfuehrungen des Monats ab; die
  Liste `executions` ist auf `MAX_EXECUTIONS_PER_MONTH` (100) begrenzt.
  `truncated=true` zeigt eine Kuerzung an (begrenzte Zeilenzahl).

## Sync (F-SYN-01/02/04/07/10/11)

Die Fachlogik liegt im `backend/finue/services/sync_service.py` und im
`backend/finue/services/sync_runner.py`; der Router
`backend/finue/api/sync.py` uebersetzt nur HTTP. Der `SyncService` ist ein
Singleton im Service-Container (`app.state.services.sync_service`), der Runner
haelt die Job-Momentaufnahmen und den Waechter (`app.state.services.sync_runner`).

| Methode | Pfad | Zweck |
|---|---|---|
| POST | `/api/sync` | Batch-Sync starten, kehrt sofort mit den Job-IDs zurueck (F-SYN-01/11) |
| POST | `/api/accounts/{id}/sync` | Einzel-Sync eines Kontos starten (F-SYN-02) |
| GET | `/api/sync/jobs/{job_id}` | Status, Kontoergebnisse und offene TAN-Challenge (F-SYN-04/07) |
| POST | `/api/sync/jobs/{job_id}/tan` | TAN annehmen, Dialog fortsetzen; zweite Antwort 409 (F-SYN-04) |
| POST | `/api/sync/jobs/{job_id}/approve-poll` | App-Freigabe erneut abfragen (F-SYN-04) |
| POST | `/api/sync/jobs/{job_id}/cancel` | Lauf abbrechen (F-SYN-10) |
| GET | `/api/sync/runs` | Sync-Protokoll, paginiert und je Konto filterbar (F-SYN-07) |

### Anstoss

`POST /api/sync` nimmt `bank_access_id` (optional), `account_ids` (optional) und
`pin` (optional). Ohne `bank_access_id` startet die Route **je Bankzugang mit
aktiven FinTS-Konten** einen Job; `account_ids` und `pin` sind dann nur bei genau
einem Zugang zulaessig (sonst 422). Mit `bank_access_id` startet genau ein Job;
`account_ids` grenzt ihn auf einzelne Konten ein, `account_ids = null` ist der
Batch aller aktiven FinTS-Konten des Zugangs. Die Antwort ist `202 Accepted`:

```json
{ "jobs": [ { "job_id": "3f2c...", "bank_access_id": 1, "status": "laeuft" } ] }
```

Der Lauf laeuft in einem Hintergrund-Thread des einen Worker-Prozesses (D3); die
Antwort kehrt sofort zurueck. Laeuft fuer einen Zugang bereits ein Job, liefert
der Doppelstart denselben Job (F-SYN-11), ohne einen zweiten Thread zu starten.
`POST /api/accounts/{id}/sync` traegt nur `pin` und antwortet mit genau einem Job;
ein Konto ohne aktives FinTS-Ziel liefert 422 `domain_error`.

### TAN-Ablauf und Zustand (F-SYN-04)

`GET /api/sync/jobs/{job_id}` liefert eine Momentaufnahme aus dem
Arbeitsspeicher des Runners:

```json
{
  "job_id": "3f2c...",
  "bank_access_id": 1,
  "status": "wartet_auf_tan",
  "account_ids": [1],
  "account_results": [
    { "account_id": 1, "status": "laeuft", "import_run_id": 7, "attempts": 0, "message": null }
  ],
  "challenge": "Bitte TAN eingeben: 123456",
  "tan_kind": "text",
  "approval_polls": 0,
  "message": null,
  "started_at": "2026-11-27T14:40:00Z"
}
```

- `status` fuehrt dieselben Werte wie das Sync-Protokoll (`laeuft`,
  `wartet_auf_tan`, `erfolgreich`, `teilweise`, `fehler`, `abgebrochen`,
  `zeitueberschreitung`).
- `challenge` ist der anzuzeigende Text der offenen Abfrage, `tan_kind` ihre Art
  (`text` oder `app`). **Dialogdaten, TAN und PIN sind nie Teil der Antwort**
  (N-SEC-02/03); die eingefrorenen Dialogdaten bleiben im `SyncService`.
- `POST .../tan` nimmt `{"tan": "..."}` und setzt den Text-Dialog fort. Die
  **erste** Antwort gewinnt; ein weiterer Aufruf liefert `409` im Standard-
  Fehlerformat mit dem aktuellen Job als `current` (F-SYN-04, F-CON-02).
- `POST .../approve-poll` fragt eine App-Freigabe erneut ab und zaehlt
  `approval_polls`. Verlangt die Bank eine weitere Freigabe, bleibt der Job
  `wartet_auf_tan`.
- `POST .../cancel` bricht ab (F-SYN-10); ein bereits beendeter Job bleibt
  unveraendert (idempotent).

### Protokoll (F-SYN-07)

`GET /api/sync/runs` listet die Import-Laeufe mit `kind = "sync"`, nach Start
absteigend, paginiert (`limit`, `cursor`) und je Konto filterbar
(`?account_id=`). Die Darstellung entspricht `GET /api/import-runs`, welche
dieselbe Tabelle fuehrt.

### PIN und Leckage (N-SEC-01..03)

Bei `store_pin = false` kommt die PIN im Anfragekoerper (`pin`) und wird nur im
Arbeitsspeicher des Laufs gehalten; bei `store_pin = true` wird der uebergebene
Wert ignoriert. Fehlt bei `store_pin = false` die PIN, antwortet die Route 422
`domain_error` mit dem Klartext "PIN bitte eingeben." (F-SYN-08). PIN, TAN und
Dialogdaten erscheinen in keiner Antwort, keinem Log und keinem Ereignis
(N-SEC-02/03); der Vertragstest und ein eigener Leckagetest sichern das.

### Waechter (5-Minuten-Timeout)

Der Runner startet mit der App einen periodischen Waechter-Thread, der offene
TAN-Dialoge nach fuenf Minuten verwirft (`SyncRunner.check_timeouts` ueber
`SyncService.expire_tan_timeout`); der Lauf wechselt dann auf
`zeitueberschreitung`. Waehrend `wartet_auf_tan` haelt der Lauf weder eine
DB-Session noch eine Verbindung (N-DB-04), damit parallele Schreibvorgaenge
nicht warten.

## Grenzen (config)

Zentral in `backend/finue/config.py`:

- `api_default_page_size` = 50, `api_max_page_size` = 200 (Listen).
- `api_max_batch_size` = 1000 (Batch-Aktionen).
- `api_max_upload_bytes` = 50 MiB (Import-Datei; der Icon-Upload mit 512 KB
  aus F-KTO-11 wird in T-090 separat begrenzt).
- `api_import_upload_ttl_seconds` = 300 (Lebensdauer des Import-Upload-Zwischenspeichers).
- `export_max_rows` = 100000 (Export und Auswahl-ID-Liste, F-EXP-01/02).
- `api_sse_heartbeat_seconds` = 15 (Abstand des Heartbeat-Kommentars im SSE-Strom
  `/api/events`, F-CON-04).
- `api_sse_queue_size` = 256 (gepufferte Ereignisse je SSE-Client; ein Ueberlauf
  liefert `resync` statt Speicherwachstum, F-CON-04).
- `dev_mode` = aus (Entwicklungsmodus; per `FINUE_DEV_MODE` an. Nur dann laedt
  `POST /api/dev/demo` den Demo-Bestand, F-UI-05).

## Ereignisse (F-CON-04)

Aenderungen meldet der In-Prozess-Ereignisbus
(`backend/finue/services/events.py`). Ein Ereignis besteht aus Typ und IDs
(z. B. `transaction.updated` mit `transaction=42`) und traegt **keine**
Geheimnisse und keine Freitextnutzlast (N-SEC-02). Der Bus liegt im
Service-Container (`app.state.services`); die SSE-Route `/api/events` liefert
ihn in T-101 aus. Der Datei-Import meldet `import.finished` (IDs `account` und
`run`) und `transaction.changed` (ID `account`). Der Edit-Kern der Einzelbuchung
(T-108/T-109) meldet `transaction.changed` mit den IDs `account` und
`transaction`, sobald ein Kennzeichen, die Notiz oder die externe Referenz
tatsaechlich wechselt; ein idempotenter Aufruf meldet nichts. Der Sync (T-112)
meldet `sync.status` (IDs `job_id`, `bank_access_id`,
`status`) bei jedem Statuswechsel, `sync.tan_required` (IDs `job_id`,
`bank_access_id`) beim Uebergang nach `wartet_auf_tan` und `sync.tan_answered`
(IDs `job_id`, `bank_access_id`) beim Uebergang von `wartet_auf_tan` nach
`laeuft`. Damit kann jede Sitzung den Job ueber `GET /api/sync/jobs/{job_id}`
laden (F-SYN-04).
Die Ereignisse tragen den Challenge-Text nicht; die UI holt ihn ueber
`GET /api/sync/jobs/{job_id}`. Das Bankfehler-Mapping (T-164) meldet
`bank_error.changed` mit der ID `bank_error` bei Anlegen, Aendern, Loeschen und
Zuruecksetzen (F-SYN-09).

### Endpunkt `/api/events` (F-CON-04, T-101)

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/events` | Alle Aenderungsereignisse als Server-Sent Events an alle Sitzungen (F-CON-04) |

Der Endpunkt liefert den Strom als `text/event-stream` ohne Zwischenspeicherung
(`Cache-Control: no-cache`, `X-Accel-Buffering: no`). Jedes Ereignis ist ein
SSE-Rahmen mit fortlaufender `id`, dem Ereignistyp im Feld `event` und der
JSON-Nutzlast `data` aus Typ und IDs (`Event.as_dict`):

```
id: 7
event: transaction.changed
data: {"type":"transaction.changed","ids":{"account":1,"transaction":42},"occurred_at":"2026-11-27T14:40:00+00:00"}
```

Regeln (Herleitung in `projects/finanzuebersicht/decisions.md`, T-101):

- **Auth-Naht**: wie jede `/api`-Route ausser `/api/health*` (N-SEC-04); mit
  `auth_required` antwortet die Route 401.
- **Heartbeat**: ohne Ereignisse sendet der Server alle
  `api_sse_heartbeat_seconds` (Standard 15 s) den Kommentar `: keepalive`.
- **Fortlaufende ID**: jede Verbindung sieht dieselbe monotone Ereignis-ID;
  zwei Clients erhalten dasselbe Ereignis mit derselben `id`.
- **`Last-Event-ID`**: Sendet der Client den Kopf, liefert der Server die
  fehlenden Ereignisse aus einem begrenzten Ringpuffer nach. Ist der Stand
  nicht mehr nachlieferbar (ID zu alt, Server-Neustart oder unbekannt), folgt
  ein `resync`-Ereignis; die UI laedt dann die betroffenen Daten neu (F-UI-07).
- **Ueberlauf**: Die Warteschlange je Client ist auf `api_sse_queue_size`
  begrenzt. Ein langsamer Client erhaelt bei Ueberlauf ein `resync` statt
  Speicherwachstum.
- **Disconnect**: Beim Verbindungsende meldet der Server die Verbindung ab; es
  bleibt kein Listener zurueck.
- **Leitung**: Die Route haelt keine DB-Session offen und arbeitet mit dem einen
  Worker-Prozess (D3). Der Bus ist in-process; bei mehreren Worker-Prozessen
  erreichten Ereignisse nur den jeweils publizierenden Prozess.

Die Nutzlast traegt nur Typ und IDs; PIN, TAN und Dialogdaten erscheinen nie
(N-SEC-02/03). Den Challenge-Text einer offenen TAN-Abfrage holt die UI ueber
`GET /api/sync/jobs/{job_id}`.

## Sitzungen (F-CON-06)

Die Fachlogik liegt in `backend/finue/services/sessions.py`, der Router
`backend/finue/api/sessions.py` uebersetzt nur HTTP. Beide Routen haengen an der
Auth-Naht. Die **Anlage** einer Sitzung gehoert zur Anmeldung (N-SEC-04, M10);
bis dahin werden Sitzungszeilen in Tests direkt erzeugt.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/sessions` | Aktive Sitzungen mit Geraet/Browser und letztem Zugriff, paginiert (F-CON-06) |
| DELETE | `/api/sessions/{id}` | Einzelne Sitzung abmelden, idempotent (F-CON-06) |

```json
{
  "items": [
    {
      "id": 2,
      "device": "Firefox auf Windows",
      "last_seen_at": "2026-05-01T09:15:00Z",
      "expires_at": "2026-05-01T21:15:00Z",
      "current": false
    }
  ],
  "next_cursor": null
}
```

- "Aktiv" heisst: `expires_at` liegt nach dem aktuellen Zeitpunkt (N-SEC-04);
  abgelaufene Sitzungen erscheinen nicht. Die Liste ist nach `last_seen_at`
  absteigend sortiert (zuletzt genutzte zuerst) und paginiert wie alle Listen
  (SPEC F-MCP-11).
- `device` ist der aus dem User-Agent vereinfachte Text `Browser auf System`
  (F-CON-06); ein fehlender oder unbekannter User-Agent ergibt
  `"Unbekanntes Geraet"`.
- `current` kennzeichnet die Sitzung der laufenden Anfrage. Sobald eine
  Anmeldung existiert (N-SEC-04, M10), traegt sie `true`; in M4 (keine
  Anmeldung) ist das Kennzeichen ueberall `false`.
- `DELETE /api/sessions/{id}` entfernt die Sitzung und ist **idempotent**: ein
  unbekanntes oder bereits abgemeldetes `id` antwortet ebenfalls `204 No
  Content`.
- `token_hash` verlaesst das Backend nie: die DTOs tragen nur ID, Geraetetext
  und Zeitpunkte; es wird nichts protokolliert (N-SEC-02).

## Entwicklungsmodus und App-Info (F-UI-05, F-DES-10)

Die Fachlogik liegt in `backend/finue/services/dev.py`, der Router
`backend/finue/api/dev.py` uebersetzt nur HTTP. Beide Routen haengen an der
Auth-Naht. Der Entwicklungsmodus ist eine Server-Einstellung
(`dev_mode`, per `FINUE_DEV_MODE`, Standard aus); das Frontend fragt ihn ueber
`GET /api/app-info` ab (nicht ueber `import.meta.env`), damit die E2E-Tests den
Produktionsbuild gegen einen Server im Entwicklungsmodus fahren koennen.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/app-info` | Version, Entwicklungsmodus und Kontenvorhandensein ohne Geheimnisse (F-UI-05) |
| POST | `/api/dev/demo` | Demo-Bestand im Entwicklungsmodus laden; 404 ohne Modus, 409 bei vorhandenen Konten (F-UI-05) |

`GET /api/app-info` liefert nur drei Felder und keine Geheimnisse (N-SEC-02):

```json
{ "version": "0.1.0", "dev_mode": false, "has_accounts": true }
```

- `version` stammt aus `finue.__version__` (nicht dupliziert).
- `dev_mode` spiegelt die Server-Einstellung `dev_mode`.
- `has_accounts` ist wahr, sobald mindestens ein Konto existiert (aktiv oder
  archiviert); die Startseite zeigt darauf ihren Leerzustand (F-UI-05).

`POST /api/dev/demo`:

- Ausserhalb des Entwicklungsmodus antwortet die Route **404** (`not_found`) mit
  Klartext; die Route ist dann nicht nutzbar.
- Existieren bereits Konten, antwortet die Route **409** (`conflict`) mit
  Klartext und legt nichts an; der Demo-Bestand ist nur fuer eine leere
  Datenbank gedacht.
- Sonst laedt die Route den Demo-Bestand ueber `finue.demo.seed_demo`
  (rein erfundene Daten, N-OPS-01) und antwortet **201** mit den IDs der neuen
  Konten: `{ "accounts": [1, 2, 3] }`.
- Fuer jedes angelegte Konto meldet der Aufruf das Ereignis
  `account.changed` mit der ID `account` (F-CON-04); die UI laedt daraufhin die
  Kontenliste neu.

## Statusseite und Quittierung (F-UI-08, F-SYN-07, F-CON-06)

Die Fachlogik liegt in `backend/finue/services/status.py`; der Router
`backend/finue/api/status.py` uebersetzt nur HTTP. Die Statusseite (Einstellungen
-> Status) fasst zusammen, was der Bestand ueber Sync, offene Fehler und aktive
Sitzungen hergibt.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/status` | Letzter Sync je Bankzugang, offene Fehler, aktive Sitzungen (F-UI-08) |
| POST | `/api/status/errors/{run_id}/acknowledge` | Einen offenen Fehler quittieren (idempotent, F-UI-08) |
| POST | `/api/status/errors/acknowledge-all` | Alle offenen Fehler quittieren (idempotent, F-UI-08) |

`GET /api/status` antwortet mit einem Objekt (kein Listenumschlag):

```json
{
  "bank_accesses": [
    {
      "id": 1,
      "name": "Erfundene Testbank",
      "bank": "Erfundene Testbank",
      "last_sync_at": "2026-12-02T08:00:00Z",
      "last_status": "fehler",
      "error_code": "9800",
      "message": "Die Bank meldet einen wiederholbaren Fehler."
    }
  ],
  "open_errors": [
    {
      "run_id": 7,
      "account_id": 1,
      "kind": "sync",
      "status": "fehler",
      "started_at": "2026-12-02T08:00:00Z",
      "finished_at": "2026-12-02T08:00:05Z",
      "failed_count": 1,
      "message": "Sync fehlgeschlagen.",
      "error_code": "9800"
    }
  ],
  "unacknowledged_count": 1,
  "sessions": [
    { "id": 1, "device": "Firefox auf Windows", "last_seen_at": "2026-12-02T08:01:00Z",
      "expires_at": "2026-12-02T20:01:00Z", "current": false }
  ]
}
```

- `bank_accesses` traegt je Zugang den Anzeigenamen (der Bankname; ein Zugang
  fuehrt keinen eigenen Namen), die Bank, den letzten Sync-Zeitpunkt, den
  letzten Sync-Status nach F-SYN-07 sowie Fehlercode und Klartext des letzten
  Laufs. **Keine** Benutzerkennung, **kein** PIN-Chiffretext, **keine**
  Dialogdaten (N-SEC-02).
- `open_errors` sind fehlgeschlagene oder teilweise Laeufe **ohne Quittierung**,
  jüngste zuerst. `unacknowledged_count` zaehlt **alle** offenen Fehler; die
  Liste ist per `limit` begrenzt (Standard 50, maximal `api_max_page_size`,
  SPEC F-MCP-11).
- `sessions` entspricht `GET /api/sessions` (F-CON-06): `device`, letzter
  Zugriff und `current`. Das Feld ist ebenfalls per `limit` begrenzt.
- **Nicht** Teil der Antwort: Backup-Jobs (M8) und MCP-Tokens (M9). M8 und M9
  ergaenzen diese Abschnitte (Entscheidung in `decisions.md`).

`POST /api/status/errors/{run_id}/acknowledge` setzt `acknowledged_at`
(Setz-Semantik, F-CON-01) und ist **idempotent**:

```json
{ "run_id": 7, "acknowledged_at": "2026-12-02T08:05:00Z", "already_acknowledged": false }
```

- Ein unbekannter Lauf oder ein Lauf, der kein offener Fehler ist (z. B.
  `erfolgreich`, `abgebrochen`, `zeitueberschreitung`), liefert **404**
  (`not_found`); ein wiederholter Aufruf liefert **kein** 409, sondern denselben
  Stand mit `already_acknowledged: true`.
- `POST /api/status/errors/acknowledge-all` quittiert alle offenen Fehler in
  einer Transaktion und antwortet `{ "acknowledged": 2, "unacknowledged_count": 0 }`
  (ein zweiter Aufruf liefert `acknowledged: 0`).
- Bei einer tatsaechlichen Quittierung meldet die Route das Ereignis
  `status.changed` (F-CON-04); derselbe Ereignistyp erscheint bei einem neuen
  Fehllauf aus Sync oder Datei-Import, damit die Statusanzeige ohne Neuladen
  nachzieht.

## Vertragstest

`tests/unit/test_api_contract.py` ist die Guardrail: jede schreibende Route
braucht einen Eintrag in der Vertragstabelle mit Art
(`version`/`setzen`/`anlegen`/`aktion`) und Begruendung, jede lesende
Listenroute den Parameter `limit` (die Pflicht gilt nur fuer die GET-Route, ein
POST auf demselben Pfad nicht), jede `/api`-Route die Auth-Naht. Unbekannte
Routen und veraltete Eintraege machen den Test rot. Jeder API-Task erweitert die
Tabelle.
