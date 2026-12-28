"""K.3 (lista METODO): un pezzo comune per ogni tipo. In ogni progetto un file del Metodo dichiara, per ogni tipo di
elemento dell'interfaccia e per ogni lavoro comune del backend, il pezzo comune che lo fa; uno strumento del Metodo
copiato nei progetti blocca il commit di un componente o servizio nuovo o cambiato che rifà a mano un tipo dichiarato
senza usare il suo pezzo; al primo avvio il Metodo propone un censimento facoltativo, salvato come file generato (con
data e commit), e un'opzione del menu avanzato del pannello lo rifà.

Contratto per chi lavora al punto (scritto dalla Regia 19, 26/11, prima del codice):
  · strumento `_infra/metodo/pezzi_comuni.py`, copiato da `myaoki.py --allinea` in `.metodo/pezzi_comuni.py` e
    chiamato dal modello di hook `deploy/hooks/pre-commit`;
  · dati del progetto `.metodo/pezzi_comuni.json` (scritti dal progetto, non generati):
        {"blocco_dal": "AAAA-MM-GG" (facoltativo: prima di quel giorno avvisa soltanto),
         "tipi": [{"id", "nome", "pezzo": file del pezzo comune, "usi": [nomi che vogliono dire «usa il pezzo»],
                   "segnali": [regex Python che riconoscono il tipo fatto a mano], "estensioni": [".vue", ".py", ...]}]}
    è lo stesso formato dei tipi del censimento del primo progetto che lo usa, ridotto ai campi che servono al controllo;
  · `py .metodo/pezzi_comuni.py --commit`: guarda i file in stage aggiunti o cambiati con un'estensione del tipo; un file
    in cui un segnale combacia e nessun nome di `usi` compare viola il tipo; il file del pezzo è libero. Codice 3 e
    una riga per violazione (file e tipo); 0 se niente viola; senza `.metodo/pezzi_comuni.json`, 0 e una riga che lo dice;
  · `py .metodo/pezzi_comuni.py --censimento`: scrive `.metodo/censimento_pezzi.json` =
        {"generato_da": "pezzi_comuni.py", "data": "AAAA-MM-GG", "commit": <HEAD>, "violazioni": [{"file", "tipo"}]}
    su tutti i file del repository (git ls-files), in ordine; non blocca (codice 0);
  · `myaoki.py <progetto>` propone il censimento (la riga contiene `pezzi_comuni.py --censimento`) finché
    `.metodo/censimento_pezzi.json` non c'è; poi non lo propone più;
  · il pannello: nel menu avanzato un modulo con `action` che finisce in `/censimento`; il POST a `/censimento`
    rifà il censimento.
"""
import json
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
STRUMENTO = HERE / "pezzi_comuni.py"
MYAOKI = HERE / "myaoki.py"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))

DATI = {"tipi": [
    {"id": "finestra", "nome": "Finestra", "pezzo": "src/ui/YDialog.vue", "usi": ["YDialog"],
     "segnali": [r"<div[^>]*role=\"dialog\""], "estensioni": [".vue"]},
    {"id": "http", "nome": "Chiamata HTTP", "pezzo": "app/http_client.py", "usi": ["http_client"],
     "segnali": [r"requests\.(get|post)\("], "estensioni": [".py"]},
]}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def progetto(tmp_path: Path, dati: dict | None = DATI) -> Path:
    repo = tmp_path / "prog"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "prova@prova")
    git(repo, "config", "user.name", "prova")
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "impostazioni.json").write_text(json.dumps({"lingua": "it"}), encoding="utf-8")
    if dati is not None:
        (repo / ".metodo" / "pezzi_comuni.json").write_text(json.dumps(dati), encoding="utf-8")
    scrivi(repo, "src/ui/YDialog.vue", '<template><div role="dialog"><slot /></div></template>\n')
    scrivi(repo, "app/http_client.py", "import requests\n\ndef get(url):\n    return requests.get(url)\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "primo")
    return repo


def scrivi(repo: Path, rel: str, testo: str) -> None:
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")


def controlla(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(STRUMENTO), *args], cwd=repo, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def in_stage(repo: Path, rel: str, testo: str) -> subprocess.CompletedProcess:
    scrivi(repo, rel, testo)
    git(repo, "add", rel)
    return controlla(repo, "--commit")


def test_lo_strumento_esiste():
    assert STRUMENTO.is_file(), "manca _infra/metodo/pezzi_comuni.py"


def test_una_finestra_fatta_a_mano_blocca(tmp_path):
    repo = progetto(tmp_path)
    r = in_stage(repo, "src/views/Mail.vue", '<template><div class="x" role="dialog">ciao</div></template>\n')
    assert r.returncode == 3, r.stdout + r.stderr
    assert "src/views/Mail.vue" in r.stdout and "finestra" in r.stdout


def test_usare_il_pezzo_e_libero(tmp_path):
    repo = progetto(tmp_path)
    r = in_stage(repo, "src/views/Mail.vue", "<template><YDialog>ciao</YDialog></template>\n")
    assert r.returncode == 0, r.stdout + r.stderr


def test_anche_il_backend(tmp_path):
    repo = progetto(tmp_path)
    r = in_stage(repo, "app/mail.py", "import requests\n\ndef leggi():\n    return requests.get('x')\n")
    assert r.returncode == 3 and "http" in r.stdout, r.stdout + r.stderr
    r = in_stage(repo, "app/mail.py", "from app import http_client\n\ndef leggi():\n    return http_client.get('x')\n")
    assert r.returncode == 0, r.stdout + r.stderr


def test_un_file_vecchio_cambiato_blocca(tmp_path):
    repo = progetto(tmp_path)
    scrivi(repo, "src/views/Old.vue", '<template><div role="dialog">a</div></template>\n')
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "vecchio")
    r = in_stage(repo, "src/views/Old.vue", '<template><div role="dialog">b</div></template>\n')
    assert r.returncode == 3, r.stdout + r.stderr


def test_il_pezzo_stesso_e_libero(tmp_path):
    repo = progetto(tmp_path)
    r = in_stage(repo, "src/ui/YDialog.vue", '<template><div role="dialog" class="y"><slot /></div></template>\n')
    assert r.returncode == 0, r.stdout + r.stderr


def test_prima_della_data_avvisa_soltanto(tmp_path):
    repo = progetto(tmp_path, dict(DATI, blocco_dal="2099-01-01"))
    r = in_stage(repo, "src/views/Mail.vue", '<template><div role="dialog">x</div></template>\n')
    assert r.returncode == 0 and "src/views/Mail.vue" in r.stdout, r.stdout + r.stderr


def test_senza_dati_non_blocca(tmp_path):
    repo = progetto(tmp_path, dati=None)
    r = in_stage(repo, "src/views/Mail.vue", '<template><div role="dialog">x</div></template>\n')
    assert r.returncode == 0 and r.stdout.strip(), r.stdout + r.stderr


def test_il_censimento_e_un_file_generato(tmp_path):
    repo = progetto(tmp_path)
    scrivi(repo, "src/views/B.vue", '<template><div role="dialog">b</div></template>\n')
    scrivi(repo, "src/views/A.vue", '<template><div role="dialog">a</div></template>\n')
    scrivi(repo, "src/views/C.vue", "<template><YDialog /></template>\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "schermate")
    r = controlla(repo, "--censimento")
    assert r.returncode == 0, r.stdout + r.stderr
    dati = json.loads((repo / ".metodo" / "censimento_pezzi.json").read_text(encoding="utf-8"))
    assert dati["generato_da"] == "pezzi_comuni.py"
    assert dati["data"] == date.today().isoformat()
    assert dati["commit"] == git(repo, "rev-parse", "HEAD")
    assert dati["violazioni"] == [{"file": "src/views/A.vue", "tipo": "finestra"},
                                  {"file": "src/views/B.vue", "tipo": "finestra"}]


def test_l_allineamento_porta_lo_strumento_e_l_hook(tmp_path):
    repo = progetto(tmp_path)
    r = subprocess.run([sys.executable, str(MYAOKI), str(repo), "--allinea", "--conferma"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (repo / ".metodo" / "pezzi_comuni.py").is_file()
    assert "pezzi_comuni.py" in (repo / "deploy" / "hooks" / "pre-commit").read_text(encoding="utf-8")


def test_l_avvio_propone_il_censimento_una_volta(tmp_path):
    repo = progetto(tmp_path)
    r = subprocess.run([sys.executable, str(MYAOKI), str(repo)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    assert r.returncode == 0 and "pezzi_comuni.py --censimento" in r.stdout, r.stdout + r.stderr
    (repo / ".metodo" / "censimento_pezzi.json").write_text("{}", encoding="utf-8")
    r = subprocess.run([sys.executable, str(MYAOKI), str(repo)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    assert "pezzi_comuni.py --censimento" not in r.stdout


def test_il_pannello_rifa_il_censimento(tmp_path, monkeypatch):
    import pannello
    from test_pannello_n16 import get, post
    repo = progetto(tmp_path)
    monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "cache")
    p = pannello.Pannello(repo, port=0)
    p.start()
    try:
        code, page = get(p.url())
        assert code == 200 and "/censimento" in page
        code, _ = post(p.url().replace("/?", "/censimento?"), {"azione": "censimento"})
        assert code in (200, 303)
        end = time.monotonic() + 60
        while time.monotonic() < end and not (repo / ".metodo" / "censimento_pezzi.json").is_file():
            time.sleep(0.2)
        assert (repo / ".metodo" / "censimento_pezzi.json").is_file()
    finally:
        p.stop()
