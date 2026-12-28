"""G.3 livello 2 (lista METODO): il Piano segnala i commit di una lista senza 'Regia:' o 'Punto:' dopo l'arrivo della guardia."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = "# L\n\n## F\n\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|\n| T.1 | a | processo | da fare | 12/10 | criterio | |\n"


def commit(repo: Path, text: str, msg: str) -> str:
    """Write the list, commit it (no hooks in the temp repo) and return the short hash."""
    (repo / "ACCETTAZIONE-T-R01-12_10_2026.md").write_text(text, encoding="utf-8")
    run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True)
    run("add", ".")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-gpg-sign", "-m", msg)
    return run("rev-parse", "--short", "HEAD").stdout.strip()


def test_commits_without_declaration_after_the_guard_are_reported(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    before = commit(tmp_path, LIST, "vecchio commit senza dichiarazione, prima della guardia")
    guard = commit(tmp_path, LIST + "\n", "arriva la guardia\n\nRegia: metodo")
    ok = commit(tmp_path, LIST.replace("da fare", "provato"), "lavoro\n\nPunto: T.1")
    bad = commit(tmp_path, LIST.replace("da fare", "verificato"), "commit che ha saltato la guardia")
    data = g.parse(LIST)
    g.verify_declarations(data, tmp_path, "ACCETTAZIONE-T-R01-12_10_2026.md", guard)
    warns = g.warnings(data)
    flagged = [w for w in warns if "SENZA DICHIARAZIONE" in w]
    assert len(flagged) == 1 and bad in flagged[0]
    assert not any(h in w for w in flagged for h in (before, guard, ok))
