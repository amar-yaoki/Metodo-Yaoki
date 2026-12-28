"""A.11, A.12 e A.15 (lista METODO): ciò che un progetto dichiara in `.metodo/dichiarati.json`, controllato.

A.11: la tabella rotte per ruolo si genera dal codice; una rotta nuova, tolta o con ruoli cambiati è rossa, e così una
rotta di cui nessuno ha detto se porta dati personali. A.12: ogni pagina che cresce ha soglie e un test con almeno
100.000 righe. A.15: i campi dichiarati si contano in sola lettura, e un campo sempre vuoto è rosso.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "controlla_dichiarati.py"
ROUTES = [
    {"method": "GET|HEAD", "uri": "api/home", "middleware": ["api"]},
    {"method": "GET|HEAD", "uri": "api/me", "middleware": ["Illuminate\\Auth\\Middleware\\Authenticate:sanctum"]},
    {"method": "GET|HEAD", "uri": "api/users", "middleware": [
        "Illuminate\\Auth\\Middleware\\Authenticate:sanctum",
        "Spatie\\Permission\\Middleware\\RoleMiddleware:operator|admin"]},
    {"method": "GET|HEAD", "uri": "api/top", "middleware": [
        "auth:sanctum", "role:investor|admin", "role:admin"]},
]


def run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(repo), *args], capture_output=True, text=True, encoding="utf-8")


def declared(repo: Path) -> dict:
    return json.loads((repo / ".metodo" / "dichiarati.json").read_text(encoding="utf-8"))


def declare(repo: Path, data: dict) -> None:
    (repo / ".metodo").mkdir(exist_ok=True)
    (repo / ".metodo" / "dichiarati.json").write_text(json.dumps(data), encoding="utf-8")


def emit(repo: Path, name: str, data) -> list[str]:
    """Un comando del progetto che stampa un JSON (come `php artisan route:list --json`)."""
    (repo / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    (repo / f"{name}.py").write_text(
        f"import sys\nopen('{name}.in','w').write(sys.stdin.read())\nprint(open('{name}.json').read())\n", encoding="utf-8")
    return [sys.executable, f"{name}.py"]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "ruoli.php").write_text("dichiarati.json", encoding="utf-8")
    (tmp_path / "tests" / "molti.php").write_text("dichiarati.json GET api/home", encoding="utf-8")
    declare(tmp_path, {
        "ruoli": {"elenco": emit(tmp_path, "rotte", ROUTES), "prova": "tests/ruoli.php", "rotte": {}},
        "crescita": {"prova": "tests/molti.php", "pagine": {"GET api/home": {"righe": 200000, "tempo_ms": 2000, "memoria_mb": 16}}},
        "campi": {"conta": emit(tmp_path, "conta", [
            {"source": "bets", "field": "result", "total": 10, "filled": 7}]), "pagine": {"/ricavi": ["bets.result"]}},
    })
    assert run(tmp_path, "--ruoli", "--scrivi").returncode == 3, "le rotte nuove vanno ancora dichiarate"
    data = declared(tmp_path)
    for route in data["ruoli"]["rotte"].values():
        route["personali"] = False
    declare(tmp_path, data)
    return tmp_path


def test_la_tabella_si_genera_dal_codice(repo):
    routes = {k: v["ruoli"] for k, v in declared(repo)["ruoli"]["rotte"].items()}
    assert routes == {"GET api/home": ["*"], "GET api/me": ["auth"], "GET api/users": ["admin", "operator"], "GET api/top": ["admin"]}
    r = run(repo, "--ruoli")
    assert r.returncode == 0, r.stdout + r.stderr


def test_rotta_nuova_tolta_o_cambiata_e_rossa(repo):
    changed = [dict(ROUTES[0]), ROUTES[1], dict(ROUTES[2], middleware=["auth:sanctum"]), {"method": "POST", "uri": "api/new", "middleware": []}]
    emit(repo, "rotte", changed)
    r = run(repo, "--ruoli")
    assert r.returncode == 3
    for name in ("GET api/users", "POST api/new", "GET api/top"):
        assert name in r.stdout, r.stdout


def test_dati_personali_non_dichiarati_sono_rossi_e_scrivi_tiene_le_scelte(repo):
    data = declared(repo)
    data["ruoli"]["rotte"]["GET api/users"]["personali"] = True
    data["ruoli"]["rotte"]["GET api/me"]["personali"] = None
    declare(repo, data)
    r = run(repo, "--ruoli", "--scrivi")
    assert r.returncode == 3 and "GET api/me" in r.stdout and "GET api/users" not in r.stdout
    assert declared(repo)["ruoli"]["rotte"]["GET api/users"]["personali"] is True


def test_comando_delle_rotte_che_non_risponde_e_rosso(repo):
    """A.14 vale anche qui: nessuna rotta letta non è «tutto a posto»."""
    emit(repo, "rotte", [])
    assert run(repo, "--ruoli").returncode == 3
    data = declared(repo)
    data["ruoli"]["elenco"] = [sys.executable, "-c", "raise SystemExit(1)"]
    declare(repo, data)
    assert run(repo, "--ruoli").returncode == 3


@pytest.mark.parametrize("change", [{"righe": 5000}, {"tempo_ms": 0}, {"memoria_mb": None}])
def test_crescita_senza_molti_dati_o_senza_soglia_e_rossa(repo, change):
    assert run(repo, "--crescita").returncode == 0
    data = declared(repo)
    data["crescita"]["pagine"]["GET api/home"].update(change)
    declare(repo, data)
    r = run(repo, "--crescita")
    assert r.returncode == 3 and "GET api/home" in r.stdout


def test_crescita_senza_il_suo_test_e_rossa(repo):
    (repo / "tests" / "molti.php").write_text("altro", encoding="utf-8")
    assert run(repo, "--crescita").returncode == 3


def test_campi_pieni_verde_e_la_domanda_e_solo_un_conteggio(repo):
    r = run(repo, "--campi")
    assert r.returncode == 0, r.stdout + r.stderr
    sql = (repo / "conta.in").read_text(encoding="utf-8")
    assert sql.upper().startswith("SELECT") and "COUNT(result)" in sql and ";" not in sql


def test_campo_sempre_vuoto_o_senza_risposta_e_rosso(repo):
    emit(repo, "conta", [{"source": "bets", "field": "result", "total": 10, "filled": 0}])
    r = run(repo, "--campi")
    assert r.returncode == 3 and "bets.result" in r.stdout and "/ricavi" in r.stdout
    for reason, code in (("", 3), ("nessun partner ancora", 0)):
        data = declared(repo)
        data["campi"]["vuoti_ammessi"] = {"bets.result": reason}
        declare(repo, data)
        assert run(repo, "--campi").returncode == code, "un campo vuoto passa solo con il motivo scritto"
    emit(repo, "conta", [])
    assert run(repo, "--campi").returncode == 3


def test_un_nome_di_campo_strano_non_diventa_una_domanda(repo):
    data = declared(repo)
    data["campi"]["pagine"]["/ricavi"] = ["bets.result; DROP TABLE bets"]
    declare(repo, data)
    assert run(repo, "--campi").returncode == 3
    assert not (repo / "conta.in").exists()


def test_chi_non_ne_ha_lo_scrive_con_il_motivo(repo):
    declare(repo, {"ruoli": {"nessuno": "sito senza accesso"}, "crescita": {"nessuno": ""}})
    assert run(repo, "--ruoli").returncode == 0
    assert run(repo, "--crescita").returncode == 3, "senza motivo non vale"
    assert run(repo, "--campi").returncode == 3, "niente scritto non vale"


def test_il_registro_delle_regole_chiede_le_tre_dichiarazioni(repo, tmp_path_factory):
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import regole_progetti
    checks = {r["id"]: r["controllo"] for r in regole_progetti.REGOLE}
    empty = tmp_path_factory.mktemp("vuoto")
    for rule in ("A.11", "A.12", "A.15"):
        assert checks[rule](repo) is None, rule
        assert "dichiarati.json" in checks[rule](empty), rule
