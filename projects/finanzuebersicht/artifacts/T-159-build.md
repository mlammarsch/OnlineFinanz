# T-159 M6 E2E Desktop-Fachablauf - Bau- und Verifikationsnotiz

## Umfang

Nur Testcode: `tests/e2e/m6/test_m6_desktop_flow.py` (neu). Keine
Produktivdatei geaendert, keine fremde Datei beruehrt. Der Test nutzt die
bestehende T-142-Infrastruktur (`e2e_server`, `desktop_page`, `demo_data`,
`demo_bank_access`, `allow_conflict_console`, Waechter) und die vorhandenen
Fake-FinTS-Skripte (D8).

## Abgedeckte Schritte (DoD T-159)

Eine Datei, drei Tests, alle gegen den gebauten Stand (Uvicorn, ein Worker D3,
Fake-FinTS D8, Desktop 1440x900 D7):

1. `test_desktop_fachablauf_filter_suche_auswahl_abstimmung_export_reimport`
   - Konto oeffnen (F-UI-01, F-BUC-01)
   - Filter "nicht abgestimmt" ueber den Abstimmungskopf (F-ABS-03/04)
   - Suche ueber das Toolbar-Suchfeld (F-SUC-01)
   - "Alle auswaehlen" (F-SEL-01)
   - "abgestimmt" auf die Auswahl setzen (F-SEL-03, F-ABS-02)
   - Auswahl als Markdown kopieren (F-SEL-03, F-EXP-05)
   - Export CSV der Auswahl (F-EXP-01/02/03)
   - Re-Import **derselben** Datei im Assistenten mit **0 neu**
     (F-EXP-06, F-DUP-02, F-IMP-01/03/04/06)
   - Abstimmungskopf aktualisiert (F-ABS-03, F-CON-01)
   - Bildschirmfotos `artifacts/M6-desktop-{light,dark}.png` (F-UI-02, F-DES-10)
2. `test_batch_sync_text_tan_zweiter_kontext_und_kein_leck` (`script=sync_tan`)
   - Batch-Sync ueber den Kontenkopf mit PIN-Dialog (F-SYN-01/02/07/08)
   - Text-TAN: Dialog in beiden Kontexten, B schliesst nach Antwort in A
     (F-SYN-04, F-UI-07)
   - Leckage-Scan: PIN/TAN nicht in URL, `localStorage`, `sessionStorage`
     (N-SEC-01/02)
3. `test_notiz_konflikt_zweiter_kontext_mit_dialog`
   - Notizkonflikt zwischen zwei Kontexten, Konfliktdialog mit beiden Staenden,
     "Meinen Stand uebernehmen" (F-CON-02, F-ABS-05, F-DET-01)

## Ergebnis

- `uv run pytest tests/e2e/m6/test_m6_desktop_flow.py -m e2e -q` = **3 passed**
  in 23,69 s (< 150 s).
- `uv run ruff format`/`ruff check` der neuen Testdatei: sauber.
- `frontend/dist` war aktueller als `src`; kein Neu-Bau noetig.
- Waechter: keine fremden Anfragen, keine unerwarteten Konsolen-/Seitenfehler
  (der bewusste 409 des Notizkonflikts ist ueber `allow_conflict_console`
  freigegeben, T-130).
- Bildschirmfotos erzeugt: `artifacts/M6-desktop-light.png`,
  `artifacts/M6-desktop-dark.png`.

## Befund

Die TAN wird im Sync-Test ueber den bestehenden Kontenkopf-PIN-Dialog gestartet
und der Job ueber die `POST /api/sync`-Antwort identifiziert (es gibt keinen
GET auf die In-Memory-Job-ID ueber `/api/sync/runs`, das ist das persistente
ImportRun-Protokoll). Kein Produktivfehler; keine Aenderung ausserhalb des
Tests.
