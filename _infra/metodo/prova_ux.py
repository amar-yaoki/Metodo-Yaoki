"""Prova del pilota per A.2 (Metodo Yaoki R04): il controllo dei valori scritti a mano fuori dai token.

Scrive in una cartella temporanea quattro file finti (uno pulito, uno con valori a mano, un file di token,
un file che definisce token con --nome) e controlla che solo il secondo venga segnalato.
La regola axe-core è in _docs/metodo/ux/axe-playwright.md: la collega ogni progetto ai suoi test di flusso.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_ux.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_token as ct  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    "Pulsante.vue": ('<button class="bg-primary px-4 rounded-md">Salva</button>\n<style>.b{color:var(--c-primary);margin:0}</style>',
                     "script.prova_ux.file_clean", 0),
    "Scheda.vue": ('<div class="p-[13px] text-[#1a2b3c]">x</div>\n<style>.c{color:#ff0000;font-size:0.9rem}</style>',
                   "script.prova_ux.file_manual", 4),
    "tokens.css": (":root{--c-primary:#2563eb;--space-2:8px}", "script.prova_ux.file_tokens", None),
    "base.css": (":root { --c-line: #dde1ec; } body { color: var(--c-text); }", "script.prova_ux.file_define", 0),
}


def main() -> int:
    """Run the check on the fake files and compare with the expected counts."""
    sys.stdout.reconfigure(encoding="utf-8")
    ok = True
    print(testi.messaggio("script.prova_ux.header", ROOT))
    with tempfile.TemporaryDirectory(prefix="prova-ux-") as tmp:
        for name, (text, what, expected) in FILES.items():
            path = Path(tmp) / name
            path.write_text(text, encoding="utf-8")
            if ct.is_token_file(path):
                good = expected is None
                print(testi.messaggio("script.prova_ux.row_skipped", ROOT,
                                      mark="✓" if good else "✗", what=testi.messaggio(what, ROOT)))
            else:
                found = ct.findings(text)
                good = len(found) == expected
                print(testi.messaggio("script.prova_ux.row_found", ROOT,
                                      mark="✓" if good else "✗", what=testi.messaggio(what, ROOT),
                                      found=len(found), expected=expected))
                for f in found:
                    print(testi.messaggio("script.prova_ux.item_line", ROOT,
                                          line=f["riga"], kind=f["tipo"], value=f["valore"]))
            ok &= good
    print(testi.messaggio("script.prova_ux.esito_ok" if ok else "script.prova_ux.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
