#!/usr/bin/env python3
"""Deterministisches Pruefskript fuer Finanzuebersicht.

Aufruf: python scripts/validate.py [--list] <stufe>
Exit 0 nur, wenn alle Pruefungen der Stufe bestehen. Nicht umgesetzte Stufen enden mit Exit 1
("Stufe nicht implementiert"), nie stillschweigend mit Erfolg. Nur Standardbibliothek.
Stufen m<n> sind kumulativ: m4 prueft auch m0 bis m3.
--list <stufe> gibt Pruefungen ohne Ausfuehrung aus (Exit 0).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
PROJECT_ID = "finanzuebersicht"

MILESTONES = [f"m{i}" for i in range(0, 11)]
BLOCKS = [
    "lint",
    "types",
    "unit",
    "integration",
    "roundtrip",
    "smoke",
    "perf",
    "e2e",
    "e2e-m6",
    "e2e-m7",
    "api-e2e",
    "mcp",
    "concurrency",
    "backup",
    "docker",
    "frontend",
]

REQUIRED_FILES = [
    "SPEC.md",
    "initialPrompt.md",
    "AGENTS.md",
    "CLAUDE.md",
    "hx.py",
    ".gitignore",
    ".claude/settings.json",
    ".claude/agents/finanzuebersicht-lead.md",
    ".claude/skills/finanzuebersicht-fints/SKILL.md",
    ".claude/skills/finanzuebersicht-fints/references/fints.md",
    ".claude/skills/finanzuebersicht-fints/references/banken.md",
    ".claude/skills/finanzuebersicht-fints/references/csv.md",
    ".claude/skills/finanzuebersicht-fints/references/dubletten.md",
    "scripts/validate.py",
    f"projects/{PROJECT_ID}/decisions.md",
    f"projects/{PROJECT_ID}/plan.md",
    f"projects/{PROJECT_ID}/handoff.md",
    f"projects/{PROJECT_ID}/status.md",
]

# Ueberschriften bzw. Stichworte, die AGENTS.md enthalten muss (Abschnitt 0.2).
AGENTS_SECTIONS = [
    "Ziel, Umfang, Nicht-Ziele",
    "Stack",
    "Verzeichnisstruktur",
    "Abweichungen vom globalen Harness",
    "Sicherheitsregeln",
    "Risikostufen",
    "Review-Checkliste",
    "Konventionen",
    "## Harness",
]

Result = tuple[bool, str]

# Jeder '# type: ignore[...]' unter backend/ muss eine nachgestellte Begruendung
# tragen (T-084, verhindert undokumentierte/pauschale ignores, siehe T-041).
TYPE_IGNORE_RE = re.compile(r"#\s*type:\s*ignore(?:\[[^\]]*\])?")
TYPE_IGNORE_REASON_RE = re.compile(r"#\s*type:\s*ignore(?:\[[^\]]*\])?\s+#\s*\S")


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def check_required_files() -> Result:
    missing = [f for f in REQUIRED_FILES if not (ROOT / f).is_file()]
    return (not missing, "fehlend: " + ", ".join(missing) if missing else f"{len(REQUIRED_FILES)} Dateien vorhanden")


def check_skill_frontmatter() -> Result:
    path = ROOT / ".claude/skills/finanzuebersicht-fints/SKILL.md"
    if not path.is_file():
        return False, "SKILL.md fehlt"
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return False, "Frontmatter fehlt"
    fields: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, _, val = line.partition(":")
            fields[key.strip()] = val.strip()
        elif line.strip():
            return False, f"Frontmatter nicht einzeilig: {line[:40]!r}"
    errors = []
    if fields.get("name") != "finanzuebersicht-fints":
        errors.append("name != Ordnername")
    desc = fields.get("description", "")
    if not desc:
        errors.append("description fehlt")
    elif desc in ("|", ">", "|-", ">-"):
        errors.append("description ist Blockskalar")
    elif len(desc) > 1024:
        errors.append(f"description zu lang ({len(desc)})")
    else:
        for trigger in ("FinTS", "TAN", "Sync", "CSV", "JSON", "Markdown", "Dubletten", "Bankfehler"):
            if trigger.lower() not in desc.lower():
                errors.append(f"Ausloeser fehlt: {trigger}")
    return (not errors, "; ".join(errors) if errors else f"gueltig (description {len(desc)} Zeichen)")


def check_agents_sections() -> Result:
    text = read("AGENTS.md")
    missing = [s for s in AGENTS_SECTIONS if s not in text]
    return (
        not missing,
        "fehlende Abschnitte: " + ", ".join(missing) if missing else "alle Pflichtabschnitte vorhanden",
    )


def check_settings() -> Result:
    try:
        cfg = json.loads(read(".claude/settings.json"))
    except (OSError, ValueError) as exc:
        return False, f"settings.json nicht lesbar: {exc}"
    perms = cfg.get("permissions", {})
    allow, deny = set(perms.get("allow", [])), set(perms.get("deny", []))
    need_allow = {
        "Bash(python hx.py *)",
        "PowerShell(python hx.py *)",
        "PowerShell(uv run *)",
        "PowerShell(uv sync*)",
        "PowerShell(npm run *)",
        "PowerShell(git add *)",
        "PowerShell(git commit *)",
    }
    need_deny = {
        "Read(./.env)",
        "Read(./.env.*)",
        "Read(**/*.pem)",
        "Read(**/*.key)",
        # git push ist bewusst nicht mehr gesperrt (Owner-Entscheidung); docker push bleibt gesperrt.
        "Bash(docker push*)",
        "PowerShell(docker push*)",
    }
    errors = [f"allow fehlt: {r}" for r in sorted(need_allow - allow)] + [
        f"deny fehlt: {r}" for r in sorted(need_deny - deny)
    ]
    return (not errors, "; ".join(errors) if errors else "Allow- und Deny-Regeln vollstaendig")


def check_plan() -> Result:
    text = read(f"projects/{PROJECT_ID}/plan.md")
    missing = [m.upper() for m in MILESTONES if not re.search(rf"\b{m.upper()}\b", text)]
    return (not missing, "plan.md ohne: " + ", ".join(missing) if missing else "plan.md enthaelt M0 bis M10")


def check_git() -> Result:
    if not (ROOT / ".git").exists():
        return False, "kein Git-Repo"
    gitignore = read(".gitignore") if (ROOT / ".gitignore").is_file() else ""
    needed = [".venv/", "node_modules/", "frontend/dist/", "data/", "*.key", ".env*", "test-results/"]
    missing = [n for n in needed if n not in gitignore]
    return (
        not missing,
        ".gitignore ohne: " + ", ".join(missing) if missing else "Git-Repo vorhanden, .gitignore vollstaendig",
    )


def check_hx_status() -> Result:
    proc = subprocess.run(
        [sys.executable, "hx.py", "status", PROJECT_ID],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode == 0, f"hx.py status Exit {proc.returncode}"


def run_external(cmd: list[str]) -> Result:
    """Externe Pruefung ausfuehren (ruff, mypy, pytest)."""
    try:
        # errors="replace": uv/pytest geben unter Windows teils cp1252 aus (Umlaute),
        # sonst bricht der Reader-Thread mit UnicodeDecodeError ab.
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode == 0:
            # Erfolg: kurze Summary aus stdout extrahieren
            lines = proc.stdout.strip().split("\n") if proc.stdout.strip() else []
            msg = lines[-1] if lines else "bestanden"
            return True, msg
        else:
            # Fehler: stderr oder stdout mit Fehlerinfo
            error = proc.stderr.strip() or proc.stdout.strip()
            lines = error.split("\n")
            # Letzten Fehler oder Summary nehmen
            return False, lines[-1] if lines else "fehlgeschlagen"
    except Exception as exc:
        return False, f"Fehler beim Ausfuehren: {exc!r}"


def unjustified_type_ignore_lines(text: str) -> list[int]:
    """Zeilennummern (1-basiert) mit '# type: ignore[...]' ohne Begruendung."""
    return [
        lineno
        for lineno, line in enumerate(text.splitlines(), start=1)
        if TYPE_IGNORE_RE.search(line) and not TYPE_IGNORE_REASON_RE.search(line)
    ]


def check_type_ignore_reasons() -> Result:
    """Jeder '# type: ignore[...]' unter backend/ braucht eine nachgestellte Begruendung.

    Referenziert N-DB-01 (typisierter Zugriff) und die T-041-/T-084-Regel, dass
    ignores nicht pauschal gesetzt werden duerfen.
    """
    offenders: list[str] = []
    for path in sorted((ROOT / "backend").rglob("*.py")):
        for lineno in unjustified_type_ignore_lines(path.read_text(encoding="utf-8")):
            offenders.append(f"{path.relative_to(ROOT).as_posix()}:{lineno}")
    if offenders:
        return False, "type: ignore ohne Begruendung: " + ", ".join(offenders)
    return True, "alle type: ignore begruendet"


def check_lint() -> Result:
    """ruff check und Formatpruefung (ruff format --check) sowie type-ignore-Regel."""
    checks = [
        ["uv", "run", "ruff", "check", "backend", "tests", "scripts"],
        ["uv", "run", "ruff", "format", "--check", "backend", "tests", "scripts"],
    ]
    messages: list[str] = []
    for cmd in checks:
        ok, msg = run_external(cmd)
        if not ok:
            return False, msg
        messages.append(msg)
    ok, msg = check_type_ignore_reasons()
    if not ok:
        return False, msg
    messages.append(msg)
    return True, "; ".join(messages)


def check_types() -> Result:
    """mypy: Typ-Pruefung fuer backend/."""
    return run_external(["uv", "run", "mypy", "backend"])


def check_unit() -> Result:
    """pytest: Unit-Tests, in parallelen Gruppen unter dem Harness-VERIFY_TIMEOUT.

    Die Suite umfasst mit M6 ueber 1600 Tests; sequenziell ueberschreitet sie das
    Harness-VERIFY_TIMEOUT von 300 s (T-140: 1660 in 227 s, T-161: 1692 in 315 s).
    Der Block teilt die gesammelten Testdateien daher auf
    :data:`UNIT_PARALLEL_GROUPS` Gruppen und faehrt sie gleichzeitig (je Gruppe ein
    pytest-Prozess mit eigenem ``tmp_path`` und ohne Cache-Provider). Die Abdeckung
    bleibt vollstaendig; die Wanduhrzeit sinkt auf rund 1/Gruppen. Der Exit-Code
    aller Gruppen entscheidet.
    """

    try:
        collected = _run_pytest([*_unit_plan(), "--collect-only", "-q"])
        if collected.returncode != 0:
            detail = (collected.stderr.strip() or collected.stdout.strip()).splitlines()
            return False, f"Sammellauf Exit {collected.returncode}: {detail[-1] if detail else 'keine Ausgabe'}"
        count = sum(1 for line in collected.stdout.splitlines() if "::" in line)
        if count < 1:
            return False, "keine Unit-Tests gesammelt"
        files = _collected_test_files(collected.stdout)
        if not files:
            return False, "keine Unit-Testdateien gesammelt"

        groups = [files[index::UNIT_PARALLEL_GROUPS] for index in range(UNIT_PARALLEL_GROUPS)]
        groups = [group for group in groups if group]
        if len(groups) > 1:
            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=len(groups)) as pool:
                results = list(pool.map(_run_unit_files, groups))
        else:
            results = [_run_unit_files(group) for group in groups]
        for proc in results:
            if proc.returncode != 0:
                return _run_failure(proc)
    except Exception as exc:  # Pruefung darf nie still abbrechen
        return False, f"Fehler beim Ausfuehren: {exc!r}"
    return True, f"{count} gesammelt; gruen ({len(groups)} parallele Gruppen)"


def check_smoke() -> Result:
    """pytest: Smoke-Tests (Integration)."""
    return run_external(["uv", "run", "pytest", "-m", "smoke", "tests/integration", "-q"])


def check_fints_readonly() -> Result:
    """Read-only-Guard: keine schreibenden FinTS-Operationen in backend/ (D2)."""
    return run_external([sys.executable, "scripts/check_fints_readonly.py"])


def _run_pytest(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")


# Frisches, lauf-eigenes Basisverzeichnis und zuverlaessiger Prozessbaum-Abbruch
# fuer die server-/browserlastigen Bloecke (Improve-Eintrag T-161/Perf, T-162).
# Der perf-Block war nach vielen Laeufen in ein angewachsenes
# ``%TEMP%\pytest-of-*`` gelaufen; ein per Timeout abgebrochener Lauf hinterliess
# ausserdem verwaiste ``finue serve``-Prozesse. Beide Bloecke (``perf`` und die
# E2E-Bloecke) laufen daher mit ``--basetemp`` unter einem je Lauf erzeugten
# Ordner, der nach dem Lauf entfernt wird, und mit einer Obergrenze unter dem
# Harness-VERIFY_TIMEOUT (300 s); bei Ueberschreitung wird der ganze Prozessbaum
# (uv -> pytest -> uvicorn) beendet.
PYTEST_BASETEMP_PREFIX = "finue-pytest-"
PYTEST_BLOCK_TIMEOUT_SECONDS = 290.0


@contextmanager
def _per_run_basetemp(name: str) -> Iterator[Path]:
    """Je Lauf frischer ``--basetemp``-Wurzelordner, nach dem Lauf entfernt (T-162).

    ``name`` benennt den Block; der Ordner liegt unter dem System-Temp, wird aber
    je Lauf neu angelegt und im ``finally`` wieder entfernt, damit sich der
    Zustand nicht ueber Laeufe ansammelt (Improve-Eintrag T-161/Perf).
    """

    slug = "".join(ch if ch.isalnum() else "-" for ch in name).strip("-") or "run"
    root = Path(tempfile.mkdtemp(prefix=f"{PYTEST_BASETEMP_PREFIX}{slug}-"))
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _process_group_kwargs() -> dict[str, object]:
    """Popen-Kwargs fuer eine eigene Prozessgruppe (Prozessbaum-Abbruch, T-162)."""

    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def _terminate_process_tree(proc: subprocess.Popen[str]) -> None:
    """Beendet einen pytest-Prozess samt Kindern (uv, pytest, uvicorn) (T-162)."""

    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, text=True)
        else:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        proc.kill()


def _run_pytest_isolated(
    cmd: list[str],
    *,
    basetemp: Path,
    timeout: float = PYTEST_BLOCK_TIMEOUT_SECONDS,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """pytest-Lauf mit frischem ``--basetemp`` und Prozessbaum-Abbruch (T-162).

    Gegenstueck zu :func:`_run_pytest` fuer die Bloecke ``perf``, ``e2e``,
    ``e2e-m6`` und ``e2e-m7`` (Improve-Eintrag T-161/Perf): jeder Lauf bekommt ein
    eigenes ``basetemp`` (frische ``tmp_path``, kein angewachsenes
    ``%TEMP%\\pytest-of-*``) und laeuft in einer eigenen Prozessgruppe. Bei
    Ueberschreitung von ``timeout`` beendet :func:`_terminate_process_tree` den
    ganzen Baum (auch bei Timeout), damit keine verwaisten Serverprozesse bleiben.
    """

    args = [*cmd, f"--basetemp={basetemp}"]
    proc = subprocess.Popen(
        args,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        **_process_group_kwargs(),
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _terminate_process_tree(proc)
        stdout, stderr = proc.communicate()
        stdout = (stdout or "") + f"\n[validate.py] Timeout nach {timeout:.0f}s; Prozessbaum abgebrochen."
    return subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)


def check_integration() -> Result:
    """pytest: Integrationstests des M3-Sync-Pfads, mindestens ein gesammelter Test.

    Referenziert F-SYN-01..11 (Sync-Orchestrierung, TAN, Fehler-Mapping,
    Protokoll, Sperre), F-AUF-04/05 (Auftragsabruf und Rueckfall) und
    F-CON-05 (Sync aendert keine Nutzerfelder).
    """
    plan = ["uv", "run", "pytest", "-m", "integration", "tests/integration"]
    try:
        collected = _run_pytest([*plan, "--collect-only", "-q"])
        if collected.returncode != 0:
            detail = (collected.stderr.strip() or collected.stdout.strip()).splitlines()
            return False, f"Sammellauf Exit {collected.returncode}: {detail[-1] if detail else 'keine Ausgabe'}"
        count = sum(1 for line in collected.stdout.splitlines() if "::" in line)
        if count < 1:
            return False, "keine Integrations-Tests gesammelt"

        proc = _run_pytest([*plan, "-q"])
    except Exception as exc:  # Pruefung darf nie still abbrechen
        return False, f"Fehler beim Ausfuehren: {exc!r}"

    lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
    summary = lines[-1] if lines else "keine Ausgabe"
    if proc.returncode != 0:
        return False, f"Exit {proc.returncode}: {summary}"
    return True, f"{count} gesammelt; {summary}"


# Das Import-Roundtrip-Pruefprogramm liegt ausgelagert in
# scripts/roundtrip_check.py (T-084) und laeuft im Projekt-Interpreter
# (uv run python), damit scripts/validate.py selbst nur die Standardbibliothek
# nutzt. Der Aufruf unten gibt dessen Ausgabe unveraendert weiter
# (F-EXP-04, F-EXP-06, F-IMP-04).


def check_roundtrip_import() -> Result:
    """Datei-Roundtrip: JSON (v1 + Mehrkonto), CSV-Vorlage, Schema-Versionen.

    Referenziert F-EXP-04 (verlustfreier Export/Re-Import), F-EXP-06
    (Roundtrip ohne neue Buchungen, JSON und CSV mit Vorlage), F-EXP-07
    (Schema-Versionen importierbar, neuere Version klar abgelehnt), F-ABS-06
    (Kennzeichen bleiben nach Re-Import und Fake-Sync erhalten), F-DUP-04
    (zusammengefuehrte Buchungen sind ausgeschlossen) und F-IMP-04 (eigenes
    JSON ohne Mapping). Das Pruefprogramm liegt in scripts/roundtrip_check.py
    (T-084, erweitert in T-105) und meldet ``ROUNDTRIP_OK``.
    """
    try:
        proc = subprocess.run(
            ["uv", "run", "python", "scripts/roundtrip_check.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except Exception as exc:  # Pruefung darf nie still abbrechen
        return False, f"Fehler beim Ausfuehren: {exc!r}"

    stdout = proc.stdout.strip()
    if proc.returncode == 0 and "ROUNDTRIP_OK" in stdout:
        marker = [line for line in stdout.splitlines() if "ROUNDTRIP_OK" in line]
        return True, marker[-1] if marker else "Roundtrip bestanden"

    detail = ""
    for stream in (stdout, proc.stderr.strip()):
        lines = [line for line in stream.splitlines() if line.strip()]
        if lines:
            detail = lines[-1]
            break
    return False, f"Exit {proc.returncode}: {detail or 'keine Ausgabe'}"


STAGE_M0: list[tuple[str, Callable[[], Result]]] = [
    ("Pflichtdateien", check_required_files),
    ("Skill-Frontmatter", check_skill_frontmatter),
    ("AGENTS.md Pflichtabschnitte", check_agents_sections),
    ("settings.json Rechte", check_settings),
    ("plan.md Milestones", check_plan),
    ("Git-Repo", check_git),
    ("hx.py status", check_hx_status),
]

STAGE_M1: list[tuple[str, Callable[[], Result]]] = [
    ("lint (ruff)", check_lint),
    ("types (mypy)", check_types),
    ("unit (pytest)", check_unit),
    ("smoke (pytest)", check_smoke),
]

# M2-Pruefungen. Die Pruefungen der Import- und Dublettenlogik entstehen mit
# ihren Tasks (T-045 bis T-057). Der Import-Roundtrip wird hier explizit
# mitgeprueft, weil plan.md fuer die M2-Abnahme "validate.py m2 (+ roundtrip
# Import-Teil)" verlangt. Der BLOCKS-Eintrag "roundtrip" bleibt davon getrennt
# und ist unter IMPLEMENTED registriert.
ROUNDTRIP_CHECK: tuple[str, Callable[[], Result]] = (
    "Roundtrip Datei-Import/-Export (JSON v1+Mehrkonto, CSV-Vorlage, Schema-Versionen; 0 neue bei Re-Import)",
    check_roundtrip_import,
)

STAGE_M2: list[tuple[str, Callable[[], Result]]] = [ROUNDTRIP_CHECK]

# M3-Pruefungen: Read-only-Guard und Integrationstests des Sync-Pfads. lint,
# types, unit und smoke liefert die m1-Stufe, die run_stage kumulativ vor m3
# ausfuehrt; STAGE_M3 wiederholt sie deshalb nicht.
READONLY_CHECK: tuple[str, Callable[[], Result]] = (
    "FinTS Read-only-Guard (keine schreibenden Operationen)",
    check_fints_readonly,
)

INTEGRATION_CHECK: tuple[str, Callable[[], Result]] = (
    "integration (pytest, mind. 1 gesammelter Test)",
    check_integration,
)

STAGE_M3: list[tuple[str, Callable[[], Result]]] = [READONLY_CHECK, INTEGRATION_CHECK]

# M4-Pruefungen. Die M4-Abnahme (T-107) fuehrt die erweiterte roundtrip-Pruefung
# (T-105) sowie die Bloecke perf (T-103), concurrency (T-104) und api-e2e (T-106)
# ein; die tragen ihre Checks hier ein. Der Roundtrip-Check (T-105) steht zusaetzlich
# in STAGE_M4, damit `validate.py m4` die erweiterte Pruefung explizit ausweist.
# Der Performance-Block (T-103, N-PERF-01/F-BUC-06) misst Suche und Buchungsliste
# bei 100.000 Buchungen und ist als eigener BLOCK "perf" registriert; die Messwerte
# stehen im Meldungstext.
PERF_REPORT_ENV = "FINUE_PERF_REPORT"


def check_perf() -> Result:
    """Performance-Block bei 100.000 Buchungen (N-PERF-01, F-BUC-06).

    Fuehrt die Perf-Tests (pytest-Marker ``perf``) gegen den in
    ``scripts/perf_data.py`` erzeugten Bestand aus und gibt die gemessenen
    Median-/Maximum-Werte je Messung mit aus. Der Exit-Code der Tests entscheidet;
    der Messbericht wird ueber :data:`PERF_REPORT_ENV` eingesammelt.
    """
    with tempfile.TemporaryDirectory(prefix="finue-perf-report-") as tmp:
        report = Path(tmp) / "perf_report.txt"
        env = dict(os.environ)
        env[PERF_REPORT_ENV] = str(report)
        try:
            with _per_run_basetemp("perf") as basetemp:
                proc = _run_pytest_isolated(
                    ["uv", "run", "pytest", "-m", "perf", "tests/perf", "-q", "-s"],
                    basetemp=basetemp,
                    env=env,
                )
        except Exception as exc:  # Pruefung darf nie still abbrechen
            return False, f"Fehler beim Ausfuehren: {exc!r}"

        measurements: list[str] = []
        if report.is_file():
            for line in report.read_text(encoding="utf-8").splitlines():
                parts = line.split("\t")
                if len(parts) == 3:
                    measurements.append(f"{parts[0]} median={parts[1]}ms max={parts[2]}ms")

    if proc.returncode != 0:
        detail = (proc.stderr.strip() or proc.stdout.strip()).splitlines()
        summary = detail[-1] if detail else "keine Ausgabe"
        return False, f"Exit {proc.returncode}: {summary}"
    if not measurements:
        return False, "keine Messwerte erzeugt"
    return True, "; ".join(measurements)


PERF_CHECK: tuple[str, Callable[[], Result]] = (
    "Performance 100.000 Buchungen (N-PERF-01, F-BUC-06)",
    check_perf,
)

# Der Concurrency-Block (T-104, F-CON-01..05, N-DB-04) faehrt viele parallele
# Schreiber gegen Datei-SQLite im WAL-Modus. Die Tests synchronisieren ueber
# Barrieren (kein sleep) und muessen reproduzierbar sein; der Check wiederholt
# den Lauf deshalb mehrfach und verlangt jeden Lauf gruen.
CONCURRENCY_RUNS = 3


def check_concurrency() -> Result:
    """Concurrency-Block gegen Datei-SQLite (F-CON-01..05, N-DB-04).

    Fuehrt die Nebenlaeufigkeits-Tests (pytest-Marker ``concurrency``) mehrfach
    hintereinander aus; nur wenn **jeder** Lauf gruen ist, gilt der Block als
    bestanden (reproduzierbare Tests, Barrieren statt ``sleep``). Der Exit-Code
    der Laeufe entscheidet.
    """

    summaries: list[str] = []
    for run_index in range(1, CONCURRENCY_RUNS + 1):
        proc = _run_pytest(["uv", "run", "pytest", "-m", "concurrency", "tests/concurrency", "-q"])
        lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
        summary = lines[-1] if lines else "keine Ausgabe"
        if proc.returncode != 0:
            detail = (proc.stderr.strip() or proc.stdout.strip()).splitlines()
            message = detail[-1] if detail else summary
            return False, f"Lauf {run_index}/{CONCURRENCY_RUNS} rot: {message}"
        summaries.append(summary)
    return True, f"{CONCURRENCY_RUNS} Laeufe gruen ({summaries[-1]})"


CONCURRENCY_CHECK: tuple[str, Callable[[], Result]] = (
    "Nebenlaeufigkeit Datei-SQLite, 3x gruen (F-CON-01..05, N-DB-04)",
    check_concurrency,
)

# Der API-E2E-Block (T-113/T-115, Abschlussgate T-106) startet die
# Ende-zu-Ende-Szenarien gegen einen echten Uvicorn-Prozess mit genau einem
# Worker (D3), bei dem nur der FinTS-Client ein Fake ist (D8). Die Szenarien
# sind eigenstaendig und langsam (je Lauf eigener Serverstart), deshalb laeuft
# der Block dreimal hintereinander; jeder Lauf muss gruen sein und die
# Gesamtlaufzeit unter dem Budget von 3 Minuten bleiben.
API_E2E_RUNS = 3
API_E2E_BUDGET_SECONDS = 180.0


def check_api_e2e() -> Result:
    """API-E2E-Szenarien gegen echten Uvicorn mit Fake-FinTS (T-106).

    Fuehrt die Ende-zu-Ende-Szenarien (pytest-Marker ``api_e2e``) gegen einen
    echten Uvicorn-Prozess in einem Worker (D3) aus, bei dem nur der FinTS-Client
    durch den Fake ersetzt ist. Verlangt mindestens einen gesammelten Test und
    dreimal hintereinander einen gruenen Lauf; die Gesamtlaufzeit der drei Laeufe
    muss unter :data:`API_E2E_BUDGET_SECONDS` (3 Minuten) bleiben. Der Exit-Code
    der Laeufe entscheidet.
    """
    plan = ["uv", "run", "pytest", "-m", "api_e2e", "tests/e2e_api"]
    try:
        collected = _run_pytest([*plan, "--collect-only", "-q"])
        if collected.returncode != 0:
            detail = (collected.stderr.strip() or collected.stdout.strip()).splitlines()
            return False, f"Sammellauf Exit {collected.returncode}: {detail[-1] if detail else 'keine Ausgabe'}"
        count = sum(1 for line in collected.stdout.splitlines() if "::" in line)
        if count < 1:
            return False, "keine API-E2E-Tests gesammelt"
    except Exception as exc:  # Pruefung darf nie still abbrechen
        return False, f"Fehler beim Ausfuehren: {exc!r}"

    summaries: list[str] = []
    started = time.monotonic()
    for run_index in range(1, API_E2E_RUNS + 1):
        proc = _run_pytest([*plan, "-q"])
        lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
        summary = lines[-1] if lines else "keine Ausgabe"
        if proc.returncode != 0:
            detail = (proc.stderr.strip() or proc.stdout.strip()).splitlines()
            message = detail[-1] if detail else summary
            return False, f"Lauf {run_index}/{API_E2E_RUNS} rot: {message}"
        summaries.append(summary)
    elapsed = time.monotonic() - started
    if elapsed > API_E2E_BUDGET_SECONDS:
        return False, f"ueber Budget: {elapsed:.1f}s > {API_E2E_BUDGET_SECONDS:.0f}s ({summaries[-1]})"
    return True, f"{count} gesammelt; {API_E2E_RUNS} Laeufe gruen in {elapsed:.1f}s ({summaries[-1]})"


API_E2E_CHECK: tuple[str, Callable[[], Result]] = (
    "API-E2E gegen echten Uvicorn mit Fake-FinTS, 3x gruen unter 3 Minuten (T-106)",
    check_api_e2e,
)

# Der Frontend-Block (T-116, D6) prueft das Vite-/React-Projekt unter frontend/
# mit npm: ESLint, TypeScript (tsc --noEmit), Vitest und den Produktionsbau.
# node_modules wird nur bei Bedarf per ``npm ci`` aus dem Lockfile hergestellt;
# Fehlerausgaben werden mehrzeilig durchgereicht, damit der Fehlschlag lesbar ist.
FRONTEND_DIR = ROOT / "frontend"


def _run_frontend_step(label: str, cmd: list[str]) -> Result:
    """Einen npm-Schritt im ``frontend/``-Verzeichnis ausfuehren.

    Bei Erfolg die letzte Ausgabezeile, bei Fehlschlag der vollstaendige
    Fehlertext (mehrzeilig) mit Exit-Code.
    """
    try:
        proc = subprocess.run(
            cmd,
            cwd=FRONTEND_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except Exception as exc:  # Pruefung darf nie still abbrechen
        return False, f"{label}: Fehler beim Ausfuehren: {exc!r}"
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    if proc.returncode == 0:
        lines = [line for line in stdout.strip().splitlines() if line.strip()]
        return True, lines[-1] if lines else "bestanden"
    detail = "\n".join(line for line in (stderr + "\n" + stdout).strip().splitlines() if line.strip())
    return False, f"{label} fehlgeschlagen (Exit {proc.returncode}):\n{detail or 'keine Ausgabe'}"


def check_frontend() -> Result:
    """Frontend lint/typecheck/test/build (T-116, D6).

    Referenziert D6 (React, TypeScript, Vite, Tailwind CSS v4, Vitest, ESLint).
    Stellt die Abhaengigkeiten nur bei fehlendem ``frontend/node_modules`` aus dem
    Lockfile her (``npm ci``) und fuehrt dann ESLint (``npm run lint``), die
    Typpruefung (``npm run typecheck``), die Vitest-Laeufe (``npm run test``) und
    den Produktionsbau (``npm run build``) aus. Der Exit-Code jedes Schritts
    entscheidet; Fehlerausgaben werden mehrzeilig ausgegeben.
    """
    if not (FRONTEND_DIR / "package.json").is_file():
        return False, "frontend/package.json fehlt"
    npm = shutil.which("npm")
    if npm is None:
        return False, "npm nicht gefunden (Node.js fehlt?)"

    installed = (FRONTEND_DIR / "node_modules").is_dir()
    steps: list[tuple[str, list[str]]] = []
    if not installed:
        steps.append(("npm ci", [npm, "ci"]))
    steps.extend(
        [
            ("lint", [npm, "run", "lint"]),
            ("typecheck", [npm, "run", "typecheck"]),
            ("test", [npm, "run", "test"]),
            ("build", [npm, "run", "build"]),
        ]
    )

    for label, cmd in steps:
        ok, msg = _run_frontend_step(label, cmd)
        if not ok:
            return False, msg
    prefix = "node_modules vorhanden, npm ci uebersprungen; " if installed else "npm ci; "
    return True, f"{prefix}lint, typecheck, test, build bestanden"


FRONTEND_CHECK: tuple[str, Callable[[], Result]] = (
    "Frontend lint/typecheck/test/build (Vite, React, TS, Tailwind v4, Vitest, T-116)",
    check_frontend,
)


# Der Browser-E2E-Block (T-122, D7) faehrt die Playwright-Tests unter ``tests/e2e``
# gegen einen Uvicorn-Prozess mit einem Worker (D3), der das gebaute Frontend
# ausliefert (D6). Die Infrastruktur (Server, Desktop-/Mobil-Fixture, Demo-Daten,
# Netzwerkwaechter) liefert ``tests/e2e/conftest.py``. Chromium wird lokal
# vorausgesetzt (``uv run playwright install chromium``); der Check verlangt
# mindestens einen gesammelten Test.
#
# Laufzeit (T-140): Jeder E2E-Test startet einen eigenen Uvicorn-Prozess (rund
# 5 s Startkosten je Test). Mit ueber 60 Tests ueberschreitet ein einzelner Lauf
# das Harness-VERIFY_TIMEOUT von 300 s. Der Block teilt die gesammelten
# Testdateien daher auf :data:`E2E_PARALLEL_GROUPS` Gruppen und faehrt sie
# gleichzeitig (je Gruppe ein pytest-Prozess, jeder mit eigenen freien Ports und
# temporaeren Daten). Die Abdeckung bleibt vollstaendig; die Wanduhrzeit sinkt
# auf etwa 1/Gruppen. Vorab laeuft EINE Datei sequenziell, damit der
# sitzungs-scoped Frontend-Bau genau einmal geschieht (kein Bau-Rennen zweier
# Prozesse).
E2E_PARALLEL_GROUPS = 5

# Verzeichnis der M6-Browser-E2E-Tests (T-142). Der M5-Block ``e2e`` schliesst es
# per ``--ignore`` aus, damit beide Bloecke unter dem Harness-VERIFY_TIMEOUT
# bleiben; der M6-Block ``e2e-m6`` faehrt genau dieses Verzeichnis.
E2E_M6_DIR = "tests/e2e/m6"

# Verzeichnis der M7-Browser-E2E-Tests (T-162, inkl. Touch-Gesten). Die Bloecke
# ``e2e`` und ``e2e-m6`` schliessen es per ``--ignore`` aus, damit jeder Block
# unter dem Harness-VERIFY_TIMEOUT bleibt; der M7-Block ``e2e-m7`` faehrt genau
# dieses Verzeichnis.
E2E_M7_DIR = "tests/e2e/m7"


def _collected_test_files(collected_stdout: str) -> list[str]:
    """Testdateien in Sammelreihenfolge aus der ``--collect-only``-Ausgabe."""
    files: list[str] = []
    for line in collected_stdout.splitlines():
        if "::" not in line:
            continue
        name = line.split("::", 1)[0].strip()
        if name and name not in files:
            files.append(name)
    return files


def _run_e2e_files(files: list[str], *, basetemp: Path) -> subprocess.CompletedProcess[str]:
    """E2E-Testdateien ausfuehren; Cache-Provider aus, frisches ``basetemp`` (T-162)."""
    return _run_pytest_isolated(
        ["uv", "run", "pytest", "-m", "e2e", "-p", "no:cacheprovider", "-q", *files],
        basetemp=basetemp,
    )


# Der Unit-Block (``tests/unit``) umfasst mit M6 ueber 1600 Tests. Sequenziell
# ueberschreitet er das Harness-VERIFY_TIMEOUT von 300 s; der Block teilt die
# Dateien daher auf :data:`UNIT_PARALLEL_GROUPS` Gruppen und faehrt sie
# gleichzeitig (je Gruppe ein pytest-Prozess mit eigenem ``tmp_path`` und ohne
# Cache-Provider). Die Abdeckung bleibt vollstaendig.
UNIT_PARALLEL_GROUPS = 4


def _unit_plan() -> list[str]:
    """pytest-Plan des Unit-Blocks (``tests/unit``)."""
    return ["uv", "run", "pytest", "tests/unit"]


def _run_unit_files(files: list[str]) -> subprocess.CompletedProcess[str]:
    """Unit-Testdateien ausfuehren; Cache-Provider aus (parallele Prozesse)."""
    return _run_pytest(["uv", "run", "pytest", "-p", "no:cacheprovider", "-q", *files])


def _run_failure(proc: subprocess.CompletedProcess[str]) -> Result:
    """Fehlermeldung aus einem roten Lauf (E2E oder Unit).

    Nennt die roten Tests (``FAILED``/``ERROR``-Zeilen aus der pytest-Kurzfassung),
    falls vorhanden; sonst die letzte Ausgabezeile. So bleibt der Befund auch in
    der einzeiligen ``[FEHLER]``-Meldung sichtbar (Improve-Eintrag T-084/T-161).
    """

    lines = [line.strip() for line in proc.stdout.strip().splitlines() if line.strip()]
    summary = lines[-1] if lines else "keine Ausgabe"
    failing = [line for line in lines if line.startswith(("FAILED", "ERROR"))]
    detail = "; ".join(failing[:10]) if failing else summary
    if failing:
        return False, f"Exit {proc.returncode}: {summary} -> {detail}"
    return False, f"Exit {proc.returncode}: {detail}"


def _e2e_plan(directory: str, *, ignore_m6: bool = False, ignore_m7: bool = False) -> list[str]:
    """pytest-Plan eines Browser-E2E-Blocks (T-122, T-142, T-162).

    ``ignore_m6`` schliesst das Verzeichnis :data:`E2E_M6_DIR` aus, ``ignore_m7``
    das Verzeichnis :data:`E2E_M7_DIR`, damit die Bloecke ``e2e`` und ``e2e-m6``
    die M7-Tests nicht mitsammeln; der Block ``e2e-m6`` setzt ``directory`` auf
    genau :data:`E2E_M6_DIR`, der Block ``e2e-m7`` auf :data:`E2E_M7_DIR`.
    """
    plan = ["uv", "run", "pytest", "-m", "e2e"]
    if ignore_m6:
        plan.append(f"--ignore={E2E_M6_DIR}")
    if ignore_m7:
        plan.append(f"--ignore={E2E_M7_DIR}")
    plan.append(directory)
    return plan


def _run_e2e_block(plan: list[str], *, label: str, empty_label: str) -> Result:
    """Einen Browser-E2E-Lauf mit Warmlauf und parallelen Gruppen ausfuehren.

    Gemeinsame Umsetzung der Bloecke ``e2e`` (T-122), ``e2e-m6`` (T-142) und
    ``e2e-m7`` (T-162): Sammellauf, mindestens ein Test, ein sequenzieller
    Warmlauf (baut das Frontend einmal je Sitzung) und anschliessend parallele
    Gruppen, damit der Block unter dem Harness-VERIFY_TIMEOUT bleibt. Jeder
    pytest-Prozess laeuft mit frischem, lauf-eigenem ``--basetemp`` (Improve-
    Eintrag T-161/Perf); bei Timeout beendet :func:`_terminate_process_tree` den
    Prozessbaum. Der Exit-Code entscheidet.
    """
    try:
        with _per_run_basetemp(label) as root:
            collected = _run_pytest_isolated([*plan, "--collect-only", "-q"], basetemp=root / "collect")
            if collected.returncode != 0:
                detail = (collected.stderr.strip() or collected.stdout.strip()).splitlines()
                return False, f"Sammellauf Exit {collected.returncode}: {detail[-1] if detail else 'keine Ausgabe'}"
            count = sum(1 for line in collected.stdout.splitlines() if "::" in line)
            if count < 1:
                return False, f"keine {empty_label} gesammelt"
            files = _collected_test_files(collected.stdout)
            if not files:
                return False, f"keine {empty_label}-Testdateien gesammelt"

            # Warmlauf: baut das Frontend einmal (sitzungs-scoped) ueber die erste Datei.
            warmup = _run_e2e_files(files[:1], basetemp=root / "warmup")
            if warmup.returncode != 0:
                return _run_failure(warmup)

            rest = files[1:]
            groups = [rest[index::E2E_PARALLEL_GROUPS] for index in range(E2E_PARALLEL_GROUPS)]
            groups = [group for group in groups if group]

            def _run_group(indexed: tuple[int, list[str]]) -> subprocess.CompletedProcess[str]:
                index, group = indexed
                return _run_e2e_files(group, basetemp=root / f"group{index}")

            if len(groups) > 1:
                from concurrent.futures import ThreadPoolExecutor

                with ThreadPoolExecutor(max_workers=len(groups)) as pool:
                    results = list(pool.map(_run_group, enumerate(groups)))
            else:
                results = [_run_group((index, group)) for index, group in enumerate(groups)]
            for proc in results:
                if proc.returncode != 0:
                    return _run_failure(proc)
    except Exception as exc:  # Pruefung darf nie still abbrechen
        return False, f"Fehler beim Ausfuehren: {exc!r}"
    return True, f"{count} gesammelt; {label} gruen (1 Warmlauf + {len(groups)} parallele Gruppen)"


def check_e2e() -> Result:
    """Browser-E2E mit pytest-playwright/Chromium, Desktop und Mobil (T-122, D7).

    Referenziert F-UI-01 (Grundlayout laedt), F-MOB-15 (mobile Ansicht mit Touch)
    und F-UI-05 (Demo-Daten laden). Fuehrt die Browser-E2E-Tests (pytest-Marker
    ``e2e``) unter ``tests/e2e`` aus (ohne :data:`E2E_M6_DIR`, T-142) und verlangt
    mindestens einen gesammelten Test; der Exit-Code der Tests entscheidet.
    Chromium muss lokal installiert sein (``uv run playwright install chromium``).
    Die Dateien laufen in :data:`E2E_PARALLEL_GROUPS` Gruppen gleichzeitig, damit
    der Block unter dem Harness-VERIFY_TIMEOUT bleibt.
    """

    return _run_e2e_block(
        _e2e_plan("tests/e2e", ignore_m6=True, ignore_m7=True),
        label="Desktop und Mobil",
        empty_label="E2E-Tests",
    )


E2E_CHECK: tuple[str, Callable[[], Result]] = (
    "Browser-E2E pytest-playwright/Chromium, Desktop und Mobil (D7, F-UI-01, F-MOB-15, T-122)",
    check_e2e,
)


def check_e2e_m6() -> Result:
    """Browser-E2E der M6-Interaktion unter ``tests/e2e/m6`` (T-142, D7).

    Referenziert F-UI-01 (Startseite laedt), F-MOB-15 (mobile Ansicht), F-UI-05
    (Demo-Aktion nur im Entwicklungsmodus) sowie die M6-Nahtstellen Suche,
    Auswahl, Sync/TAN, Import/Export und Konfliktdialog. Fuehrt die Browser-E2E-
    Tests (pytest-Marker ``e2e``) genau unter :data:`E2E_M6_DIR` aus und verlangt
    mindestens einen gesammelten Test; der Exit-Code entscheidet. Der Block bleibt
    getrennt vom M5-Block ``e2e``, damit jeder Befehl unter dem Harness-
    VERIFY_TIMEOUT bleibt; die Dateien laufen in :data:`E2E_PARALLEL_GROUPS`
    Gruppen gleichzeitig.
    """

    return _run_e2e_block(
        _e2e_plan(E2E_M6_DIR, ignore_m7=True),
        label="M6",
        empty_label="M6-E2E-Tests",
    )


E2E_M6_CHECK: tuple[str, Callable[[], Result]] = (
    "Browser-E2E M6 unter tests/e2e/m6 (D7, T-142)",
    check_e2e_m6,
)


def check_e2e_m7() -> Result:
    """Browser-E2E der M7-Oberflaechen unter ``tests/e2e/m7`` (T-162, D7).

    Referenziert F-MOB-07/08/10/11/13/14/15 (Touch-Gesten und Mobil-Feinschliff),
    F-UI-01 (Startseite laedt) sowie die M7-Nahtstellen Kontenverwaltung und
    Einstellungen. Fuehrt die Browser-E2E-Tests (pytest-Marker ``e2e``) genau
    unter :data:`E2E_M7_DIR` aus und verlangt mindestens einen gesammelten Test;
    der Exit-Code entscheidet. Der Block bleibt getrennt von ``e2e`` und
    ``e2e-m6``, damit jeder Befehl unter dem Harness-VERIFY_TIMEOUT bleibt; die
    Dateien laufen in :data:`E2E_PARALLEL_GROUPS` Gruppen gleichzeitig.
    """

    return _run_e2e_block(
        _e2e_plan(E2E_M7_DIR),
        label="M7",
        empty_label="M7-E2E-Tests",
    )


E2E_M7_CHECK: tuple[str, Callable[[], Result]] = (
    "Browser-E2E M7 unter tests/e2e/m7 inkl. Touch-Gesten (D7, T-162)",
    check_e2e_m7,
)

STAGE_M4: list[tuple[str, Callable[[], Result]]] = [
    ROUNDTRIP_CHECK,
    PERF_CHECK,
    CONCURRENCY_CHECK,
    API_E2E_CHECK,
]

# M5-Pruefungen: der Frontend-Block (T-116) und der Browser-E2E-Block (T-122).
# Beide bleiben als eigene BLOCKS ("frontend", "e2e") registriert; STAGE_M5 weist
# sie fuer die Abnahme "validate.py m5 (+ e2e)" explizit aus. lint, types, unit,
# smoke, integration, roundtrip, perf, concurrency und api-e2e liefern die
# m0..m4-Stufen, die run_stage kumulativ vor m5 ausfuehrt.
STAGE_M5: list[tuple[str, Callable[[], Result]]] = [
    FRONTEND_CHECK,
    E2E_CHECK,
]

# M6-Pruefungen: der M6-Browser-E2E-Block (T-142) unter ``tests/e2e/m6``. Der
# M5-Block ``e2e`` sammelt dieses Verzeichnis nicht mit (``--ignore``), damit
# beide Bloecke getrennt und unter dem Harness-VERIFY_TIMEOUT laufen; STAGE_M6
# weist ihn fuer die Abnahme ``validate.py m6`` explizit aus. lint, types, unit,
# smoke, integration, roundtrip, perf, concurrency, api-e2e, frontend und e2e
# liefern die m0..m5-Stufen, die run_stage kumulativ vor m6 ausfuehrt.
STAGE_M6: list[tuple[str, Callable[[], Result]]] = [
    E2E_M6_CHECK,
]

# M7-Pruefungen: der M7-Browser-E2E-Block (T-162) unter ``tests/e2e/m7``. Die
# Bloecke ``e2e`` und ``e2e-m6`` sammeln dieses Verzeichnis nicht mit
# (``--ignore``), damit jeder Block getrennt und unter dem Harness-VERIFY_TIMEOUT
# laeuft; STAGE_M7 weist ihn fuer die Abnahme ``validate.py m7`` explizit aus.
# lint, types, unit, smoke, integration, roundtrip, perf, concurrency, api-e2e,
# frontend, e2e und e2e-m6 liefern die m0..m6-Stufen, die run_stage kumulativ vor
# m7 ausfuehrt.
STAGE_M7: list[tuple[str, Callable[[], Result]]] = [
    E2E_M7_CHECK,
]

# Umgesetzte Stufen. Neue Stufen mit dem jeweiligen Milestone hier eintragen.
# Die m<n>-Kette haengt run_stage selbst an; die Eintraege enthalten daher nur
# die Stufe selbst, sonst laufen m0/m1-Checks doppelt.
IMPLEMENTED: dict[str, list[tuple[str, Callable[[], Result]]]] = {
    "m0": STAGE_M0,
    "m1": STAGE_M1,
    "m2": STAGE_M2,
    "m3": STAGE_M3,
    "m4": STAGE_M4,
    "m5": STAGE_M5,
    "m6": STAGE_M6,
    "m7": STAGE_M7,
    "roundtrip": [ROUNDTRIP_CHECK],
    "perf": [PERF_CHECK],
    "concurrency": [CONCURRENCY_CHECK],
    "api-e2e": [API_E2E_CHECK],
    "e2e": [E2E_CHECK],
    "e2e-m6": [E2E_M6_CHECK],
    "e2e-m7": [E2E_M7_CHECK],
    "frontend": [FRONTEND_CHECK],
}


def run_stage(stage: str) -> int:
    if stage in MILESTONES:
        index = MILESTONES.index(stage)
        chain = MILESTONES[: index + 1]
    elif stage in BLOCKS:
        chain = [stage]
    else:
        print(f"Unbekannte Stufe: {stage}. Gueltig: {', '.join(MILESTONES + BLOCKS)}")
        return 1
    print(f"# validate.py {stage}\n")
    failed = 0
    for name in chain:
        checks = IMPLEMENTED.get(name)
        if checks is None:
            print(f"[FEHLER] Stufe {name}: Stufe nicht implementiert")
            failed += 1
            continue
        for title, fn in checks:
            try:
                ok, msg = fn()
            except Exception as exc:  # Pruefung darf nie still abbrechen
                ok, msg = False, f"Ausnahme: {exc!r}"
            print(f"[{'OK' if ok else 'FEHLER'}] {name}: {title} - {msg}")
            failed += 0 if ok else 1
    print(f"\nErgebnis: {'bestanden' if failed == 0 else f'{failed} Pruefung(en) fehlgeschlagen'}")
    return 0 if failed == 0 else 1


def list_stage(stage: str) -> int:
    """Liste Pruefungen ohne Ausfuehrung auf."""
    if stage in MILESTONES:
        index = MILESTONES.index(stage)
        chain = MILESTONES[: index + 1]
    elif stage in BLOCKS:
        chain = [stage]
    else:
        print(f"Unbekannte Stufe: {stage}. Gueltig: {', '.join(MILESTONES + BLOCKS)}")
        return 1

    print(f"# validate.py --list {stage}\n")
    for name in chain:
        checks = IMPLEMENTED.get(name)
        if checks is None:
            print(f"[INFO] Stufe {name}: noch nicht implementiert")
            continue
        for title, _ in checks:
            print(f"  {name}: {title}")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Aufruf: python scripts/validate.py [--list] <stufe>")
        return 1

    if argv[1] == "--list":
        if len(argv) < 3:
            print("Aufruf: python scripts/validate.py --list <stufe>")
            return 1
        return list_stage(argv[2].lower())

    return run_stage(argv[1].lower())


if __name__ == "__main__":
    sys.exit(main(sys.argv))
