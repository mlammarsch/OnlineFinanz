"""M6-Validierungsstufe: Block ``e2e-m6``, Stufe ``m6`` und M6-E2E-Infrastruktur.

Belegt die T-142-Infrastruktur ohne Fachlogik: ``scripts/validate.py``
registriert die kumulative Stufe ``m6`` mit dem Check ``e2e-m6``; der Block
``e2e-m6`` faehrt die M6-Browser-Tests unter ``tests/e2e/m6`` und der M5-Block
``e2e`` sammelt dieses Verzeichnis per ``--ignore`` nicht mit. Die M6-Fixtures
(``tests/e2e/conftest.py``, ``tests/e2e/app_factory.py``) liefern einen
parametrisierbaren Server (``dev_mode`` an/aus, Fake-FinTS-Skript) und den
Konsolenwaechter mit der opt-in-409-Freigabe.

Anforderungen: D7 (pytest-playwright/Chromium), D8 (Fake-FinTS), F-UI-01
(Startseite laedt), F-UI-05 (Demo-Aktion nur im Entwicklungsmodus), F-MOB-15
(mobile Ansicht), Review-Checkliste AGENTS.md (keine Anfragen an fremde Server).
Es werden keine echten Kontodaten oder Zugangsdaten verwendet.
"""

from __future__ import annotations

import ast
import importlib.util
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATE = REPO_ROOT / "scripts" / "validate.py"
E2E_DIR = REPO_ROOT / "tests" / "e2e"
M6_DIR = E2E_DIR / "m6"


def _load_validate() -> object:
    """Laedt validate.py als Modul (scripts/ ist kein Paket)."""

    spec = importlib.util.spec_from_file_location("validate_m6", VALIDATE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validate = _load_validate()


def _titles(checks: list[tuple[str, object]]) -> list[str]:
    return [title for title, _ in checks]


def test_stage_m6_ist_registriert() -> None:
    """Stufe m6 ist in IMPLEMENTED eingetragen und kumulativ aufrufbar."""

    assert "m6" in validate.IMPLEMENTED
    proc = subprocess.run(
        [sys.executable, str(VALIDATE), "--list", "m6"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_stage_m6_hat_e2e_m6() -> None:
    """STAGE_M6 weist den M6-Browser-E2E-Check aus."""

    titles = _titles(validate.STAGE_M6)
    assert any("M6" in title for title in titles), titles


def test_e2e_m6_block_ist_registriert() -> None:
    """Der BLOCK ``e2e-m6`` ist registriert und enthaelt den M6-E2E-Check."""

    checks = validate.IMPLEMENTED.get("e2e-m6")
    assert checks is not None and len(checks) == 1
    assert "M6" in _titles(checks)[0]
    assert "e2e-m6" in validate.BLOCKS


def test_e2e_block_ignoriert_m6_verzeichnis() -> None:
    """Der M5-Block ``e2e`` sammelt ``tests/e2e/m6`` nicht mit (--ignore)."""

    assert validate.E2E_M6_DIR == "tests/e2e/m6"
    plan = validate._e2e_plan("tests/e2e", ignore_m6=True)
    assert f"--ignore={validate.E2E_M6_DIR}" in plan
    m6_plan = validate._e2e_plan(validate.E2E_M6_DIR)
    assert validate.E2E_M6_DIR in m6_plan
    assert not any(arg.startswith("--ignore") for arg in m6_plan)


def test_m6_infrastrukturdateien_existieren() -> None:
    """Fabrik, Fixture und Smoke-Test der M6-Infrastruktur liegen vor."""

    assert (E2E_DIR / "conftest.py").is_file()
    assert (E2E_DIR / "app_factory.py").is_file()
    assert (M6_DIR / "test_m6_smoke.py").is_file()


def test_conftest_parametrisiert_dev_mode_und_fake_fints() -> None:
    """Die E2E-Fixture bietet dev_mode-Schalter, Fake-Skript und 409-Freigabe."""

    text = (E2E_DIR / "conftest.py").read_text(encoding="utf-8")
    assert "FINUE_DEV_MODE" in text
    assert "FINUE_E2E_SCRIPT" in text
    assert "app_factory" in text
    assert "allow_conflict_console" in text
    assert "demo_bank_access" in text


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
