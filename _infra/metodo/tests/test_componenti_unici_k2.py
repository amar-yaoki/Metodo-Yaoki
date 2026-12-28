"""K.2 (lista METODO): componenti unici dell'interfaccia. Il modello di `KERNEL.md` (K.1) ha la sezione
«## Componenti unici»: ogni elemento d'interfaccia usato in più schermate ha un solo file e i posti da cui si monta;
`controlla_kernel.py` avvisa e poi blocca (stessa data «Blocco dal» di K.1) un commit che monta un componente unico
fuori dai suoi posti. Vale per qualsiasi linguaggio.

Contratto per chi lavora al punto (scritto dalla Regia 19, 26/11, prima del codice):
  · formato di una riga della sezione, una per componente:
        - `src/ui/Composer.vue` — montato in: `src/views/Mail.vue`, `src/views/Contact.vue`
  · «montare» = il file in stage contiene un tag che apre con il nome del file del componente senza estensione
    (`<Composer` seguito da spazio, `>` o `/`) oppure ne importa il percorso (il nome del file con o senza estensione
    in una riga `import`/`from`/`require`); il file del componente stesso e i suoi posti sono liberi;
  · `parse_kernel` restituisce anche `componenti`: lista di {"file": ..., "montato_in": [...]};
  · prima di «Blocco dal» il commit passa (codice 0) e l'uscita dice «K.2»; da quel giorno codice 3;
  · la copiatura del markup la controlla già G.43 (`non_copiare.py`): qui solo il montaggio.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
CONTROLLO = HERE / "controlla_kernel.py"
sys.path.insert(0, str(HERE))
import controlla_kernel  # noqa: E402
import originali  # noqa: E402


def kernel(blocco_dal: str) -> str:
    return "\n".join([
        "# KERNEL — Prova", "",
        "## Invarianti", "- il compositore è uno solo", "",
        "## File del kernel", "- `src/kernel/*.py`", "",
        "## Test", "- `tests/*.py`", "",
        "## Componenti unici",
        "- `src/ui/Composer.vue` — montato in: `src/views/Mail.vue`, `src/views/Contact.vue`", "",
        "## Controllo", f"- Blocco dal: {blocco_dal}", ""])


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def progetto(tmp_path: Path, blocco_dal: str = "2026-01-01") -> Path:
    repo = tmp_path / "prog"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "prova@prova")
    git(repo, "config", "user.name", "prova")
    (repo / "KERNEL.md").write_text(kernel(blocco_dal), encoding="utf-8")
    (repo / "src" / "ui").mkdir(parents=True)
    (repo / "src" / "ui" / "Composer.vue").write_text("<template><form class=\"composer\"></form></template>\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "primo")
    return repo


def commit_di(repo: Path, rel: str, testo: str) -> subprocess.CompletedProcess:
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")
    git(repo, "add", rel)
    msg = repo / ".git" / "MSG"
    msg.write_text("una schermata\n", encoding="utf-8")
    return subprocess.run([sys.executable, str(CONTROLLO), str(msg)], cwd=repo, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def test_il_modello_del_kernel_ha_la_sezione():
    assert "## Componenti unici" in originali.percorso(ROOT, "_docs/metodo/kernel-fla/SKILL.md", "it").read_text(encoding="utf-8")


def test_parse_kernel_legge_i_componenti():
    out = controlla_kernel.parse_kernel(kernel("2026-01-01"))
    assert out["componenti"] == [{"file": "src/ui/Composer.vue",
                                  "montato_in": ["src/views/Mail.vue", "src/views/Contact.vue"]}]


def test_montare_fuori_posto_blocca(tmp_path):
    repo = progetto(tmp_path)
    r = commit_di(repo, "src/views/Settings.vue", "<template><Composer :to=\"x\" /></template>\n")
    assert r.returncode == 3, r.stdout + r.stderr
    assert "Composer" in r.stdout + r.stderr and "src/views/Settings.vue" in r.stdout + r.stderr


def test_importare_fuori_posto_blocca(tmp_path):
    repo = progetto(tmp_path)
    r = commit_di(repo, "src/views/Settings.js", "import Composer from '../ui/Composer.vue'\n")
    assert r.returncode == 3, r.stdout + r.stderr


def test_montare_nel_suo_posto_e_libero(tmp_path):
    repo = progetto(tmp_path)
    r = commit_di(repo, "src/views/Mail.vue", "<template><Composer /></template>\n")
    assert r.returncode == 0, r.stdout + r.stderr


def test_un_nome_simile_non_conta(tmp_path):
    repo = progetto(tmp_path)
    r = commit_di(repo, "src/views/Settings.vue", "<template><ComposerHint /></template>\n")
    assert r.returncode == 0, r.stdout + r.stderr


def test_prima_della_data_avvisa_soltanto(tmp_path):
    repo = progetto(tmp_path, blocco_dal="2099-01-01")
    r = commit_di(repo, "src/views/Settings.vue", "<template><Composer /></template>\n")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "K.2" in r.stdout + r.stderr


def test_un_test_o_un_documento_non_e_una_schermata(tmp_path):
    """Un file di prova o un documento che nomina il componente non lo monta in una schermata (segnalazione di un progetto, 27/11)."""
    repo = progetto(tmp_path)
    for rel, testo in (("tests/test_mail.py", "from src.ui import Composer\n"),
                       ("backend/tests/test_unici.py", "import Composer\n"),
                       ("src/views/Mail.spec.js", "import Composer from '../ui/Composer.vue'\n"),
                       ("docs/guida.md", "Esempio: `<Composer />`\n")):
        r = commit_di(repo, rel, testo)
        assert r.returncode == 0, f"{rel}: {r.stdout}{r.stderr}"
