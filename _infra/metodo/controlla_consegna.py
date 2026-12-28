"""Controllo della nota CONSEGNA di un meccanico esterno (Metodo Yaoki R04, punto IA.2).

La Regia lo lancia quando arriva una consegna (passo 1 di «Come la Regia controlla una consegna»,
`_docs/metodo/collaborazione-ia/SKILL.md`). La nota si chiama `CONSEGNA-<SIGLA>-<ID>-<modello>.md` e ha le cinque
sezioni del modello di brief (titolo «## <nome>»), ognuna una volta sola e non vuota. Con `--ramo` il ramo della
consegna deve essere `ia/<modello>/<ID>`, con lo stesso modello e ID della nota; `main` e `master` sono respinti.
Con `--brief` (IA.3) i file toccati devono stare tra i «File ammessi» del brief, più la nota stessa (Regola 6):
dal ramo `git diff --name-only --no-renames <base>...<ramo>`, oppure dalle righe `diff --git` di una `--patch`.
Rinomine e cancellazioni contano (vecchio e nuovo percorso); i percorsi si confrontano con `/`.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_consegna.py _interchange/CONSEGNA-<SIGLA>-<ID>-<modello>.md [--ramo ia/<modello>/<ID>]
        [--brief <brief.md> (--base <rif> con --ramo | --patch <file.patch>)]
Uscita: 0 consegna in regola · 3 nota, ramo o file toccati non in regola (consegna respinta)
· 2 uso sbagliato, file non leggibile o git non risponde.
"""
import re
import subprocess
import sys
from pathlib import Path

from controlla_brief import BLOCK_CODE, INGLESE as BRIEF_EN, italian_titles, sections, titles
import testi

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = ["Fatto", "Non fatto", "File toccati", "Comandi eseguiti", "Domande"]
# R.5: the English names of the same sections.
INGLESE = {"Fatto": "Done", "Non fatto": "Not done", "File toccati": "Files touched", "Comandi eseguiti": "Commands run",
           "Domande": "Questions"}
NOTE_NAME = re.compile(r"^CONSEGNA-(?P<sigla>[A-Z][A-Z0-9]*)-(?P<id>[A-Z]{1,3}\.\d+)-(?P<model>[a-z0-9][a-z0-9.\-]*)\.md$")
BRANCH = re.compile(r"^ia/(?P<model>[^/]+)/(?P<id>[^/]+)$")
PROTECTED = ("main", "master")
ALLOWED_LINE = re.compile(r"^\s*-\s+`([^`]+)`", re.M)
PATCH_FILES = re.compile(r"^diff --git a/(.+?) b/(.+)$", re.M)
OPTIONS = ("--ramo", "--brief", "--base", "--patch")


def note_problems(name: str, text: str) -> list[str]:
    """What is wrong with the note: name out of form, sections missing, empty or repeated (empty list = in order)."""
    out = []
    if not NOTE_NAME.match(name):
        out.append(testi.messaggio("script.controlla_consegna.bad_note_name", ROOT, nome=name))
    found = italian_titles(sections(text), INGLESE)
    seen = titles(text, INGLESE)
    out += [testi.messaggio("script.controlla_consegna.repeated_section", ROOT, sezione=n)
            for n in REQUIRED if seen.count(n) > 1]
    for n in REQUIRED:
        if n not in found:
            out.append(testi.messaggio("script.controlla_consegna.missing_section", ROOT, sezione=n))
        elif not found[n]:
            out.append(testi.messaggio("script.controlla_consegna.empty_section", ROOT, sezione=n))
    return out


def branch_problems(name: str, branch: str) -> list[str]:
    """What is wrong with the delivery branch compared with the note name (empty list = in order)."""
    if branch in PROTECTED:
        return [testi.messaggio("script.controlla_consegna.protected_branch", ROOT, ramo=branch)]
    m = BRANCH.match(branch)
    if not m:
        return [testi.messaggio("script.controlla_consegna.bad_branch_form", ROOT, ramo=branch)]
    note = NOTE_NAME.match(name)
    if not note:
        return []
    out = []
    if m["model"] != note["model"]:
        out.append(testi.messaggio("script.controlla_consegna.model_mismatch", ROOT,
                                   ramo=branch, branch_model=m["model"], note_model=note["model"]))
    if m["id"] != note["id"]:
        out.append(testi.messaggio("script.controlla_consegna.id_mismatch", ROOT,
                                   ramo=branch, branch_id=m["id"], note_id=note["id"]))
    return out


def allowed_files(brief_text: str) -> list[str]:
    """Paths listed as `- `path`` in the brief's «File ammessi» section (empty list = none readable)."""
    body = italian_titles(sections(brief_text), BRIEF_EN).get("File ammessi", "")
    return [p.strip().replace("\\", "/") for p in ALLOWED_LINE.findall(body)]


def branch_files(base: str, branch: str) -> list[str]:
    """Files touched by the branch since it left base; a rename gives old and new path (raises on git error)."""
    out = subprocess.run(["git", "diff", "--name-only", "--no-renames", f"{base}...{branch}"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return [line for line in out.splitlines() if line]


def patch_files(patch_text: str) -> list[str]:
    """Files touched by a patch: both sides of every `diff --git a/<old> b/<new>` line."""
    return [p for pair in PATCH_FILES.findall(patch_text) for p in pair]


def outside_brief(touched: list[str], allowed: list[str], note_name: str) -> list[str]:
    """Touched files that are neither allowed by the brief nor the CONSEGNA note itself, sorted, without repeats."""
    ok = set(allowed)
    return sorted({t for t in (p.replace("\\", "/") for p in touched)
                   if t not in ok and t.rsplit("/", 1)[-1] != note_name})


def parse(args: list[str]) -> tuple[list[str], dict[str, str]] | None:
    """Positional arguments and options; None if an option has no value or is repeated."""
    rest, opts = [], {}
    i = 0
    while i < len(args):
        if args[i] in OPTIONS:
            if i + 1 >= len(args) or args[i] in opts:
                return None
            opts[args[i]] = args[i + 1]
            i += 2
        else:
            rest.append(args[i])
            i += 1
    return rest, opts


def usage() -> int:
    print(testi.messaggio("script.controlla_consegna.usage", ROOT))
    return 2


def main(argv: list[str]) -> int:
    """Print ✓/✗ for the note (branch, touched files) given as arguments; exit 3 if the delivery is rejected."""
    sys.stdout.reconfigure(encoding="utf-8")
    parsed = parse(argv[1:])
    if parsed is None or len(parsed[0]) != 1:
        return usage()
    args, opts = parsed
    branch, brief = opts.get("--ramo"), opts.get("--brief")
    if brief is not None and not ((branch and "--base" in opts) or "--patch" in opts):
        return usage()
    if brief is None and ("--base" in opts or "--patch" in opts):
        return usage()
    path = Path(args[0])
    try:
        text = path.read_text(encoding="utf-8")
        brief_text = Path(brief).read_text(encoding="utf-8") if brief else ""
        patch_text = Path(opts["--patch"]).read_text(encoding="utf-8") if "--patch" in opts else None
    except OSError as exc:
        print(testi.messaggio("script.controlla_consegna.unreadable", ROOT,
                              file=exc.filename, errore=exc))
        return 2
    found = note_problems(path.name, text)
    if branch is not None:
        found += branch_problems(path.name, branch)
    if brief is not None:
        allowed = allowed_files(brief_text)
        if patch_text is not None:
            touched = patch_files(patch_text)
        else:
            try:
                touched = branch_files(opts["--base"], branch)
            except (OSError, subprocess.CalledProcessError) as exc:
                print(testi.messaggio("script.controlla_consegna.git_error", ROOT, ramo=branch,
                                      errore=getattr(exc, "stderr", "") or exc))
                return 2
        if not allowed:
            found.append(testi.messaggio("script.controlla_consegna.brief_no_allowed", ROOT,
                                         brief=Path(brief).name))
        else:
            found += [testi.messaggio("script.controlla_consegna.file_outside_brief", ROOT, file=f)
                      for f in outside_brief(touched, allowed, path.name)]
    for p in found:
        print(testi.messaggio("script.controlla_consegna.problem_line", ROOT, problema=p))
    if found:
        print(testi.messaggio("script.controlla_consegna.esito_rejected", ROOT, n=len(found)))
        return BLOCK_CODE
    on_branch = testi.messaggio("script.controlla_consegna.esito_branch", ROOT, ramo=branch) if branch else ""
    in_brief = testi.messaggio("script.controlla_consegna.esito_brief", ROOT, n=len(set(touched))) if brief else ""
    print(testi.messaggio("script.controlla_consegna.esito_ok", ROOT, n=len(REQUIRED), tot=len(REQUIRED),
                          branch_part=on_branch, brief_part=in_brief))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
