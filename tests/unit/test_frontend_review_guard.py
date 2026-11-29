"""Review-Guardrail fuer das M5-Frontend (AGENTS.md-Review-Checkliste).

Automatisiert die Grep-Pruefungen der T-140-Abnahme ueber ``frontend/src``:

- F-DES-09: Komponenten nutzen ausschliesslich Design-Tokens. Es gibt keine
  Literalfarben (``#rrggbb``, ``rgb(...)``) und keine Literalmasse (``Npx``)
  ausserhalb von ``frontend/src/styles/tokens.css``. Die einzige zulaessige
  ``Npx``-Angabe ausserhalb der Tokens ist eine Medienabfrage (Bruchstelle des
  responsiven Layouts, F-UI-03), keine Farbe/Radius/Abstand.
- F-DES-07: Symbole stammen nur aus ``lucide-react``; es gibt keine zweite
  Symbolquelle in ``package.json`` oder in den Importen.
- N-SEC-05 / Review-Checkliste: das Frontend stellt keine Anfrage an fremde
  Server (kein ``http(s)://``-Ziel; der SVG-Namensraum ``www.w3.org`` ist keine
  Netzwerkanfrage).

Es werden keine echten Kontodaten oder Zugangsdaten verwendet.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"
SRC = FRONTEND / "src"
TOKENS = SRC / "styles" / "tokens.css"

# Literalfarben: drei- oder sechsstellige Hex-Werte sowie rgb()/rgba().
COLOR_RE = re.compile(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?(?![0-9a-fA-F])|\brgba?\(")
# Literalmasse in Pixel.
PX_RE = re.compile(r"[0-9]+px")
# Zeilen mit Medienabfragen duerfen Bruchstellen in px nennen (F-UI-03).
MEDIA_LINE_RE = re.compile(r"@media|MediaQuery|MEDIA_QUERY|max-width|min-width")
# Absolute URL-Ziele; der SVG-Namensraum ist ausgenommen.
URL_RE = re.compile(r"https?://[^\s'\"<>)]+")
ALLOWED_URL_PREFIX = "http://www.w3.org/"
# Ein Paket-Import (kein relativer Pfad), dessen Modulname "icon" enthaelt, ist
# eine zweite Symbolquelle neben lucide-react.
FOREIGN_ICON_RE = re.compile(r"""from\s+['"](@?[A-Za-z0-9][^'"]*icon[^'"]*)['"]""", re.IGNORECASE)


def _source_files() -> list[Path]:
    """Alle Produktionsquellen unter frontend/src (ohne Tokens und Testdateien)."""
    files: list[Path] = []
    for path in sorted(SRC.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix not in {".ts", ".tsx", ".css"}:
            continue
        if path.name.endswith(".test.ts") or path.name.endswith(".test.tsx"):
            continue
        if path.resolve() == TOKENS.resolve():
            continue
        files.append(path)
    return files


def _offenders(pattern: re.Pattern[str], skip_media: bool = False) -> list[str]:
    """Zeilen aller Produktionsquellen, die ``pattern`` treffen."""
    hits: list[str] = []
    for path in _source_files():
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not pattern.search(line):
                continue
            if skip_media and MEDIA_LINE_RE.search(line):
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            hits.append(f"{rel}:{lineno}: {line.strip()}")
    return hits


def test_keine_literalfarben_ausserhalb_der_tokens_f_des_09() -> None:
    """Nur Farbtokens: keine Hex-/rgb()-Literale in Komponenten (F-DES-09)."""
    offenders = _offenders(COLOR_RE)
    assert not offenders, "Literalfarben ausserhalb tokens.css:\n" + "\n".join(offenders)


def test_keine_literalmase_ausserhalb_der_tokens_f_des_09() -> None:
    """Nur Abstands-/Radius-Tokens: keine px-Literale in Komponenten (F-DES-09).

    Ausgenommen sind Medienabfragen (responsive Bruchstellen, F-UI-03); deren px
    sind keine Farben, Radien oder Abstaende.
    """
    offenders = _offenders(PX_RE, skip_media=True)
    assert not offenders, "px-Literale ausserhalb tokens.css:\n" + "\n".join(offenders)


def test_symbole_nur_aus_lucide_react_f_des_07() -> None:
    """Symbole nur aus lucide-react, keine zweite Symbolquelle (F-DES-07)."""
    sources = "\n".join(path.read_text(encoding="utf-8") for path in _source_files())
    foreign = sorted({name for name in FOREIGN_ICON_RE.findall(sources) if name != "lucide-react"})
    assert not foreign, "Fremde Symbolquelle(n) in Importen: " + ", ".join(foreign)

    package = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    assert "lucide-react" in deps, "lucide-react fehlt in package.json"
    second_sources = sorted(name for name in deps if "icon" in name.lower() and name != "lucide-react")
    assert not second_sources, "Zweite Symbolquelle in package.json: " + ", ".join(second_sources)


def test_keine_anfragen_an_fremde_server() -> None:
    """Kein http(s)://-Ziel ausser dem SVG-Namensraum (N-SEC-05, Review-Checkliste)."""
    offenders = [hit for hit in _offenders(URL_RE) if ALLOWED_URL_PREFIX not in hit]
    assert not offenders, "Anfrage an fremde Server:\n" + "\n".join(offenders)
