"""N.17 passo 3 (lista METODO): Metodo portabile, testi dentro gli script.

(a) nei `.py` sotto `_infra/` e in `_infra/metodo/stile/testi.json` nessuna riga contiene `py`
    come comando (stessa espressione del `git grep` del brief), tranne le righe elencate in
    `LEFT_ON_PURPOSE` con il loro motivo;
(b) ogni riga col comando nuovo usa il lanciatore `_infra/metodo/lancia.sh` e punta a uno
    script che esiste (`_infra/...`) oppure a `-m pytest` o `-c`, o all'esempio del permesso
    (`deploy/...`, che sta nei repository dei progetti);
(c) le righe IT ed EN di `testi.json` 1403-1404 hanno la stessa forma del comando.
"""
import json
import re
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
TESTI = METODO / "stile" / "testi.json"
PY_COMMAND = re.compile(r"(^|[^a-zA-Z_./-])py +(_infra|-3|-m|-c|\$)")
LAUNCHER = re.compile(r"\bsh (_infra/metodo/lancia\.sh) +([A-Za-z0-9_./-]+)")
# Le righe con `py` che restano a questo passo: file -> pezzo che le riconosce. Ognuna ha un
# motivo scritto qui sopra; una riga nuova e non elencata fa fallire il test.
LEFT_ON_PURPOSE = {
    "_infra/metodo/tests/test_testi_lanciatore_n17.py": ["perché il pilota ha deciso una sola forma"],
}
# Frasi che nominano il lanciatore senza essere un comando (commenti sul passo 2).
NOT_COMMANDS = {
    "_infra/metodo/tests/test_potatura_m3.py": ["sh _infra/metodo/lancia.sh " + "al posto di py"],
}


def scanned_texts() -> list[Path]:
    """I `.py` sotto `_infra/` e il dizionario `stile/testi.json`."""
    out = sorted((ROOT / "_infra").rglob("*.py"))
    out.append(TESTI)
    return [p for p in out if p.is_file()]


def lines_of(path: Path) -> list[str]:
    """Le righe del file, senza il fine riga."""
    return path.read_text(encoding="utf-8").splitlines()


def py_commands() -> list[str]:
    """Una riga per comando `py` rimasto nei testi guardati."""
    out = []
    for path in scanned_texts():
        for number, line in enumerate(lines_of(path), 1):
            if PY_COMMAND.search(line):
                out.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {line.strip()}")
    return out


def allowed_leftovers() -> list[str]:
    """I comandi `py` che restano apposta: per ogni file, le righe che contengono il suo segno."""
    out = []
    for rel, markers in LEFT_ON_PURPOSE.items():
        for number, line in enumerate(lines_of(ROOT / rel), 1):
            if PY_COMMAND.search(line) and any(m in line for m in markers):
                out.append(f"{rel}:{number}: {line.strip()}")
    return out


def test_a_no_py_command_in_scripts_and_dictionary():
    left = py_commands()
    expected = allowed_leftovers()
    assert left == expected, {
        "non previste": sorted(set(left) - set(expected)),
        "previste e sparite": sorted(set(expected) - set(left)),
    }


def test_b_new_command_uses_the_launcher_and_points_to_a_real_script():
    uses = []
    for path in scanned_texts():
        relpath = path.relative_to(ROOT).as_posix()
        for number, line in enumerate(lines_of(path), 1):
            if any(skip in line for skip in NOT_COMMANDS.get(relpath, [])):
                continue
            for match in LAUNCHER.finditer(line):
                uses.append((relpath, number, match.group(2), line))
    assert uses, "nessun comando col lanciatore nuovo nei testi guardati"
    bad = []
    for rel, number, target, line in uses:
        if target == "-m":
            if not re.search(r"-m\s+pytest\b", line):
                bad.append(f"{rel}:{number}: -m senza pytest: {line.strip()}")
            continue
        if target == "-c":
            continue
        if target.startswith("_infra/"):
            if not (ROOT / target).is_file():
                bad.append(f"{rel}:{number}: script mancante {target}")
            continue
        if target.startswith("deploy/"):
            continue  # esempio del permesso nei repository dei progetti, non nel Metodo
        bad.append(f"{rel}:{number}: argomento non riconosciuto {target!r}")
    assert bad == []


def test_c_testi_json_clean_round_command_same_in_it_and_en():
    path = ROOT / "_infra" / "metodo" / "stile" / "testi.json"
    lines = lines_of(path)
    start = next(n for n, line in enumerate(lines, 1) if '"cli.reason_clean_round"' in line)  # R.5: le voci nuove spostano le righe
    for number in (start + 1, start + 2):
        assert "Bash(sh _infra/metodo/lancia.sh deploy/giro_pulito.py:*)" in lines[number - 1], (number, lines[number - 1])
    data = json.loads(path.read_text(encoding="utf-8"))
    entry = data["cli.reason_clean_round"]
    form = re.compile(r"Bash\(sh _infra/metodo/lancia\.sh deploy/giro_pulito\.py:\*\)")
    assert form.search(entry["it"]) and form.search(entry["en"]), entry
    assert "Bash(py " not in entry["it"] and "Bash(py " not in entry["en"], entry
