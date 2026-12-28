"""Controlla i permessi di Claude Code (Metodo Yaoki R04, punti U.1, G.3 e G.4).

Fallisce (codice 1) se nei settings c'è un permesso jolly pericoloso, se le regole
«nega» sono meno di MIN_DENY, o se una regola contiene un possibile segreto
(stesse regole del pre-commit: .githooks/secret-patterns.txt). Non stampa mai i valori.
G.4: fallisce anche se .claude/settings.json (versionato) manca o ha più di 40 «consenti»,
o se settings.local.json non è stato potato negli ultimi 31 giorni (pota_permessi.py).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_permessi.py
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import percorsi
import testi

ROOT = Path(__file__).resolve().parents[2]
FILES = [ROOT / ".claude" / "settings.json", ROOT / ".claude" / "settings.local.json",
         percorsi.impostazioni()]
PATTERNS = ROOT / ".githooks" / "secret-patterns.txt"
MIN_DENY = 10
# G.4: the versioned settings hold at most MAX_ALLOW chosen rules; the local file is pruned monthly.
VERSIONED = ROOT / ".claude" / "settings.json"
PRUNING = ROOT / "_infra" / "metodo" / "potatura.json"
MAX_ALLOW = 40
MAX_PRUNING_DAYS = 31
# G.3: these must be denied anywhere in the command, in every shell.
REQUIRED_DENY = [f"{sh}(*{x}*)" for sh in ("Bash", "PowerShell") for x in ("--no-verify", "push*--force", "reset --hard")]

# Allow rules that hand out a whole class of dangerous commands.
DANGEROUS = [
    (r"git push[^)]*\*", "script.controlla_permessi.danger_git_push"),
    (r"git add[^)]*\*", "script.controlla_permessi.danger_git_add"),
    (r"git rm[^)]*\*", "script.controlla_permessi.danger_git_rm"),
    (r"ssh [^)]*root@[^)]*[:\s]\*\)", "script.controlla_permessi.danger_ssh_root"),
    (r"(npm|composer) (install|require|update|uninstall)[^)]*\*", "script.controlla_permessi.danger_packages"),
]


def secret_rules() -> list[re.Pattern]:
    """Secret patterns shared with the docs repository pre-commit hook."""
    if not PATTERNS.exists():
        return []
    lines = PATTERNS.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            try:
                out.append(re.compile(line))
            except re.error:
                pass
    return out


def check(path: Path, secrets: list[re.Pattern]) -> tuple[list[str], int]:
    """Problems found in one settings file and its number of deny rules."""
    data = json.loads(path.read_text(encoding="utf-8"))
    perms = data.get("permissions", {})
    allow, deny = perms.get("allow", []), perms.get("deny", [])
    problems = []
    for i, rule in enumerate(allow):
        for rx, chiave in DANGEROUS:
            if re.search(rx, rule):
                problems.append(testi.messaggio("script.controlla_permessi.rule_problem", ROOT,
                                                file=path.name, i=i,
                                                motivo=testi.messaggio(chiave, ROOT)))
        if any(s.search(rule) for s in secrets):
            problems.append(testi.messaggio("script.controlla_permessi.possible_secret", ROOT,
                                            file=path.name, i=i))
    return problems, len(deny)


def check_versioned(path: Path) -> list[str]:
    """G.4: the versioned settings.json exists and has at most MAX_ALLOW allow rules."""
    if not path.exists():
        return [testi.messaggio("script.controlla_permessi.versioned_missing", ROOT, file=path.name)]
    allow = json.loads(path.read_text(encoding="utf-8")).get("permissions", {}).get("allow", [])
    if len(allow) > MAX_ALLOW:
        return [testi.messaggio("script.controlla_permessi.too_many_allow", ROOT,
                                file=path.name, n=len(allow), massimo=MAX_ALLOW)]
    return []


def check_pruning(registry: Path, today: date) -> list[str]:
    """G.4: settings.local.json was pruned in the last MAX_PRUNING_DAYS days (pota_permessi.py)."""
    if not registry.exists():
        return [testi.messaggio("script.controlla_permessi.pruning_never", ROOT)]
    last = date.fromisoformat(json.loads(registry.read_text(encoding="utf-8"))["ultima"])
    days = (today - last).days
    if days > MAX_PRUNING_DAYS:
        return [testi.messaggio("script.controlla_permessi.pruning_old", ROOT,
                                giorni=days, massimo=MAX_PRUNING_DAYS)]
    return []


def main() -> int:
    """Check all settings files; exit 1 on any problem."""
    secrets = secret_rules()
    problems, deny_total, deny_all = [], 0, set()
    for f in FILES:
        if f.exists():
            p, d = check(f, secrets)
            problems += p
            deny_total += d
            deny_all |= set(json.loads(f.read_text(encoding="utf-8")).get("permissions", {}).get("deny", []))
    problems += [testi.messaggio("script.controlla_permessi.missing_deny", ROOT, regola=r)
                 for r in REQUIRED_DENY if r not in deny_all]
    problems += check_versioned(VERSIONED) + check_pruning(PRUNING, date.today())
    if deny_total < MIN_DENY:
        problems.append(testi.messaggio("script.controlla_permessi.too_few_deny", ROOT,
                                        n=deny_total, minimo=MIN_DENY))
    for p in problems:
        print(testi.messaggio("script.controlla_permessi.problem_prefix", ROOT), p)
    if not problems:
        print(testi.messaggio("script.controlla_permessi.ok", ROOT))
    else:
        print(testi.messaggio("script.controlla_permessi.problems_count", ROOT, n=len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
