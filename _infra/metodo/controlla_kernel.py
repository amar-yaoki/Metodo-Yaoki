"""Controllo del Kernel (Metodo Yaoki R04, punto K.1): chi tocca il kernel lo dichiara e porta un test.

Ogni progetto ha un KERNEL.md nella radice del suo repository (modello: _docs/metodo/kernel-fla/SKILL.md).
Le sezioni che la macchina legge:
    ## Invarianti        le primitive stabili; se cambiano serve un ADR («ADR-012» nel messaggio)
    ## File del kernel   percorsi (anche con * e **), uno per riga: - `percorso`
    ## Test              percorsi dei test, stesso formato
    ## Controllo         - Blocco dal: AAAA-MM-GG (prima di quel giorno il controllo avvisa soltanto)
    ## Componenti unici  - `file` — montato in: `posto`, `posto` (K.2: il componente si monta solo da quei posti)
R.5: valgono anche i titoli inglesi (Invariants, Kernel files, Tests, Check, Unique components; «Blocking from:»).
Un commit che tocca un file del kernel ha la riga «Kernel: <motivo>» e almeno un file di test.
Vale per qualsiasi linguaggio: conta solo il percorso dei file. Un test nel commit è un freno, non una prova.

Uso:
    py controlla_kernel.py <file del messaggio>   hook commit-msg (codice 3 = blocco)
    py controlla_kernel.py --range                 CI e Piano: i commit dal primo KERNEL.md (codice 3 = blocco)
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_kernel.py --copie [--scrivi]
        (solo dalla radice del Metodo) copie generate in <repo>/.metodo/: fresca / vecchia / mancante
"""
import fnmatch
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # R.5: testi.py, when it is next to the script
ROOT = HERE.parents[1]
BLOCK_CODE = 3
COPY_STATES = {"fresca": "script.controlla_kernel.copy_fresca", "vecchia": "script.controlla_kernel.copy_vecchia",
               "mancante": "script.controlla_kernel.copy_mancante"}
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one
COPY = Path(".metodo") / "controlla_kernel.py"
HEADER = ("# GENERATO da _infra/metodo/controlla_kernel.py con --copie --scrivi — NON MODIFICARE:\n"
          "# si cambia l'originale e si rigenera (Metodo Yaoki, K.1).\n")
DECLARATION = re.compile(r"^Kernel:\s*(\S.*)$", re.IGNORECASE | re.MULTILINE)
ADR = re.compile(r"\bADR-[A-Z]*-?\d+", re.IGNORECASE)
PATH_LINE = re.compile(r"^-\s*`([^`]+)`")
BLOCK_LINE = re.compile(r"^-\s*(?:Blocco dal|Blocking from):\s*(\d{4}-\d{2}-\d{2})", re.IGNORECASE)
UNIQUE_LINE = re.compile(r"^-\s*`([^`]+)`.*?(?:montato|mounted) in:(.*)$", re.IGNORECASE)
IMPORT_LINE = re.compile(r"""^\s*(?:import|from)\b|^\s*export\b.*\bfrom\b|\bfrom\s*['"]|\bimport\s*\(|\brequire(?:_once)?\s*[('"]""")


def _invariant(out: dict, s: str) -> None:
    """«## Invarianti»: every non-empty line is kept."""
    out["invarianti"] += s + "\n" if s else ""


def _path_in(key: str):
    """«## File del kernel» and «## Test»: a reader that keeps the `percorso` lines under `key`."""
    def add(out: dict, s: str) -> None:
        """Keep the path of a `- `percorso`` line."""
        if m := PATH_LINE.match(s):
            out[key].append(m.group(1))
    return add


def _block_date(out: dict, s: str) -> None:
    """«## Controllo»: the «Blocco dal» date."""
    if m := BLOCK_LINE.match(s):
        out["blocco_dal"] = date.fromisoformat(m.group(1))


def _unique(out: dict, s: str) -> None:
    """«## Componenti unici» (K.2): the file and the places it is mounted in."""
    if m := UNIQUE_LINE.match(s):
        out["componenti"].append({"file": m.group(1), "montato_in": re.findall(r"`([^`]+)`", m.group(2))})


SECTIONS = {"invarianti": _invariant, "file del kernel": _path_in("file"), "test": _path_in("test"),
            "controllo": _block_date, "componenti unici": _unique,  # section title -> how its lines are read
            # R.5: the English titles of the public copy (KERNEL.md in English)
            "invariants": _invariant, "kernel files": _path_in("file"), "tests": _path_in("test"),
            "check": _block_date, "unique components": _unique}


def parse_kernel(text: str) -> dict:
    """The machine-read sections of a KERNEL.md."""
    out = {"invarianti": "", "file": [], "test": [], "blocco_dal": None, "componenti": []}
    read = None
    for line in text.splitlines():
        if line.startswith("## "):
            read = SECTIONS.get(line[3:].strip().lower())
        elif read:
            read(out, line.strip())
    return out


def matches(path: str, pattern: str) -> bool:
    """True when the path matches a KERNEL.md pattern (`*` and `**` cross folders)."""
    return fnmatch.fnmatchcase(path, pattern.replace("**", "*"))


def mounts(text: str, component: str) -> bool:
    """True when the text opens a tag with the component's name or imports it (K.2; any language)."""
    name, suffix = Path(component).stem, re.escape(Path(component).suffix)
    if re.search(rf"<{re.escape(name)}(?=[\s>/])", text):
        return True
    wanted = re.compile(rf"(?<![\w-]){re.escape(name)}(?:{suffix})?(?![\w-])")
    return any(IMPORT_LINE.search(line) and wanted.search(line) for line in text.splitlines())


def not_a_screen(path: str) -> bool:
    """True for a test or a document: it may name a unique component without mounting it in a screen (K.2)."""
    p = Path(path)
    return (p.suffix.lower() in (".md", ".txt", ".rst") or p.name.startswith("test_")
            or any(tag in p.name for tag in (".test.", ".spec.", "_test."))
            or any(part in ("tests", "test", "__tests__", "e2e") for part in p.parts[:-1]))


def mounted_outside(components: list[dict], contents: dict[str, str]) -> list[tuple[str, str]]:
    """(file, component) for each file that mounts a unique component outside its places (K.2); tests and documents are free."""
    return [(path, c["file"]) for path, text in contents.items() for c in components
            if path != c["file"] and not not_a_screen(path) and not any(matches(path, p) for p in c["montato_in"])
            and mounts(text, c["file"])]


def stale_paths(kernel: dict, existing: list[str]) -> list[str]:
    """Kernel and test paths that no longer match any file."""
    return [p for p in kernel["file"] + kernel["test"] if not any(matches(f, p) for f in existing)]


def check_commit(kernel_text: str | None, old_kernel_text: str | None, message: str, files: list[str],
                 existing: list[str], today: date) -> dict:
    """Problems (block after the date), warnings (never block) and kernel files touched by one commit."""
    if kernel_text is None:
        return {"problemi": [], "avvisi": [_msg("script.controlla_kernel.no_kernel")], "blocca": False, "kernel": []}
    k = parse_kernel(kernel_text)
    touched = [f for f in files if any(matches(f, p) for p in k["file"])]
    problems = []
    if touched and not DECLARATION.search(message):
        problems.append(_msg("script.controlla_kernel.no_reason", files=", ".join(touched)))
    if touched and not any(matches(f, p) for f in files for p in k["test"]):
        problems.append(_msg("script.controlla_kernel.no_test", paths=", ".join(k["test"])))
    if old_kernel_text is not None and parse_kernel(old_kernel_text)["invarianti"] != k["invarianti"] and not ADR.search(message):
        problems.append(_msg("script.controlla_kernel.invariants_no_adr"))
    warnings = [_msg("script.controlla_kernel.stale_path", path=p) for p in stale_paths(k, existing)]
    blocks = bool(problems) and k["blocco_dal"] is not None and today >= k["blocco_dal"]
    return {"problemi": problems, "avvisi": warnings, "blocca": blocks, "kernel": touched}


def git(repo: Path, *args: str) -> str | None:
    """Output of a git command in the repository, or None when it fails."""
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else None


def staged_text(repo: Path, path: str) -> str | None:
    """The staged content of a file, whatever its encoding; None when it is not in the index (deleted)."""
    r = subprocess.run(["git", "-C", str(repo), "show", f":{path}"], capture_output=True)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else None


def _msg(key: str, **fields) -> str:
    """R.5: a line of the single dictionary; a copy alone (no testi.py next to it) says the key with its data."""
    try:
        import testi
        return testi.messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


def message_text(repo: Path, key: str, **fields: str) -> str:
    """A line of the single dictionary in the project's language; without the dictionary, the key with its data."""
    try:
        import impostazioni
        import testi
        try:
            language = impostazioni.load(repo)["lingua"]
        except impostazioni.ImpostazioniError:
            language = "en"
        return testi.t(key, language).format(**fields)
    except (ImportError, OSError, KeyError, ValueError):
        return f"{key}: " + ", ".join(f"{k}={v}" for k, v in fields.items())


def check_range(repo: Path, today: date | None = None, avanzamento=None) -> list[dict]:
    """Commits after the first KERNEL.md that touch the kernel or break the rule (CI and Piano).

    Without `today` each commit is judged on its own date: an old commit never turns a CI red later.
    `avanzamento(testo)` (optional) is called before each commit (`commit del Kernel 3 di 40`): it is only a function,
    so this copy in the projects stays standard library and needs no `avanzamento` module.
    """
    first = (git(repo, "log", "--format=%H", "--diff-filter=A", "--", "KERNEL.md") or "").split()
    if not first:
        return []
    out = []
    # M.16: the whole range is read with a fixed number of git commands (log, diff-tree --stdin, cat-file --batch),
    # never one per commit; the judgement of each commit is the same as before
    heads = {}
    for record in (git(repo, "log", "--reverse", "--format=%H%x1f%h%x1f%cs%x1f%P%x1f%B%x1e", f"{first[-1]}..HEAD") or "").split("\x1e"):
        if record.strip():
            sha, short, day, parents, message = record.lstrip("\n").split("\x1f", 4)
            heads[sha] = (short, day, parents.split(), message)
    shas = list(heads)
    pairs = [(p, sha) for sha in shas for p in heads[sha][2]]
    changed = _diff_pairs(repo, pairs)
    kernels = _kernel_texts(repo, set(shas) | {p for p, _ in pairs})
    for numero, sha in enumerate(shas, 1):
        if avanzamento is not None:
            avanzamento(_msg("script.controlla_kernel.commit_progress", n=numero, total=len(shas)))
        short, day, parents, message = heads[sha]
        head = (short, day)
        kernel = kernels.get(sha)
        if len(parents) > 1:  # U.5: a merge is judged only on what differs from every parent
            files = sorted(set.intersection(*[set(changed[(p, sha)]) for p in parents]))
            olds = [kernels.get(p) for p in parents]
            old = kernel if kernel in olds else olds[0]
        else:
            files = changed[(parents[0], sha)] if parents else []
            old = kernels.get(parents[0]) if parents else None
        # the existing files only feed the stale-path warnings, which the range does not report
        r = check_commit(kernel, old, message, files, [], today or date.fromisoformat(head[1]))
        if r["kernel"] or r["problemi"]:
            m = DECLARATION.search(message)
            out.append({"commit": head[0], "data": head[1], "titolo": message.strip().splitlines()[0][:80],
                        "motivo": m.group(1).strip() if m else "", "problemi": r["problemi"], "blocca": r["blocca"]})
    return out


def copies_status(root: Path = ROOT) -> list[dict]:
    """Generated copies in the project repositories (same discovery as AGENTS.md, N.2)."""
    sys.path.insert(0, str(HERE))
    import gen_agents
    source = HEADER + Path(__file__).read_text(encoding="utf-8")
    out = []
    for repo in gen_agents.repositories(root):
        copy = repo / COPY
        state = "mancante" if not copy.is_file() else "fresca" if copy.read_text(encoding="utf-8") == source else "vecchia"
        out.append({"repo": repo.relative_to(root).as_posix(), "stato": state})
    return out


def write_copies(root: Path = ROOT, source: str | None = None) -> list[str]:
    """Write the copies (only .metodo/controlla_kernel.py; the commit is up to whoever keeps that repository).

    G.24: the source is checked first with the projects' code standard; a copy that does not pass is
    not written and the reason (which function or class has no docstring) is printed.
    """
    import copie_pulite
    text = Path(__file__).read_text(encoding="utf-8") if source is None else source
    bad = copie_pulite.problems(COPY.name, text)
    if bad:
        print(_msg("script.controlla_kernel.copy_not_written", file=COPY.as_posix()))
        for p in bad:
            print(f"  · {p}")
        return []
    content = HEADER + text
    written = []
    for s in copies_status(root):
        if s["stato"] != "fresca":
            copy = root / s["repo"] / COPY
            copy.parent.mkdir(exist_ok=True)
            copy.write_text(content, encoding="utf-8", newline="\n")
            written.append(s["repo"])
    return written


def _diff_pairs(repo: Path, pairs: list[tuple[str, str]]) -> dict:
    """Files changed between each (parent, commit) pair, with one `git diff-tree --stdin` for all of them."""
    if not pairs:
        return {}
    r = subprocess.run(["git", "-C", str(repo), "diff-tree", "--stdin", "-r", "--always", "--name-only"],
                       input="".join(f"{p} {c}\n" for p, c in pairs), capture_output=True, text=True, encoding="utf-8")
    lines = r.stdout.split("\n") if r.returncode == 0 else []
    out, i = {}, 0
    for k, (parent, sha) in enumerate(pairs):
        while i < len(lines) and lines[i] != parent:  # --always: every pair starts with the parent's line
            i += 1
        i += 1
        nxt = pairs[k + 1][0] if k + 1 < len(pairs) else None
        files = []
        while i < len(lines) and lines[i] and lines[i] != nxt:
            files.append(lines[i])
            i += 1
        out[(parent, sha)] = files
    return out


def _kernel_texts(repo: Path, shas: set[str]) -> dict:
    """KERNEL.md of each commit (missing when the commit has none), with one `git cat-file --batch`."""
    order = sorted(shas)
    if not order:
        return {}
    r = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input="".join(f"{s}:KERNEL.md\n" for s in order).encode(),
                       capture_output=True)
    data, pos, out = r.stdout, 0, {}
    for sha in order:
        end = data.index(b"\n", pos)
        header = data[pos:end].split()
        pos = end + 1
        if len(header) == 3 and header[1] == b"blob":
            size = int(header[2])
            out[sha] = data[pos:pos + size].decode("utf-8")
            pos += size + 1
    return out


def _names(out: str | None) -> list[str]:
    """Non-empty lines of a git name list."""
    return [f for f in (out or "").split("\n") if f]


def staged_files(repo: Path) -> list[str]:
    """The staged files; during a merge (U.5) only those that differ from both parents."""
    command = ("-c", "core.quotepath=false", "diff", "--cached", "--name-only")
    staged = _names(git(repo, *command))
    if git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD"):
        other = set(_names(git(repo, *command, "MERGE_HEAD")))
        staged = [f for f in staged if f in other]
    return staged


def staged_result(repo: Path, message: str, today: date) -> dict:
    """check_commit on the staged commit, plus the unique components mounted outside their places (K.2)."""
    kernel, old = git(repo, "show", ":KERNEL.md"), git(repo, "show", "HEAD:KERNEL.md")
    staged = staged_files(repo)
    if git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD") and kernel == git(repo, "show", "MERGE_HEAD:KERNEL.md"):
        old = kernel
    result = check_commit(kernel, old, message, staged, _names(git(repo, "ls-files")), today)
    if kernel is not None:
        _add_unique_problems(result, repo, parse_kernel(kernel), staged, today)
    return result


def _add_unique_problems(result: dict, repo: Path, parsed: dict, staged: list[str], today: date) -> None:
    """K.2: the staged files that mount a unique component outside its places join the problems of the commit."""
    if not parsed["componenti"]:
        return
    contents = {f: text for f in staged if (text := staged_text(repo, f)) is not None}
    found = [message_text(repo, "cli.unique_component_mounted", file=path, componente=component)
             for path, component in mounted_outside(parsed["componenti"], contents)]
    if found:
        result["problemi"] += found
        result["blocca"] = parsed["blocco_dal"] is not None and today >= parsed["blocco_dal"]


def hook(message_file: str) -> int:
    """commit-msg: check the staged commit of the current repository."""
    repo = Path((git(Path.cwd(), "rev-parse", "--show-toplevel") or ".").strip())
    if git(repo, "diff", "--cached", "--name-only") is None:  # A.14: a blind check stops
        print(_msg("script.controlla_kernel.blind", what="git diff --cached"), file=sys.stderr)
        return BLOCK_CODE
    r = staged_result(repo, Path(message_file).read_text(encoding="utf-8"), date.today())
    for p in r["problemi"]:
        print(_msg("script.controlla_kernel.hook_block", problem=p) if r["blocca"]
              else _msg("script.controlla_kernel.hook_warning", problem=p), file=sys.stderr)
    for w in r["avvisi"]:
        print(_msg("script.controlla_kernel.hook_warning", problem=w), file=sys.stderr)
    return BLOCK_CODE if r["blocca"] else 0


def main(argv: list[str]) -> int:
    """Command line: --copie, --range or the commit-msg hook (see the module docstring)."""
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if argv[:1] == ["--copie"]:
        if argv[1:] == ["--scrivi"]:
            for repo in write_copies():
                print(_msg("script.controlla_kernel.copy_written", file=f"{repo}/{COPY.as_posix()}"))
        states = copies_status()
        for s in states:
            print(f"{'✓' if s['stato'] == 'fresca' else '✗'} {s['repo']}/{COPY.as_posix()}: {_msg(COPY_STATES[s['stato']])}")
        fresh = sum(s["stato"] == "fresca" for s in states)
        print(_msg("script.controlla_kernel.copy_esito", fresh=fresh, total=len(states)))
        return 0 if fresh == len(states) else 1
    if argv == ["--range"]:
        top = git(Path.cwd(), "rev-parse", "--show-toplevel")
        if top is None:  # R.3: senza Git non ci sono commit da guardare: lo dice e non fallisce
            print(_msg("script.controlla_kernel.range_no_git"))
            return 0
        found = check_range(Path(top.strip()))
        for c in found:
            print(f"{'✗' if c['problemi'] else '✓'} {c['commit']} {c['data']} {c['titolo']}"
                  + (f" — Kernel: {c['motivo']}" if c["motivo"] else ""))
            for p in c["problemi"]:
                print(f"     · {p}")
        return BLOCK_CODE if any(c["blocca"] for c in found) else 0
    if len(argv) == 1:
        return hook(argv[0])
    print(_msg("script.controlla_kernel.usage"))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
