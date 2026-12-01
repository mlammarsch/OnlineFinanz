"""Meta-Test: Anforderungs-IDs müssen in den Tests referenziert sein.

Setzt die Review-Checkliste aus AGENTS.md (Abschnitt "Review-Checkliste fuer
verifier": Anforderungs-IDs in Tests referenziert) um. Dieser Test stellt
sicher, dass die nicht-funktionalen Anforderungen aus den Bereichen
Datenhaltung (N-DB), Betrieb (N-OPS) und Sicherheit (N-SEC) sowie die
Abnahme-IDs der Milestones M2 (F-DUP, F-IMP, F-EXP-04/07), M3 (Sync F-SYN,
Auftraege F-AUF-04/05/07, Gleichzeitigkeit F-CON-05), M4 (Konten und Gruppen
F-KTO-01..07/10/11, Buchungsliste F-BUC-01..06, Dublettenauflösung F-DUP-05,
Kennzeichen/Notiz/Abstimmung F-ABS-01..06, Suche F-SUC-01..07, Export
F-EXP-01..07, Gleichzeitigkeit F-CON-01..06, Performance N-PERF-01) und M5
(Design F-DES-01..11, Grundlayout F-UI-01..07, Buchungsliste F-BUC-01..06,
Auftraege F-AUF-01..03/05, Detail F-DET-01, Mobil/Touch F-MOB-01..06/09/12/15)
sowie M6 (Auswahl F-SEL-01..03, Auswahl-Detailbereich F-DET-02)
in mindestens einer echten Testdatei namentlich genannt werden.

M5 ist ein Frontend-Milestone: seine Abnahme-IDs werden in den Vitest-Tests
unter ``frontend/src/**/*.test.ts(x)`` (u. a. ``contrast.test.ts``) sowie in den
Playwright-E2E-Tests unter ``tests/e2e`` referenziert. Die Suche umfasst deshalb
beide Testfamilien.

Die Meta-Testdatei schliesst sich selbst von der Suche aus, damit die Pflicht-IDs
ausschliesslich aus Fachtests stammen und nicht trivial durch die Auflistung in
dieser Datei erfuellt werden.
"""

from pathlib import Path

# Wurzelverzeichnis tests/ (eine Ebene über tests/unit/).
TESTS_DIR = Path(__file__).resolve().parent.parent

# Projektwurzel (zwei Ebenen über tests/unit/); Fundort der Frontend-Vitest-Tests.
REPO_ROOT = TESTS_DIR.parent

# Diese Meta-Testdatei wird von der Suche ausgeschlossen.
SELF = Path(__file__).resolve()

# Pflicht-IDs: nicht-funktionale Anforderungen mit Bezug zu Datenhaltung (N-DB),
# Betrieb (N-OPS) und Sicherheit (N-SEC), die funktionalen Abnahme-IDs des
# Milestones M2 (Dubletten F-DUP, Import F-IMP, Export-Schema F-EXP-04/07), die
# Abnahme-IDs des Milestones M3 (Sync F-SYN-01..11, Auftraege F-AUF-04/05/07,
# Gleichzeitigkeit F-CON-05, Sicherheit N-SEC-01..03) und die Abnahme-IDs des
# Milestones M4 (Konten und Gruppen F-KTO-01..07/10/11, Buchungsliste
# F-BUC-01..06, Dublettenaufloesung F-DUP-05, Kennzeichen/Notiz/Abstimmung
# F-ABS-01..06, Suche F-SUC-01..07, Export F-EXP-01..07, Gleichzeitigkeit
# F-CON-01..06, Performance N-PERF-01) und die Abnahme-IDs des Milestones M5
# (Design-System F-DES-01..11, Grundlayout F-UI-01..07, Auftrags-Vorschau
# F-AUF-01..03/05, Detailbereich F-DET-01, Mobile/Touch F-MOB-01..06/09/12/15).
# Jede muss mindestens einmal als Substring in einer echten Testdatei vorkommen
# (siehe ``_collect_test_sources``: Python-Tests unter tests/ und Frontend-Vitest).
REQUIRED_IDS = (
    "N-DB-01",
    "N-DB-02",
    "N-DB-03",
    "N-DB-04",
    "N-OPS-01",
    "N-OPS-04",
    "N-OPS-05",
    "N-OPS-06",
    "F-DUP-01",
    "F-DUP-02",
    "F-DUP-03",
    "F-DUP-04",
    "F-IMP-01",
    "F-IMP-02",
    "F-IMP-03",
    "F-IMP-04",
    "F-IMP-05",
    "F-IMP-06",
    "F-IMP-07",
    "F-IMP-08",
    "F-EXP-04",
    "F-EXP-07",
    "F-SYN-01",
    "F-SYN-02",
    "F-SYN-03",
    "F-SYN-04",
    "F-SYN-05",
    "F-SYN-06",
    "F-SYN-07",
    "F-SYN-08",
    "F-SYN-09",
    "F-SYN-10",
    "F-SYN-11",
    "F-AUF-04",
    "F-AUF-05",
    "F-AUF-07",
    "F-CON-05",
    # M4: Konten und Gruppen (F-KTO-01..07, F-KTO-10, F-KTO-11).
    "F-KTO-01",
    "F-KTO-02",
    "F-KTO-03",
    "F-KTO-04",
    "F-KTO-05",
    "F-KTO-06",
    "F-KTO-07",
    "F-KTO-10",
    "F-KTO-11",
    # M4: Buchungsliste mit Vormerkungen, Tagessalden, Gruppenansicht (F-BUC-01..06).
    "F-BUC-01",
    "F-BUC-02",
    "F-BUC-03",
    "F-BUC-04",
    "F-BUC-05",
    "F-BUC-06",
    # M4: Aufloesung von Verdachtsdubletten (F-DUP-05).
    "F-DUP-05",
    # M4: Kennzeichen, Notiz, Abstimmung (F-ABS-01..06).
    "F-ABS-01",
    "F-ABS-02",
    "F-ABS-03",
    "F-ABS-04",
    "F-ABS-05",
    "F-ABS-06",
    # M4: Suche (F-SUC-01..07).
    "F-SUC-01",
    "F-SUC-02",
    "F-SUC-03",
    "F-SUC-04",
    "F-SUC-05",
    "F-SUC-06",
    "F-SUC-07",
    # M4: Export CSV/JSON/Markdown und Profile (F-EXP-01..07; F-EXP-04/07 oben).
    "F-EXP-01",
    "F-EXP-02",
    "F-EXP-03",
    "F-EXP-05",
    "F-EXP-06",
    # M4: Gleichzeitigkeit und Konsistenz (F-CON-01..06; F-CON-05 oben).
    "F-CON-01",
    "F-CON-02",
    "F-CON-03",
    "F-CON-04",
    "F-CON-06",
    # M4: Performance bei 100.000 Buchungen (N-PERF-01).
    "N-PERF-01",
    "N-SEC-01",
    "N-SEC-02",
    "N-SEC-03",
    # M5: Design-System (F-DES-01..11). Belegt in frontend/src/styles/contrast.test.ts
    # (F-DES-01..06/08) und tests/unit/test_frontend_review_guard.py (F-DES-07/09);
    # F-DES-10/11 in tests/e2e/test_design_page.py und tests/e2e/test_design_checks.py.
    "F-DES-01",
    "F-DES-02",
    "F-DES-03",
    "F-DES-04",
    "F-DES-05",
    "F-DES-06",
    "F-DES-07",
    "F-DES-08",
    "F-DES-09",
    "F-DES-10",
    "F-DES-11",
    # M5: Grundlayout, Navigation, Theme, Formate (F-UI-01..07).
    "F-UI-01",
    "F-UI-02",
    "F-UI-03",
    "F-UI-04",
    "F-UI-05",
    "F-UI-06",
    "F-UI-07",
    # M5: Auftrags-Vorschau Anzeige (F-AUF-01..03; F-AUF-05 bereits oben).
    "F-AUF-01",
    "F-AUF-02",
    "F-AUF-03",
    # M5: Detailbereich Einzelbuchung (F-DET-01).
    "F-DET-01",
    # M5: Mobile und Touch-Bedienung (F-MOB-01..06/09/12/15).
    "F-MOB-01",
    "F-MOB-02",
    "F-MOB-03",
    "F-MOB-04",
    "F-MOB-05",
    "F-MOB-06",
    "F-MOB-09",
    "F-MOB-12",
    "F-MOB-15",
    # M6: Auswahl (F-SEL-01..03) und Auswahl-Detailbereich (F-DET-02). Die
    # uebrigen M6-Abnahme-IDs (F-ABS-02..05, F-SUC-01..07, F-SYN-01/02/04/05/08/10,
    # F-IMP-01..07, F-EXP-01..05, F-CON-02..04) sind oben bereits als M2..M5-IDs
    # gelistet; F-SEL-01..03 und F-DET-02 kommen mit M6 neu hinzu.
    "F-SEL-01",
    "F-SEL-02",
    "F-SEL-03",
    "F-DET-02",
)


def _collect_test_sources() -> dict[Path, str]:
    """Liest alle Testquellen (Python-Tests und Frontend-Vitest) als utf-8.

    Umfasst die Python-Tests unter ``tests/`` (ohne diese Meta-Datei) und die
    Vitest-Testdateien ``frontend/src/**/*.test.ts``/``*.test.tsx``. Damit werden
    auch die M5-Anforderungs-IDs erfasst, deren Nachweis (Design-Tokens,
    Touch-Masse) in den Frontend-Tests liegt.
    """
    sources: dict[Path, str] = {}
    for path in sorted(TESTS_DIR.rglob("*.py")):
        if path.resolve() == SELF:
            continue
        sources[path] = path.read_text(encoding="utf-8")
    for pattern in ("*.test.ts", "*.test.tsx"):
        for path in sorted((REPO_ROOT / "frontend" / "src").rglob(pattern)):
            sources[path] = path.read_text(encoding="utf-8")
    return sources


def test_alle_pflicht_ids_sind_in_tests_belegt() -> None:
    """Jede Pflicht-ID kommt in mindestens einer echten Testdatei vor."""
    sources = _collect_test_sources()
    assert sources, f"Keine Testdateien unter {TESTS_DIR} gefunden."

    missing = [req_id for req_id in REQUIRED_IDS if not any(req_id in text for text in sources.values())]

    assert not missing, "Folgende Anforderungs-IDs werden in keiner Testdatei unter tests/ referenziert: " + ", ".join(
        missing
    )
