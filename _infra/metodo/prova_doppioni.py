"""Prova del pilota per X.1 (Metodo Yaoki R04): ogni regola scritta sta in un posto solo.

1. Controlla i file veri del metodo: per ogni regola il file di casa e nessuna copia altrove.
2. In una copia temporanea rimette apposta «--no-verify» in un modulo: il controllo deve trovarla e dire dove.
Il repository vero non viene toccato.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_doppioni.py
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_doppioni as cd  # noqa: E402
import originali  # noqa: E402
import prova_comune  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PLANTED = "_docs/metodo/sessione-memoria/SKILL.md"


def main() -> int:
    """Check the real files, then a planted copy in a temporary clone."""
    sys.stdout.reconfigure(encoding="utf-8")
    config = json.loads(cd.RULES.read_text(encoding="utf-8"))
    print(testi.messaggio("script.prova_doppioni.header", ROOT))
    real = cd.scan(cd.ROOT, config)
    for r in real:
        copies = (testi.messaggio("script.prova_doppioni.no_copies", ROOT)
                  if not r["problemi"] else "; ".join(r["problemi"]))
        print(testi.messaggio("script.prova_doppioni.row", ROOT,
                              mark="✓" if not r["problemi"] else "✗",
                              rule=cd.shown(r["regola"]), home=r["casa"], copies=copies))
    real_ok = not any(r["problemi"] for r in real)

    with tempfile.TemporaryDirectory(prefix="prova-doppioni-") as tmp:
        for pattern in config["file"]:
            for p in cd.ROOT.glob(pattern):
                # in the public copy the check reads the Italian twin (R.5): the same file goes along
                for source in {p, originali.percorso(cd.ROOT, p.relative_to(cd.ROOT).as_posix(), "it")}:
                    dest = Path(tmp) / source.relative_to(cd.ROOT)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, dest)
        prova_comune.stessa_lingua(Path(tmp))
        target = originali.percorso(Path(tmp), PLANTED, "it")
        target.write_text(target.read_text(encoding="utf-8") + "\nNON usare --no-verify.\n", encoding="utf-8")
        planted = {r["regola"]: r["problemi"] for r in cd.scan(Path(tmp), config)}
    found = planted["no_verify"]
    caught = any(PLANTED in p for p in found)
    result = (testi.messaggio("script.prova_doppioni.found", ROOT, detail=found[0]) if caught
              else testi.messaggio("script.prova_doppioni.not_found", ROOT))
    print(testi.messaggio("script.prova_doppioni.planted_line", ROOT,
                          mark="✓" if caught else "✗", path=PLANTED, result=result))

    ok = real_ok and caught
    print(testi.messaggio("script.prova_doppioni.esito_ok" if ok else "script.prova_doppioni.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
