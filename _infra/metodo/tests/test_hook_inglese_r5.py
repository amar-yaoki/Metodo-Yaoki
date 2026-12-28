"""R.5, gruppo 2: gli hook git parlano la lingua della radice, anche senza Python e senza dizionario.

Cambia solo la frase: blocchi, codici e righe del registro dei guasti restano. Qui il lanciatore è finto (esce con 9): nessuna
guardia parte e Python non viene mai chiamato, come su un PC che non l'ha.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import ci_metodo  # noqa: E402
import testi  # noqa: E402

GUASTI = {"pre-commit": ("P.10", "G.7", "G.25", "G.14", "G.6"),
          "commit-msg": ("guardia.py", "controlla_kernel.py", "non_copiare.py"), "pre-push": ("G.54",)}
SEGRETO = "sk" + "-" + "a1" * 15  # a pezzi: questo file non deve contenere un segreto, nemmeno finto
FRASI = {k.removeprefix("script.hooks."): k for k in testi.VOCI if k.startswith("script.hooks.")}


def radice(tmp_path: Path, lingua: str, dizionario: bool = True, frasi: bool = True) -> Path:
    """Un repository con gli hook veri e un lanciatore che non trova Python; `lingua` "en" = copia pubblica."""
    root = tmp_path / "con spazio"
    metodo = root / "_infra" / "metodo"
    (metodo / "stile").mkdir(parents=True)
    shutil.copytree(ROOT / ".githooks", root / ".githooks")
    (metodo / "lancia.sh").write_text("exit 9\n", encoding="utf-8", newline="\n")
    if frasi:
        shutil.copy(HERE / "frasi.sh", metodo / "frasi.sh")
    if dizionario:
        shutil.copy(HERE / "stile" / "testi.json", metodo / "stile" / "testi.json")
    if lingua == "en":
        (root / "AGENTS.it.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    return root


def prepara(root: Path, testo: str) -> None:
    """Un file pronto per il commit, con spazi nel nome e un segno che i sostituti di testo trattano male."""
    (root / "a & b.txt").write_text(testo + "\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "a & b.txt"], check=True, capture_output=True)


def bash(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([ci_metodo.bash(), *args], cwd=root, capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL, timeout=60)


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_a_secret_is_blocked_in_the_language(tmp_path, lingua):
    root = radice(tmp_path, lingua)
    prepara(root, SEGRETO)
    r = bash(root, ".githooks/pre-commit")
    assert r.returncode == 1
    assert testi.t("script.hooks.secret_found", lingua).format(file="a & b.txt") in r.stdout, r.stdout
    assert testi.t("script.hooks.secret_blocked", lingua) in r.stdout and SEGRETO not in r.stdout + r.stderr


@pytest.mark.parametrize("lingua", ["it", "en"])
@pytest.mark.parametrize("hook", GUASTI)
def test_a_broken_guard_lets_the_work_pass_and_says_so(tmp_path, hook, lingua):
    root = radice(tmp_path, lingua)
    prepara(root, "ciao")
    r = bash(root, f".githooks/{hook}", "MSG")
    assert r.returncode == 0, r.stdout + r.stderr
    righe = r.stderr.splitlines()
    assert len(righe) == len(GUASTI[hook]) and all(i in riga for i, riga in zip(GUASTI[hook], righe)), righe
    parola, passa = {"it": ("ATTENZIONE: ", " consentito: "), "en": ("WARNING: ", " allowed: ")}[lingua]
    assert all(riga.startswith(parola) and "9)" in riga and ("Push" if hook == "pre-push" else "Commit") + passa in riga for riga in righe), righe
    log = (root / "_infra" / "metodo" / "log" / "guardia.log").read_text(encoding="utf-8").splitlines()
    assert [riga.split("\t")[1:3] for riga in log] == [["guasto", i] for i in GUASTI[hook]], log
    if hook == "pre-commit":
        assert testi.t("script.hooks.no_secret", lingua) in r.stdout


@pytest.mark.parametrize("senza", ["dizionario", "frasi"])
def test_without_the_phrases_the_hooks_decide_the_same(tmp_path, senza):
    root = radice(tmp_path, "it", **{senza: False})
    prepara(root, SEGRETO)
    r = bash(root, ".githooks/pre-commit")
    assert r.returncode == 1 and "script.hooks.secret_found file=a & b.txt" in r.stdout, r.stdout + r.stderr
    prepara(root, "ciao")
    for hook, ids in GUASTI.items():
        r = bash(root, f".githooks/{hook}", "MSG")
        assert r.returncode == 0 and r.stderr.count("script.hooks.broken") == len(ids), r.stderr


def test_the_italian_words_are_the_ones_of_before(tmp_path):
    root = radice(tmp_path, "it")
    prepara(root, "ciao")
    r = bash(root, ".githooks/pre-commit")
    assert "[Metodo Yaoki] Nessun segreto rilevato - commit autorizzato." in r.stdout
    assert r.stderr.splitlines()[0] == ("ATTENZIONE: la guardia delle prove (P.10) non ha funzionato (codice 9). "
                                        "Commit consentito: avvisa la sessione del Metodo.")


@pytest.mark.parametrize("impostazioni, lingua", [('{"lingua": "it"}', "it"), ('{"lingua": "en"}', "en"), ('{"lingua": "de"}', "en"), ("non json", "en")])
def test_the_public_copy_follows_its_settings(tmp_path, impostazioni, lingua):
    root = radice(tmp_path, "en")
    (root / ".metodo").mkdir()
    (root / ".metodo" / "impostazioni.json").write_text(impostazioni, encoding="utf-8")
    assert testi.t("script.hooks.no_secret", lingua) in bash(root, ".githooks/pre-commit").stdout


@pytest.mark.parametrize("a_capo", ["\n", "\r\n"])
def test_the_shell_reads_the_dictionary_like_python(tmp_path, a_capo):
    """Ogni frase degli hook, più una con virgolette, a capo e barra: la stessa che dà `testi.py`."""
    root = radice(tmp_path, "en")
    voci = {**testi.VOCI, "script.hooks.prova": {"it": "x", "en": 'a "b" \\ c\n{file} {ignoto} {file}'}}
    testo = json.dumps(voci, ensure_ascii=False, indent=2) + "\n"
    (root / "_infra/metodo/stile/testi.json").write_bytes(testo.replace("\n", a_capo).encode("utf-8"))
    nomi = [*FRASI, "prova"]
    comandi = "; ".join(f"frase {n} 'file=è & \\1' code=3; echo @@" for n in nomi)
    r = bash(root, "-c", f'TOP=.; . _infra/metodo/frasi.sh; {comandi}')
    attese = [voci[f"script.hooks.{n}"]["en"].replace("{file}", "è & \\1").replace("{code}", "3") for n in nomi]
    assert r.stdout.replace("\r", "").split("\n@@\n")[:-1] == attese, r.stderr


@pytest.mark.parametrize("testo, guasto", [("ATTENZIONE: x", True), ("WARNING: x", True), ("script.hooks.broken_commit what=x", True),
                                          (testi.t("script.hooks.no_secret", "en"), False), (testi.t("script.hooks.no_secret", "it"), False)])
def test_the_ci_recognizes_a_broken_check(testo, guasto):
    assert any(segno in testo for segno in ci_metodo.BROKEN) is guasto


def test_no_phrase_is_written_in_a_hook():
    """Negli hook restano solo i commenti (italiani fino alla v2.0) e i nomi delle frasi."""
    for hook in GUASTI:
        codice = [r for r in (ROOT / ".githooks" / hook).read_text(encoding="utf-8").splitlines() if not r.lstrip().startswith("#")]
        assert not [r for r in codice if re.search(r"ATTENZIONE|non eseguit|segreto|consentito", r)], hook
