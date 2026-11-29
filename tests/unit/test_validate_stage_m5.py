"""M5-Validierungsstufe: Block ``frontend``, Browser-E2E-Block ``e2e`` und Marker.

Belegt die T-122-Infrastruktur ohne Fachlogik: ``scripts/validate.py`` registriert
die kumulative Stufe ``m5`` mit den Checks ``frontend`` (T-116) und ``e2e``
(T-122), der Block ``e2e`` ist als eigener BLOCK registriert und faehrt die
Playwright-Tests unter ``tests/e2e``; ``pyproject.toml`` pinnt ``pytest-playwright``,
definiert den Marker ``e2e`` und nimmt ihn per ``addopts`` aus dem Standardlauf.

Anforderungen: D7 (pytest-playwright, Chromium, Desktop 1440x900 und Mobil
390x844 mit Touch), F-UI-01 (Startseite laedt), F-MOB-15 (mobile Ansicht),
Review-Checkliste AGENTS.md (keine Anfragen an fremde Server). Es werden keine
echten Kontodaten oder Zugangsdaten verwendet.
"""

from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATE = REPO_ROOT / "scripts" / "validate.py"
PYPROJECT = REPO_ROOT / "pyproject.toml"
E2E_DIR = REPO_ROOT / "tests" / "e2e"


def _load_validate() -> object:
    """Laedt validate.py als Modul (scripts/ ist kein Paket)."""

    spec = importlib.util.spec_from_file_location("validate_m5", VALIDATE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validate = _load_validate()


def _titles(checks: list[tuple[str, object]]) -> list[str]:
    return [title for title, _ in checks]


def test_stage_m5_ist_registriert() -> None:
    """Stufe m5 ist in IMPLEMENTED eingetragen und kumulativ aufrufbar."""

    assert "m5" in validate.IMPLEMENTED
    proc = subprocess.run(
        [sys.executable, str(VALIDATE), "--list", "m5"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_stage_m5_hat_frontend_und_e2e() -> None:
    """STAGE_M5 weist den Frontend- und den Browser-E2E-Check aus."""

    titles = _titles(validate.STAGE_M5)
    assert any("Frontend" in title for title in titles), titles
    assert any("Browser-E2E" in title for title in titles), titles


def test_e2e_block_ist_registriert() -> None:
    """Der BLOCK ``e2e`` ist registriert und enthaelt den Browser-E2E-Check."""

    checks = validate.IMPLEMENTED.get("e2e")
    assert checks is not None and len(checks) == 1
    assert "Browser-E2E" in _titles(checks)[0]
    assert "e2e" in validate.BLOCKS


def test_e2e_dateien_existieren() -> None:
    """Die Playwright-Infrastruktur und der Smoke-Test liegen unter tests/e2e."""

    assert (E2E_DIR / "conftest.py").is_file()
    assert (E2E_DIR / "test_smoke_ui.py").is_file()


def test_pyproject_e2e_marker_pin_und_addopts() -> None:
    """``e2e`` ist als Marker definiert, aus dem Standardlauf genommen, Pin gesetzt."""

    text = PYPROJECT.read_text(encoding="utf-8")
    assert re.search(r"\bpytest-playwright==\d+\.\d+\.\d+", text), "pytest-playwright nicht gepinnt"
    assert "e2e: Browser-E2E" in text
    assert re.search(r"addopts\s*=.*not e2e", text), "e2e nicht aus dem Standardlauf genommen"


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
