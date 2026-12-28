"""N.28 seguito — i due silenzi rimasti: i commit del Kernel e le prove a secco degli hook.

1. `Avanzamento.passo(testo)` scrive la stessa riga di `fase()` solo se sono passati almeno 2 secondi dall'ultima riga
   scritta (di qualsiasi tipo).
2. `check_range(repo, avanzamento=...)` chiama l'avanzamento una volta per commit (`commit del Kernel 3 di 30`), dà gli
   stessi risultati con e senza, e `controlla_kernel.py` non importa `avanzamento` (la copia nei progetti resta solo
   libreria standard).
3. `prefetch_hooks()` usa `concurrent.futures.wait(..., timeout=2, FIRST_COMPLETED)` e chiama `progress(fatte, totale)`
   anche quando nessuna prova è finita in quei 2 secondi.
4. `myaoki --applica --json` ha lo stesso stdout con e senza le righe nuove; il pannello (una funzione qualunque) riceve
   solo i nomi delle fasi.
5. Le due misure (dati finti): il vuoto più lungo fra due righe durante le due fasi, prima e dopo.

Tempi veri per le misure; il ritmo di `passo` si prova con un orologio finto.
"""
import ast
import inspect
import io
import json
import subprocess
import sys
import time
import warnings
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
sys.path.insert(0, str(METODO))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import controlla_kernel  # noqa: E402
import impostazioni  # noqa: E402
import myaoki  # noqa: E402

KERNEL = """# KERNEL — prova

## Invarianti
- una

## File del kernel
- `src/core.py`

## Test
- `tests/*.py`
"""


class Orologio:
    """Un orologio finto: il tempo avanza solo quando glielo dico."""

    def __init__(self, inizio: float = 1000.0) -> None:
        self.t = inizio

    def monotonic(self) -> float:
        """Il tempo finto, in secondi."""
        return self.t


def modulo():
    """Il modulo dell'avanzamento."""
    import avanzamento
    return avanzamento


def git(repo: Path, *a: str) -> str:
    """Esegue git in repo e torna lo stdout."""
    r = subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True, encoding="utf-8")
    return r.stdout


def commit(repo: Path, message: str) -> None:
    """Mette in stage tutto e fa un commit."""
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def kernel_repo(tmp_path: Path, dopo: int = 3) -> Path:
    """Un progetto finto con KERNEL.md e `dopo` commit dopo quello che crea il kernel."""
    repo = tmp_path / "app"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@t")
    git(repo, "config", "user.name", "t")
    (repo / "KERNEL.md").write_text(KERNEL, encoding="utf-8", newline="\n")
    (repo / "src").mkdir()
    (repo / "src" / "core.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_core.py").write_text("def test_x():\n    assert True\n", encoding="utf-8", newline="\n")
    commit(repo, "Punto: K.1\nKernel: il kernel nasce")
    (repo / "src" / "core.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
    commit(repo, "Punto: K.2\nKernel: cambio il kernel")
    for i in range(dopo - 1):
        (repo / f"nota-{i}.md").write_text("nota\n", encoding="utf-8", newline="\n")
        commit(repo, f"Punto: X.{i + 1}\nnota {i}")
    return repo


def make_repo(tmp_path: Path) -> Path:
    """Un progetto finto con impostazioni valide (niente di vero viene toccato)."""
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".metodo").mkdir()
    valori = dict(impostazioni.defaults(), progetto="Prova")
    (repo / ".metodo" / "impostazioni.json").write_text(
        json.dumps(valori, ensure_ascii=False), encoding="utf-8", newline="\n")
    return repo


def vuoto_massimo(inizio: float, tempi: list[float], fine: float) -> float:
    """Il vuoto più lungo fra due righe (la prima riga è l'inizio del comando, l'ultima la fine)."""
    tappe = [inizio, *tempi, fine]
    return max(b - a for a, b in zip(tappe, tappe[1:]))


# ---------- 1. passo: una riga ogni 2 secondi al massimo ----------

def test_passo_scrive_solo_dopo_due_secondi(monkeypatch):
    """`passo` scrive come `fase`, ma solo se sono passati 2 s dall'ultima riga (fase o fatto compresi)."""
    mod = modulo()
    orologio = Orologio()
    monkeypatch.setattr(mod, "time", orologio)
    av = mod.Avanzamento("pagella", stream=io.StringIO())
    av.fase("provo gli hook del progetto")
    av.passo("hook provati 1 di 8")  # 0 s: non scrive
    orologio.t += 1.9
    av.passo("hook provati 2 di 8")  # 1,9 s: non scrive
    orologio.t += 0.2
    av.passo("hook provati 3 di 8")  # 2,1 s: scrive
    av.passo("hook provati 4 di 8")  # 0 s dopo l'ultima: non scrive
    av.fatto()
    orologio.t += 1.0
    av.passo("hook provati 5 di 8")  # 1 s dopo «fatto»: non scrive
    orologio.t += 1.5
    av.passo("hook provati 6 di 8")  # 2,5 s: scrive
    righe = av.stream.getvalue().splitlines()
    assert righe == [
        "[pagella] provo gli hook del progetto… (0 s)",
        "[pagella] hook provati 3 di 8… (2 s)",
        "[pagella] fatto (2 s)",
        "[pagella] hook provati 6 di 8… (4 s)",
    ]


# ---------- 2. i commit del Kernel ----------

def test_check_range_chiama_l_avanzamento_una_volta_per_commit(tmp_path):
    """Un repository finto con KERNEL.md e 3 commit dopo: una chiamata per commit, stessi risultati con e senza."""
    repo = kernel_repo(tmp_path, dopo=3)
    senza = controlla_kernel.check_range(repo)
    chiamate = []
    con = controlla_kernel.check_range(repo, avanzamento=chiamate.append)
    assert con == senza
    assert chiamate == ["commit del Kernel 1 di 3", "commit del Kernel 2 di 3", "commit del Kernel 3 di 3"]


def test_la_copia_di_controlla_kernel_non_importa_l_avanzamento():
    """`controlla_kernel.py` va nei progetti: riceve una funzione e resta solo libreria standard."""
    albero = ast.parse((METODO / "controlla_kernel.py").read_text(encoding="utf-8"))

    def importati(nodi) -> set[str]:
        """I nomi dei moduli importati in questi nodi."""
        fuori = set()
        for nodo in nodi:
            if isinstance(nodo, ast.Import):
                fuori |= {a.name.split(".")[0] for a in nodo.names}
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                fuori.add(nodo.module.split(".")[0])
        return fuori

    assert "avanzamento" not in importati(ast.walk(albero))  # nessun import, nemmeno dentro una funzione
    assert importati(albero.body) <= set(sys.stdlib_module_names), importati(albero.body)


# ---------- 3. le prove a secco degli hook ----------

def test_prefetch_hooks_parla_anche_quando_nessuna_prova_finisce(monkeypatch, tmp_path):
    """Prove finte lente (3 s): fra due righe non passano più di ~2 secondi, anche se nessuna è finita."""
    def lento(repo, hook, name, cache=None, states=None):
        """Una prova a secco finta che ci mette 3 secondi."""
        time.sleep(3.0)
        return None

    monkeypatch.setattr(myaoki, "check_hook", lento)
    cache, chiamate = {}, []
    inizio = time.monotonic()
    myaoki.prefetch_hooks(tmp_path, cache, lambda fatte, totale: chiamate.append((fatte, totale, time.monotonic())))
    fine = time.monotonic()
    totale = len(set(myaoki.HOOK_CHECKS.values()))
    assert chiamate[0][:2] == (0, totale) and chiamate[-1][:2] == (totale, totale)
    assert any(fatte == 0 for fatte, _, _ in chiamate[1:-1])  # mentre nessuna è finita
    assert vuoto_massimo(inizio, [t for _, _, t in chiamate], fine) <= 2.5
    assert len(cache) == totale


def test_pagella_manda_le_righe_degli_hook_solo_al_terminale(monkeypatch, tmp_path):
    """Il pannello (una funzione qualunque) riceve solo i nomi delle fasi; il terminale riceve anche «hook provati»."""
    repo = make_repo(tmp_path)

    def finto(repo_, cache, progress=None):
        """Una prova a secco finta: 8 prove, 3 finite."""
        if progress is not None:
            progress(3, 8)

    monkeypatch.setattr(myaoki, "prefetch_hooks", finto)
    righe = []
    monkeypatch.setattr(modulo().Avanzamento, "passo", lambda self, testo: righe.append(testo))
    mio = modulo().Avanzamento("pagella", stream=io.StringIO())
    myaoki.pagella(repo, avanzamento=mio.fase)
    assert righe == ["hook provati 3 di 8"]
    fasi = []
    myaoki.pagella(repo, avanzamento=fasi.append)
    assert fasi == list(myaoki.PAGELLA_STEPS)


# ---------- 4. stdout identico ----------

def test_applica_json_ha_lo_stesso_stdout_con_e_senza_le_righe(monkeypatch, capsys, tmp_path):
    """Le righe nuove sono solo su stderr: `--applica --json` scrive lo stesso stdout e dà lo stesso codice."""
    repo = make_repo(tmp_path)
    code = myaoki.main([str(repo), "--applica", "--json"])
    preso = capsys.readouterr()
    assert json.loads(preso.out)["nome"] == "Prova"
    monkeypatch.setattr(modulo().Avanzamento, "passo", lambda *a, **k: None)  # «senza le righe nuove»
    code2 = myaoki.main([str(repo), "--applica", "--json"])
    preso2 = capsys.readouterr()
    assert (code2, preso2.out) == (code, preso.out)


# ---------- 5. le misure dei due silenzi ----------

def test_misura_il_silenzio_dei_commit_del_kernel(tmp_path):
    """Dati finti (30 commit): il vuoto più lungo fra due righe durante il controllo dei commit del Kernel."""
    repo = kernel_repo(tmp_path, dopo=30)
    chiamate = []
    inizio = time.monotonic()
    if "avanzamento" in inspect.signature(controlla_kernel.check_range).parameters:
        controlla_kernel.check_range(repo, avanzamento=lambda testo: chiamate.append(time.monotonic()))
    else:
        controlla_kernel.check_range(repo)  # prima del codice: nessuna riga durante
    fine = time.monotonic()
    vuoto = vuoto_massimo(inizio, chiamate, fine)
    warnings.warn(f"MISURA check_range: {len(chiamate)} righe su 30 commit, vuoto massimo {vuoto:.2f} s, "
                  f"durata {fine - inizio:.2f} s", stacklevel=1)
    assert vuoto <= 2.5


def test_misura_il_silenzio_delle_prove_degli_hook(monkeypatch, tmp_path):
    """Dati finti (prove finte da 3 s): il vuoto più lungo fra due righe durante le prove a secco degli hook."""
    def lento(repo, hook, name, cache=None, states=None):
        """Una prova a secco finta che ci mette 3 secondi."""
        time.sleep(3.0)
        return None

    monkeypatch.setattr(myaoki, "check_hook", lento)
    tempi = []
    inizio = time.monotonic()
    myaoki.prefetch_hooks(tmp_path, {}, lambda fatte, totale: tempi.append(time.monotonic()))
    fine = time.monotonic()
    vuoto = vuoto_massimo(inizio, tempi, fine)
    warnings.warn(f"MISURA prestazioni hook: {len(tempi)} righe, vuoto massimo {vuoto:.2f} s, "
                  f"durata {fine - inizio:.2f} s", stacklevel=1)
    assert vuoto <= 2.5
