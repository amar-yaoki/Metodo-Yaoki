"""Prova del pilota per N.3 (Metodo Yaoki R04): i moduli del Metodo.

Elenca i moduli _docs/metodo/<modulo>/SKILL.md con nome, «quando si carica» e righe (limite 150),
poi ripete i due controlli dello spostamento: nessun riferimento rotto e nessuna informazione persa.
Non scrive nulla.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_moduli.py
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import testi  # noqa: E402

LIMIT = 150
FRONT = re.compile(r"\A---\nname: (?P<name>[a-z0-9-]+)\ndescription: (?P<desc>.+?)\n---\n", re.DOTALL)


def modules(root: Path = ROOT) -> list[dict]:
    """Every module: folder, declared name, description, lines, and whether it is well formed."""
    out = []
    for f in sorted((root / "_docs" / "metodo").glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
        m = FRONT.match(text)
        lines = len(text.splitlines())
        out.append({"modulo": f.parent.name, "nome": m["name"] if m else None, "quando": m["desc"] if m else "",
                    "righe": lines, "ok": bool(m) and m["name"] == f.parent.name and lines <= LIMIT})
    return out


def main() -> int:
    """List the modules, then rerun the reference and map checks."""
    sys.stdout.reconfigure(encoding="utf-8")
    mods = modules()
    print(testi.messaggio("script.prova_moduli.header", ROOT, limit=LIMIT, n=len(mods)))
    for m in mods:
        print(testi.messaggio("script.prova_moduli.row", ROOT, mark="✓" if m["ok"] else "✗",
                              module=f"{m['modulo']:<17}", lines=f"{m['righe']:>4}", when=m["quando"]))
    ok = all(m["ok"] for m in mods)
    for script in ("controlla_riferimenti.py", "controlla_mappa.py"):
        r = subprocess.run([sys.executable, str(HERE / script)], capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
        esito = next((l for l in reversed(r.stdout.splitlines()) if l.startswith("ESITO")),
                     testi.messaggio("script.prova_moduli.no_result", ROOT))
        ok &= r.returncode == 0
        print(testi.messaggio("script.prova_moduli.check_line", ROOT, mark="✓" if r.returncode == 0 else "✗",
                              script=script, result=esito.removeprefix("ESITO: ")))
    print(testi.messaggio("script.prova_moduli.esito_ok" if ok else "script.prova_moduli.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
