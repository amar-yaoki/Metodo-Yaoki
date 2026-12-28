"""Colori e dimensioni scritti a mano fuori dai token (Metodo Yaoki R04, punto A.2; regole in _docs/metodo/ux/SKILL.md).

Guarda il testo dei file (CSS, SCSS, Vue, HTML, JSX/TSX), non il linguaggio: vale per qualsiasi progetto.
Segnala colori (#hex, rgb/rgba, hsl/hsla, anche dentro i valori arbitrari di Tailwind) e dimensioni in
px/rem/em sulle proprietà di testo e spazio, e i valori arbitrari di Tailwind con unità. I file dei token
(nome con «token», «theme», «tailwind.config», «variables») sono esclusi. È un avviso, non un blocco.

Uso (dalla radice del repository del progetto):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_token.py <file> [altri file]
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_token.py --git <commit base>     (i file toccati da quel commit in poi)
"""
import re
import subprocess
import sys
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
EXT = {".css", ".scss", ".sass", ".less", ".vue", ".html", ".htm", ".jsx", ".tsx", ".svelte"}
TOKEN_NAMES = ("token", "theme", "tailwind.config", "variables", "_vars")
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?)\([^)]*\)")
SIZE_PROPS = r"(?:font-size|line-height|letter-spacing|margin|padding|gap|width|height|min-width|max-width|min-height|max-height|border-radius|top|right|bottom|left)"
SIZE = re.compile(rf"\b{SIZE_PROPS}(?:-[a-z]+)?\s*:\s*([^;{{}}\"']+)")
UNIT = re.compile(r"-?\d*\.?\d+(?:px|rem|em)\b")
TW_ARBITRARY = re.compile(r"\b[a-z]+(?:-[a-z]+)*-\[(?:\d*\.?\d+(?:px|rem|em)|#[0-9a-fA-F]{3,8})\]")
ALLOWED = {"0", "0px", "1px", "100%"}
CUSTOM_PROP = re.compile(r"--[\w-]+\s*:\s*[^;}]+;?")  # `--name: value` defines a token: never a finding


def is_token_file(path: Path) -> bool:
    """Token files define the values: they are where hardcoded values belong."""
    return any(n in path.name.lower() for n in TOKEN_NAMES)


def findings(text: str) -> list[dict]:
    """Hardcoded colors and sizes, with their line number."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        line = CUSTOM_PROP.sub("", line)
        seen = set()
        for m in TW_ARBITRARY.finditer(line):
            out.append({"riga": n, "valore": m.group(0),
                        "tipo": testi.messaggio("script.controlla_token.kind_tailwind", ROOT)})
            seen.add(m.group(0)[m.group(0).index("[") + 1:-1])
        for m in COLOR.finditer(line):
            if m.group(0) not in seen:
                out.append({"riga": n, "valore": m.group(0),
                            "tipo": testi.messaggio("script.controlla_token.kind_color", ROOT)})
        for m in SIZE.finditer(line):
            for u in UNIT.findall(m.group(1)):
                if u not in ALLOWED and u not in seen:
                    out.append({"riga": n, "valore": u,
                                "tipo": testi.messaggio("script.controlla_token.kind_size", ROOT)})
    return out


def changed_files(base: str) -> list[Path]:
    """Files changed from a base commit to now, in the current repository."""
    r = subprocess.run(["git", "diff", "--name-only", base], capture_output=True, text=True, encoding="utf-8")
    return [Path(p) for p in r.stdout.splitlines() if p.strip()]


def main(argv: list[str]) -> int:
    """Print the findings per file. Always exit 0: it is a warning, not a block."""
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        print(testi.messaggio("script.controlla_token.usage", ROOT))
        return 1
    files = changed_files(argv[1]) if argv[0] == "--git" else [Path(a) for a in argv]
    total = 0
    for f in files:
        if f.suffix.lower() not in EXT or is_token_file(f) or not f.is_file():
            continue
        found = findings(f.read_text(encoding="utf-8", errors="replace"))
        total += len(found)
        print(testi.messaggio("script.controlla_token.file_line", ROOT,
                              mark="✓" if not found else "✗", file=f.as_posix()))
        for x in found:
            print(testi.messaggio("script.controlla_token.finding_line", ROOT,
                                  riga=x["riga"], tipo=x["tipo"], valore=x["valore"]))
    print(testi.messaggio("script.controlla_token.esito", ROOT, n=total))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
