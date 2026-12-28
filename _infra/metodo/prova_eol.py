"""Prova del pilota per G.8 (Metodo Yaoki R04): gli hook restano con LF in un clone nuovo su Windows.

Clona il repo documentale (solo l'ultimo commit) in una cartella temporanea con core.autocrlf=true,
come farebbe un PC nuovo, ed estrae soltanto .githooks/. Conta i caratteri CR in ogni hook:
devono essere 0, altrimenti bash non esegue l'hook. Non tocca la radice del Metodo.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_eol.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    """Clone, check out .githooks with autocrlf=true and count CR characters per hook."""
    sys.stdout.reconfigure(encoding="utf-8")
    tmp = Path(tempfile.mkdtemp(prefix="prova-eol-"))
    try:
        run = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
        run("clone", "-q", "--no-checkout", "--depth", "1", "-c", "core.autocrlf=true", ROOT.as_uri(), str(tmp / "clone"))
        clone = tmp / "clone"
        # as a real clone does: .gitattributes is in place before the hooks are written
        run("-C", str(clone), "checkout", "HEAD", "--", ".gitattributes")
        run("-C", str(clone), "checkout", "HEAD", "--", ".githooks")
        hooks = sorted(p for p in (clone / ".githooks").iterdir() if p.is_file())
        if not hooks:
            print(testi.messaggio("script.prova_eol.clone_failed", ROOT))
            return 1
        ok = True
        print(testi.messaggio("script.prova_eol.header", ROOT))
        for h in hooks:
            cr = h.read_bytes().count(b"\r")
            ok &= cr == 0
            print(testi.messaggio("script.prova_eol.row", ROOT,
                                  mark="✓" if cr == 0 else "✗", name=h.name, cr=cr))
        print(testi.messaggio("script.prova_eol.esito_ok" if ok else "script.prova_eol.esito_bad", ROOT))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
