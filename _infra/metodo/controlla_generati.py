"""Controllo unico dei file generati (Metodo Yaoki R04, punto N.19 parte 2, regola nucleo:1.3 «Ciò che si ricava dal codice si GENERA»).

Chiama la freschezza dei generatori che ne hanno una: AGENTS.md dei progetti (`gen_agents`), skill (`gen_skill`),
manuale (`gen_manuale`: il .tex deve essere uguale a quello che il generatore produrrebbe oggi). Il Piano porta l'ora di generazione
nel file, quindi la sua freschezza la dice già il Piano stesso (stati vecchi, commit mancanti); i comandi `/myaoki` stanno
fuori dal repository (`gen_comandi.py --scrivi`).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_generati.py     elenco dei file generati vecchi o mancanti; codice 1 se ce n'è uno
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_generati.py --commit   G.6, nel pre-commit: codice 3 se il .tex del manuale che entra
                                               nel commit (indice di Git) non è rigenerato; le copie vecchie nei progetti solo avviso
Per rigenerarli: gen_agents.py --scrivi, gen_skill.py --scrivi, gen_manuale.py.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import gen_agents  # noqa: E402
import gen_manuale  # noqa: E402
import gen_skill  # noqa: E402
from gen_comandi import STATE_TEXTS  # noqa: E402
import lista_radice  # noqa: E402
import testi  # noqa: E402



def copie_guardie_vecchie(repos: list[Path]) -> list[str]:
    """N.19 parte 6: for each repository that has copies of the guards in .metodo/, one line per copy of them (and model hook) old or missing."""
    import myaoki
    out = []
    for repo in repos:
        names = {rel for rel, _ in myaoki.guard_copies()}
        if not any((repo / rel).is_file() for rel in names):
            continue  # the repository was never aligned: nothing to keep fresh
        want = names | {rel for rel, _ in myaoki.model_hooks(repo)}
        out += [testi.messaggio("script.controlla_generati.guard_copy_line", ROOT,
                                path=f"{repo.as_posix()}/{c['file']}", state=testi.messaggio(STATE_TEXTS[c["stato"]], ROOT))
                for c in myaoki.copies_status(repo) if c["file"] in want and c["stato"] != "fresca"]
    return out


def copie_guardie_stato(root: Path = ROOT) -> list[dict]:
    """The guard copies of every repository under root in the format of the other status functions (fresca / vecchia / mancante)."""
    out = []
    for line in copie_guardie_vecchie(gen_agents.repositories(root)):
        path, state = line.rsplit(": ", 1)
        out.append({"repo": path, "stato": state})
    return out


STATUS = [gen_agents.status, gen_skill.status, copie_guardie_stato]


def manuale_saltato(root: Path) -> str | None:
    """R.3: why the manual is not checked (the exported copy does not carry it), or None when it must be checked."""
    if lista_radice.e_copia(root) and not (root / "_docs" / "manuale").exists():
        return testi.messaggio("script.controlla_generati.manual_skipped", root)
    return None


def manuale_vecchio(root: Path, render=None) -> bool:
    """True when the manual .tex is missing or differs from what the generator would write now."""
    if manuale_saltato(root):
        return False
    tex = gen_manuale.output_dir(root) / f"{gen_manuale.OUT_NAME}.tex"
    render = render or (lambda r: gen_manuale.document(gen_manuale.load_index(r), r))
    return not tex.is_file() or tex.read_text(encoding="utf-8").replace("\r\n", "\n") != render(root).replace("\r\n", "\n")


TEX_REL = "_docs/manuale/METODO-YAOKI.tex"


def from_index(root: Path, rel: str) -> str | None:
    """Text of a file as it is in the Git index (what goes into the commit); None if it is not there."""
    result = subprocess.run(["git", "-C", str(root), "show", f":{rel}"], capture_output=True)
    return result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n") if result.returncode == 0 else None


def manuale_del_commit_vecchio(root: Path) -> bool:
    """G.6: True when the manual .tex in the Git index differs from what gen_manuale writes from the indexed sources."""
    index_rel = gen_manuale.index_path(Path()).as_posix()
    index_text, tex = from_index(root, index_rel), from_index(root, TEX_REL)
    if index_text is None or tex is None:
        return False  # no manual in this repository (an old commit, or a copy of _infra only, as in G.12): nothing to keep fresh
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / index_rel).parent.mkdir(parents=True, exist_ok=True)
        (base / index_rel).write_text(index_text, encoding="utf-8")
        index = json.loads(index_text)
        chapters = [c for part in index.get("parti") or [] for c in part.get("capitoli") or []]
        rels = [rel for entry in chapters + list(index.get("appendici") or []) for rel in entry.get("file") or []]
        for rel in rels:
            text = from_index(root, rel)
            if text is None:
                return True  # a source of the manual is not in the commit: the .tex cannot be fresh
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            (base / rel).write_text(text, encoding="utf-8")
        return tex != gen_manuale.document(gen_manuale.load_index(base), base)


def controllo_commit(root: Path = ROOT, copie=None) -> int:
    """G.6 in the pre-commit: 3 if the manual .tex of the commit is old, 2 if the check cannot run, else 0 (old copies in the projects are only a warning)."""
    if subprocess.run(["git", "-C", str(root), "rev-parse", "--git-dir"], capture_output=True).returncode != 0:
        print(testi.messaggio("script.controlla_generati.not_a_git_repo", root))
        return 2
    if copie is None:
        copie = problemi_copie if (root / "AGENTS.md").is_file() else (lambda r: [])  # without the core there are no copies to compare
    for p in copie(root):
        print(testi.messaggio("script.controlla_generati.warning_copy", root, problema=p))
    if manuale_del_commit_vecchio(root):
        print(testi.messaggio("script.controlla_generati.block_stale", root, file=TEX_REL))
        print(testi.messaggio("script.controlla_generati.regenerate", root))
        return 3
    return 0


def problemi_copie(root: Path = ROOT) -> list[str]:
    """One line per old or missing copy in the projects (AGENTS.md, skills, guards)."""
    out = []
    for status in STATUS:
        for s in status(root):
            if s["stato"] != "fresca":
                name = s["repo"] + (f" / {s['modulo']}" if "modulo" in s else "")
                out.append(testi.messaggio("script.controlla_generati.copy_state_line", root,
                                           path=name, state=testi.messaggio(STATE_TEXTS[s["stato"]], root)))
    return out


def problemi(root: Path = ROOT) -> list[str]:
    """One line per generated file that is old or missing."""
    out = problemi_copie(root)
    if manuale_vecchio(root):
        out.append(testi.messaggio("script.controlla_generati.manual_old", root))
    return out


def main(argv: list[str]) -> int:
    """Print the old or missing generated files; exit 1 if there are any."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--commit" in argv:
        return controllo_commit(ROOT)
    bad = problemi(ROOT)
    for p in bad:
        print(testi.messaggio("script.controlla_generati.problem_line", ROOT, problema=p))
    if manuale_saltato(ROOT):
        print(testi.messaggio("script.controlla_generati.skipped_manual", ROOT, motivo=manuale_saltato(ROOT)))
    print(testi.messaggio("script.controlla_generati.esito_problems", ROOT, n=len(bad)) if bad
          else testi.messaggio("script.controlla_generati.esito_ok", ROOT))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
