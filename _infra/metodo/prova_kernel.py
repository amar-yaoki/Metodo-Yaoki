"""Prova del pilota per K.1 (Metodo Yaoki R04): chi tocca il kernel lo dichiara e porta un test.

Crea un repository temporaneo come quello di un progetto: KERNEL.md, la copia GENERATA del controllo
in .metodo/ e l'hook commit-msg che la chiama. Poi fa commit veri e guarda cosa succede.
Infine il controllo per la CI e il Piano (--range) elenca i commit del kernel. Il repository vero non viene toccato.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_kernel.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_kernel as ck  # noqa: E402
import originali  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
KERNEL = """# KERNEL — Progetto di prova
## Invarianti
1. ID stabili.
## File del kernel
- `core/*.py`
## Test
- `tests/**`
## Controllo
- Blocco dal: {data}
"""
SKILL = Path(__file__).resolve().parents[2] / "_docs" / "metodo" / "kernel-fla" / "SKILL.md"


def hook_model(skill_text: str) -> str:
    """The commit-msg hook model of the projects: the ```bash block of the kernel-fla module (one place, X.1).
    G.9/G.10: «py» on Windows, python3/python on Linux and Mac; the file must be executable or git skips it there."""
    block = skill_text.split("```bash\n", 1)[1]
    return block.split("```", 1)[0]


HOOK = hook_model(SKILL.read_text(encoding="utf-8"))
FUTURE, PAST = "2099-01-01", "2000-01-01"


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=prova", "-c", "user.email=prova@prova", *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def attempt(repo: Path, files: dict[str, str], message: str) -> tuple[bool, str]:
    """Write, stage and try to commit; (committed?, what the check said)."""
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", *files)
    r = git(repo, "commit", "-q", "-m", message)
    said = " ".join(l.strip() for l in r.stderr.splitlines() if "Kernel:" in l)
    if r.returncode != 0:
        git(repo, "reset", "-q", "--hard", "HEAD")
    return r.returncode == 0, said


def expected(line: str, problem: str, **fields) -> str:
    """The line the hook prints for a problem, from the single dictionary (R.5)."""
    return testi.messaggio(f"script.controlla_kernel.{line}", ROOT, problem=testi.messaggio(f"script.controlla_kernel.{problem}", ROOT, **fields))


def setup(repo: Path, with_kernel: bool) -> None:
    git(repo, "init", "-q")
    copy = repo / ck.COPY
    copy.parent.mkdir()
    copy.write_text(ck.HEADER + Path(ck.__file__).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    for name in ("testi.py", "originali.py", "stile/testi.json"):  # R.5: the alignment puts the dictionary next to the copy
        (copy.parent / name).parent.mkdir(exist_ok=True)
        (copy.parent / name).write_text((Path(ck.__file__).parent / name).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    if originali.scambiata(ROOT):  # the public copy speaks English: so does the trial repository
        (repo.parent / originali.SEGNO).write_text("", encoding="utf-8")
    (copy.parent / "impostazioni.json").write_text(json.dumps({"lingua": originali.lingua_scelta(ROOT)}), encoding="utf-8")
    (repo / ".git" / "hooks" / "commit-msg").write_text(HOOK, encoding="utf-8", newline="\n")
    (repo / ".git" / "hooks" / "commit-msg").chmod(0o755)
    files = {"core/calcolo.py": "1\n", "tests/test_calcolo.py": "1\n"}
    if with_kernel:
        files["KERNEL.md"] = KERNEL.format(data=FUTURE)
    attempt(repo, files, "inizio")


def main() -> int:
    """Real commits through the hook, then the --range listing."""
    sys.stdout.reconfigure(encoding="utf-8")
    print(testi.messaggio("script.prova_kernel.header", ROOT))
    rows, ok = [], True
    with tempfile.TemporaryDirectory(prefix="prova-kernel-") as tmp:
        repo = Path(tmp) / "progetto"
        repo.mkdir()
        setup(repo, True)
        # (what, files, message, expected commit, expected words in the check's output)
        cases = [
            ("script.prova_kernel.case_plain", {"docs/note.md": "1\n"}, "documents", True, ""),
            ("script.prova_kernel.case_kernel_before", {"core/calcolo.py": "2\n"}, "change", True,
             expected("hook_warning", "no_reason", files="core/calcolo.py")),
            ("script.prova_kernel.case_kernel_no_test", {"core/calcolo.py": "3\n"}, "change\n\nKernel: rounding", True,
             expected("hook_warning", "no_test", paths="tests/**")),
            ("script.prova_kernel.case_kernel_with_test", {"core/calcolo.py": "4\n", "tests/test_calcolo.py": "2\n"},
             "change\n\nKernel: rounding to 2 digits", True, ""),
            ("script.prova_kernel.case_invariants", {"KERNEL.md": KERNEL.format(data=FUTURE).replace("1. ID stabili.", "1. ID stabili.\n2. Schema versionato.")},
             "invariants", True, expected("hook_warning", "invariants_no_adr")),
        ]
        for what, files, message, want_commit, want in cases:
            done, said = attempt(repo, files, message)
            good = done == want_commit and (want in said if want else not said)
            ok &= good
            result = testi.messaggio("script.prova_kernel.result_ok" if done else "script.prova_kernel.result_blocked", ROOT)
            if said:
                result += testi.messaggio("script.prova_kernel.said_suffix", ROOT, said=said)
            rows.append((good, what, result))
        # after the block date the same mistake is stopped
        attempt(repo, {"KERNEL.md": KERNEL.format(data=PAST).replace("1. ID stabili.", "1. ID stabili.\n2. Schema versionato.")},
                "block date\n\nADR-001")
        done, said = attempt(repo, {"core/calcolo.py": "5\n"}, "change after the date")
        good = not done and expected("hook_block", "no_reason", files="core/calcolo.py") in said
        ok &= good
        result = testi.messaggio("script.prova_kernel.result_ok" if done else "script.prova_kernel.result_blocked", ROOT)
        result += testi.messaggio("script.prova_kernel.said_suffix", ROOT, said=said)
        rows.append((good, "script.prova_kernel.case_kernel_after", result))
        listed = ck.check_range(repo)
        other = Path(tmp) / "senza-kernel"
        other.mkdir()
        setup(other, False)
        done, said = attempt(other, {"core/calcolo.py": "2\n"}, "change")
        good = done and expected("hook_warning", "no_kernel") in said
        ok &= good
        result = testi.messaggio("script.prova_kernel.result_ok" if done else "script.prova_kernel.result_blocked", ROOT)
        result += testi.messaggio("script.prova_kernel.said_suffix", ROOT, said=said)
        rows.append((good, "script.prova_kernel.case_no_kernel", result))
    for good, what, result in rows:
        print(testi.messaggio("script.prova_kernel.row", ROOT,
                              mark="✓" if good else "✗", what=testi.messaggio(what, ROOT), result=result))
    print(testi.messaggio("script.prova_kernel.range_header", ROOT))
    for c in listed:
        reason = testi.messaggio("script.prova_kernel.reason_suffix", ROOT, reason=c["motivo"]) if c["motivo"] else ""
        problems = testi.messaggio("script.prova_kernel.problems_suffix", ROOT,
                                   problems="; ".join(c["problemi"])) if c["problemi"] else ""
        print(testi.messaggio("script.prova_kernel.range_row", ROOT,
                              mark="✗" if c["problemi"] else "✓", date=c["data"], title=c["titolo"],
                              reason=reason, problems=problems))
    ok &= len(listed) == 4 and sum(not c["problemi"] for c in listed) == 1
    print(testi.messaggio("script.prova_kernel.esito_ok" if ok else "script.prova_kernel.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
