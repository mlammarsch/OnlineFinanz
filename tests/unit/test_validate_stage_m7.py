"""M7-Validierungsstufe: Block ``e2e-m7``, Stufe ``m7`` und M7-E2E-Infrastruktur.

Belegt die T-162-Infrastruktur ohne Fachlogik: ``scripts/validate.py`` registriert
die kumulative Stufe ``m7`` mit dem Check ``e2e-m7``; der Block ``e2e-m7`` faehrt
die M7-Browser-Tests unter ``tests/e2e/m7``, und die Bloecke ``e2e`` und
``e2e-m6`` sammeln dieses Verzeichnis per ``--ignore`` nicht mit. Zusaetzlich
prueft die Datei die lauf-eigene ``--basetemp``-Isolation und den
Prozessbaum-Abbruch der server-/browserlastigen Bloecke (Improve-Eintrag
T-161/Perf) sowie die Touch-Gesten-Helfer unter ``tests/e2e/m7``.

Anforderungen: D7 (pytest-playwright/Chromium), F-MOB-07/08/10 (Touch-Gesten),
F-MOB-15 (mobile Ansicht), F-UI-01 (Startseite laedt), Review-Checkliste
AGENTS.md (keine Anfragen an fremde Server). Es werden keine echten Kontodaten
oder Zugangsdaten verwendet.
"""

from __future__ import annotations

import ast
import importlib.util
import inspect
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATE = REPO_ROOT / "scripts" / "validate.py"
E2E_DIR = REPO_ROOT / "tests" / "e2e"
M7_DIR = E2E_DIR / "m7"


def _load_validate() -> object:
    """Laedt validate.py als Modul (scripts/ ist kein Paket)."""

    spec = importlib.util.spec_from_file_location("validate_m7", VALIDATE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validate = _load_validate()


def _titles(checks: list[tuple[str, object]]) -> list[str]:
    return [title for title, _ in checks]


def test_stage_m7_ist_registriert() -> None:
    """Stufe m7 ist in IMPLEMENTED eingetragen und kumulativ aufrufbar."""

    assert "m7" in validate.IMPLEMENTED
    proc = subprocess.run(
        [sys.executable, str(VALIDATE), "--list", "m7"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_stage_m7_hat_e2e_m7() -> None:
    """STAGE_M7 weist den M7-Browser-E2E-Check aus."""

    titles = _titles(validate.STAGE_M7)
    assert any("M7" in title for title in titles), titles


def test_e2e_m7_block_ist_registriert() -> None:
    """Der BLOCK ``e2e-m7`` ist registriert und enthaelt den M7-E2E-Check."""

    checks = validate.IMPLEMENTED.get("e2e-m7")
    assert checks is not None and len(checks) == 1
    assert "M7" in _titles(checks)[0]
    assert "e2e-m7" in validate.BLOCKS


def test_e2e_und_m6_block_ignorieren_m7_verzeichnis() -> None:
    """Die Bloecke ``e2e`` und ``e2e-m6`` sammeln ``tests/e2e/m7`` nicht mit (--ignore)."""

    assert validate.E2E_M7_DIR == "tests/e2e/m7"
    plan = validate._e2e_plan("tests/e2e", ignore_m6=True, ignore_m7=True)
    assert f"--ignore={validate.E2E_M6_DIR}" in plan
    assert f"--ignore={validate.E2E_M7_DIR}" in plan

    m6_plan = validate._e2e_plan(validate.E2E_M6_DIR, ignore_m7=True)
    assert f"--ignore={validate.E2E_M7_DIR}" in m6_plan

    m7_plan = validate._e2e_plan(validate.E2E_M7_DIR)
    assert validate.E2E_M7_DIR in m7_plan
    assert not any(arg.startswith("--ignore") for arg in m7_plan)


def test_frische_basetemp_isolation_ist_konfiguriert() -> None:
    """Die server-/browserlastigen Bloecke laufen mit lauf-eigenem ``--basetemp``."""

    text = VALIDATE.read_text(encoding="utf-8")
    assert validate.PYTEST_BASETEMP_PREFIX
    assert "--basetemp={basetemp}" in text
    assert "_terminate_process_tree" in text
    # perf und die E2E-Bloecke nutzen den isolierten Lauf mit Basetemp und Timeout.
    assert "_run_pytest_isolated" in inspect.getsource(validate.check_perf)
    assert "_run_pytest_isolated" in inspect.getsource(validate._run_e2e_files)
    assert "_run_pytest_isolated" in inspect.getsource(validate._run_e2e_block)


def test_per_run_basetemp_wird_nach_dem_lauf_entfernt() -> None:
    """Das lauf-eigene Basisverzeichnis entsteht und wird wieder entfernt."""

    with validate._per_run_basetemp("m7-test") as root:
        assert root.is_dir()
        assert validate.PYTEST_BASETEMP_PREFIX in root.name
        created = root
    assert not created.exists()


def test_m7_infrastrukturdateien_existieren() -> None:
    """Gesten-Modul und Smoke-Test der M7-Infrastruktur liegen vor."""

    assert (M7_DIR / "gestures.py").is_file()
    assert (M7_DIR / "test_m7_smoke.py").is_file()


def test_gestures_modul_traegt_die_helfer() -> None:
    """Das Gesten-Modul exportiert Langdruck, Wischen und Herunterziehen (F-MOB-07/08/10)."""

    text = (M7_DIR / "gestures.py").read_text(encoding="utf-8")
    for marker in ("def long_press", "def swipe_left", "def swipe_right", "def pull_down"):
        assert marker in text, marker
    assert "Input.dispatchTouchEvent" in text


def test_validate_nutzt_nur_standardbibliothek() -> None:
    """validate.py importiert ausschliesslich Module der Standardbibliothek."""

    tree = ast.parse(VALIDATE.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    extern = sorted(r for r in roots if r not in sys.stdlib_module_names)
    assert extern == [], f"Nicht-Standardbibliothek in validate.py: {extern}"
