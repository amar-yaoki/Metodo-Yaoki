"""Prova del pilota per N.2 (Metodo Yaoki R04): AGENTS.md generato in ogni repository di progetto.

In una cartella temporanea costruisce una radice del Metodo finta con due progetti con repository e uno
senza, poi prova: copia mancante, scritta, nucleo cambiato, ritocco a mano, progetto nuovo.
Alla fine dice lo stato vero dei repository della radice del Metodo. Non scrive nulla fuori dalla cartella temporanea.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_agents.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_agents as ga  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def states(root: Path) -> dict:
    return {s["repo"]: s["stato"] for s in ga.status(root)}


def words(seen):
    """The states in the language of the root (R.5); anything else as it is."""
    if isinstance(seen, dict):
        return ", ".join(f"{repo}: {words(state)}" for repo, state in seen.items())
    return testi.messaggio(ga.STATE_TEXTS[seen], ROOT) if seen in ga.STATE_TEXTS else seen


def main() -> int:
    """Run the five steps and print what happened, in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    ok = True

    def check(what: str, good: bool, seen) -> None:
        nonlocal ok
        ok &= good
        print(testi.messaggio("script.prova_agents.check_line", ROOT,
                              mark="✓" if good else "✗", what=what, seen=words(seen)))

    with tempfile.TemporaryDirectory(prefix="prova-agents-") as tmp:
        root = Path(tmp)
        (root / "AGENTS.md").write_text("# Nucleo\n- Regola uno.\n", encoding="utf-8")
        for repo in ("PJ-uno/app", "PJ-due/app"):
            (root / repo / ".git").mkdir(parents=True)
        (root / "PJ-senza-repo" / "app").mkdir(parents=True)
        s = states(root)
        check(testi.messaggio("script.prova_agents.case_missing", ROOT),
              set(s.values()) == {"mancante"} and len(s) == 2, s)
        ga.write(root)
        first = (root / "PJ-uno" / "app" / "AGENTS.md").read_text(encoding="utf-8").splitlines()[0]
        s = states(root)
        check(testi.messaggio("script.prova_agents.case_written", ROOT),
              set(s.values()) == {"fresca"} and "NON MODIFICARE" in first, s)
        check(testi.messaggio("script.prova_agents.case_no_repo", ROOT),
              not (root / "PJ-senza-repo" / "app" / "AGENTS.md").exists(), testi.messaggio("script.prova_agents.no_file", ROOT))
        (root / "AGENTS.md").write_text("# Nucleo\n- Regola uno.\n- Regola due.\n", encoding="utf-8")
        s = states(root)
        check(testi.messaggio("script.prova_agents.case_changed", ROOT), set(s.values()) == {"vecchia"}, s)
        ga.write(root)
        f = root / "PJ-due" / "app" / "AGENTS.md"
        f.write_text(f.read_text(encoding="utf-8") + "- ritocco a mano\n", encoding="utf-8")
        s = states(root)
        check(testi.messaggio("script.prova_agents.case_edited", ROOT),
              s == {"PJ-due/app": "vecchia", "PJ-uno/app": "fresca"}, s)
        (root / "PJ-futuro" / "app" / ".git").mkdir(parents=True)
        s = states(root)
        check(testi.messaggio("script.prova_agents.case_new", ROOT),
              s.get("PJ-futuro/app") == "mancante", s)

    print(testi.messaggio("script.prova_agents.status_header", ROOT))
    for s in ga.status():
        print(testi.messaggio("script.prova_agents.repo_line", ROOT, repo=s["repo"], state=words(s["stato"])))
    print(testi.messaggio("script.prova_agents.esito_ok" if ok else "script.prova_agents.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
