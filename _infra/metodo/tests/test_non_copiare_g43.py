"""G.43 (lista METODO): AI-Slop prevention, lo strumento `non_copiare.py`.

Una copia nuova, letterale o con i nomi cambiati, di Python, JavaScript/Vue o PHP, fuori dall'elenco di partenza di
`.metodo/copie.json`, blocca (codice 3) con un messaggio in italiano; passa solo con la riga «Copia ammessa: motivo».
Una coppia già nell'elenco non blocca, una che cresce sì, una che scende dà l'avviso «aggiorna l'elenco».
Una zona in modo «avvisa» non blocca; «blocca» senza una precisione misurata ≥ 0,67 è rifiutato.
jscpd senza Node non blocca e lo dice. `misura_aree.py` ha la riga «copie».
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "non_copiare.py"
MISURA = ROOT / "_infra" / "metodo" / "misura_aree.py"
UTF8 = {**os.environ, "PYTHONIOENCODING": "utf-8"}   # misura_aree prints with the console encoding

PY_ORIG = '''def build_contact_summary(contact, include_notes, max_fields):
    lines = []
    shown = 0
    for field in contact.fields:
        if field.value is None or field.value == "":
            continue
        label = field.label.strip().title()
        lines.append(f"{label}: {field.value}")
        shown += 1
        if shown >= max_fields:
            break
    if include_notes and contact.notes:
        lines.append("Notes: " + contact.notes.strip())
    summary = "\\n".join(lines)
    return {"count": shown, "text": summary}
'''
PY_RENAMED = '''def make_company_digest(company, with_remarks, limit):
    rows = []
    counter = 0
    for attr in company.attrs:
        if attr.value is None or attr.value == "":
            continue
        title = attr.caption.strip().title()
        rows.append(f"{title}: {attr.value}")
        counter += 1
        if counter >= limit:
            break
    if with_remarks and company.remarks:
        rows.append("Notes: " + company.remarks.strip())
    digest = "\\n".join(rows)
    return {"count": counter, "text": digest}
'''
JS_ORIG = '''export async function saveContactNote(contactId, noteText, options) {
  const trimmed = noteText.trim()
  if (!trimmed && !options.allowEmpty) {
    throw new Error('Note is empty')
  }
  const payload = { contact_id: contactId, body: trimmed, source: 'desktop' }
  const response = await fetch('/api/notes', { method: 'POST', body: JSON.stringify(payload) })
  if (!response.ok) {
    options.onError(response.status)
    return null
  }
  const saved = await response.json()
  options.onSaved(saved)
  return saved
}
'''
JS_RENAMED = '''export async function storeUserMemo(personKey, memoBody, opts) {
  const clean = memoBody.trim()
  if (!clean && !opts.allowEmpty) {
    throw new Error('Note is empty')
  }
  const packet = { contact_id: personKey, body: clean, source: 'desktop' }
  const reply = await fetch('/api/notes', { method: 'POST', body: JSON.stringify(packet) })
  if (!reply.ok) {
    opts.onError(reply.status)
    return null
  }
  const result = await reply.json()
  opts.onSaved(result)
  return result
}
'''
VUE_ORIG = '''<template>
  <div class="phone-card">
    <span class="phone-card__label">{{ $t('contacts.phone') }}</span>
    <a :href="telLink" class="phone-card__number">{{ formatted }}</a>
    <button type="button" class="phone-card__copy" @click="copyNumber">{{ $t('common.copy') }}</button>
  </div>
</template>
<script setup>
/** Phone card. */
const props = defineProps({ number: String, country: String })
const formatted = computed(() => formatPhone(props.number, props.country))
const telLink = computed(() => 'tel:' + props.number.replace(/\\s+/g, ''))
async function copyNumber() {
  await navigator.clipboard.writeText(props.number)
  toast.success(t('common.copied'))
}
</script>
'''
PHP_ORIG = '''<?php
function build_contact_summary($contact, $includeNotes, $maxFields) {
    $lines = [];
    $shown = 0;
    foreach ($contact->fields as $field) {
        if ($field->value === null || $field->value === '') {
            continue;
        }
        $label = ucwords(trim($field->label));
        $lines[] = $label . ': ' . $field->value;
        $shown++;
        if ($shown >= $maxFields) {
            break;
        }
    }
    if ($includeNotes && $contact->notes) {
        $lines[] = 'Notes: ' . trim($contact->notes);
    }
    return ['count' => $shown, 'text' => implode("\\n", $lines)];
}
'''
PHP_RENAMED = (PHP_ORIG.replace("build_contact_summary", "make_company_digest").replace("$contact", "$company")
               .replace("$includeNotes", "$withRemarks").replace("$maxFields", "$limit").replace("$lines", "$rows")
               .replace("$shown", "$counter").replace("$field", "$attr"))
OTHER_PY = '''def unrelated(a):
    """Nothing in common."""
    return a * 2
'''


def zone(name="codice", radice="src", ext=(".py", ".js", ".vue", ".php"), **extra) -> dict:
    z = {"nome": name, "radice": radice, "estensioni": list(ext), "salta": ["tests"], "righe": 6, "distinte": 4,
         "caratteri_minimi": 4, "maschera_nomi": True, "stesso_file": True, "modo": "blocca",
         "precisione": 0.75, "misurata": "18/11/2026", "ia": "claude-opus-5-5", "guardate": 16, "coppie_zona": 30}
    z.update(extra)
    return z


def project(tmp_path: Path, files: dict[str, str], zones=None, partenza=None, **cfg) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    conf = {"zone": zones or [zone()], "jscpd": False, "partenza": partenza or {"kn7": [], "jscpd": []}}
    conf.update(cfg)
    (tmp_path / ".metodo").mkdir(exist_ok=True)
    (tmp_path / ".metodo" / "copie.json").write_text(json.dumps(conf, indent=1), encoding="utf-8")
    return tmp_path


def run(root: Path, *args: str, env=None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), "--radice", str(root), *args], capture_output=True, text=True,
                          encoding="utf-8", env=env)


def windows(root: Path, a: str, b: str) -> int:
    r = run(root, "--misura", "--json")
    assert r.returncode == 0, r.stdout + r.stderr
    for e in json.loads(r.stdout)["kn7"]:
        if (e["a"], e["b"]) == (a, b):
            return e["finestre"]
    raise AssertionError(f"coppia {a} ↔ {b} assente:\n{r.stdout}")


def test_literal_copy_blocks_in_every_language(tmp_path):
    for ext, text in ((".py", PY_ORIG), (".js", JS_ORIG), (".vue", VUE_ORIG), (".php", PHP_ORIG)):
        root = project(tmp_path / ext[1:], {f"src/a{ext}": text, f"src/b{ext}": text, "src/c.py": OTHER_PY})
        r = run(root)
        assert r.returncode == 3, (ext, r.stdout, r.stderr)
        assert f"src/a{ext}" in r.stdout and f"src/b{ext}" in r.stdout and "copia nuova" in r.stdout, r.stdout
        assert "Copia ammessa" in r.stdout, "il messaggio dice cosa fare"


def test_renamed_copy_blocks(tmp_path):
    for ext, orig, renamed in ((".py", PY_ORIG, PY_RENAMED), (".js", JS_ORIG, JS_RENAMED), (".php", PHP_ORIG, PHP_RENAMED)):
        root = project(tmp_path / ext[1:], {f"src/orig{ext}": orig, f"src/nuovo{ext}": renamed})
        r = run(root)
        assert r.returncode == 3, (ext, r.stdout, r.stderr)
        assert "nomi cambiati" in r.stdout, r.stdout


def test_renamed_copy_not_seen_without_mask(tmp_path):
    root = project(tmp_path, {"src/orig.py": PY_ORIG, "src/nuovo.py": PY_RENAMED}, zones=[zone(maschera_nomi=False)])
    assert run(root).returncode == 0


def test_copy_in_the_same_file_blocks(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG + "\n\n" + PY_ORIG.replace("build_contact_summary", "again")})
    r = run(root)
    assert r.returncode == 3, r.stdout
    assert "stesso file" in r.stdout


def test_skeleton_lines_found_everywhere_do_not_make_a_copy(tmp_path):
    files = {f"src/v{i}.py": PY_ORIG.replace("build_contact_summary", f"f{i}") for i in range(4)}
    assert run(project(tmp_path / "tutte", files)).returncode == 3
    root = project(tmp_path / "rare", files, zones=[zone(file_max_riga=3)])
    r = run(root)
    assert r.returncode == 0, r.stdout


def test_list_of_names_is_not_a_copy(tmp_path):
    names = "".join(f"    alpha_{i}, beta_{i}, gamma_{i},\n" for i in range(8))
    root = project(tmp_path, {"src/a.py": "x = (\n" + names + ")\n", "src/b.py": "y = (\n" + names + ")\n"})
    assert run(root).returncode == 0


def test_pair_in_starting_list_does_not_block(tmp_path):
    files = {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG}
    root = project(tmp_path, files)
    n = windows(root, "src/a.py", "src/b.py")
    project(tmp_path, files, partenza={"kn7": [{"zona": "codice", "a": "src/a.py", "b": "src/b.py", "finestre": n}], "jscpd": []})
    r = run(root)
    assert r.returncode == 0, r.stdout


def test_growing_pair_blocks(tmp_path):
    files = {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG}
    root = project(tmp_path, files, partenza={"kn7": [{"zona": "codice", "a": "src/a.py", "b": "src/b.py", "finestre": 1}], "jscpd": []})
    r = run(root)
    assert r.returncode == 3, r.stdout
    assert "più blocchi uguali" in r.stdout


def test_copia_ammessa_unblocks(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG})
    msg = tmp_path / "MSG"
    msg.write_text("Aggiunge b\n\nPunto: G.43\nCopia ammessa: test del pilota\n", encoding="utf-8")
    r = run(root, "--message-file", str(msg))
    assert r.returncode == 0, r.stdout
    assert "AMMESSA" in r.stdout and "test del pilota" in r.stdout
    r = run(root, str(msg))   # hook commit-msg: the message file as positional argument
    assert r.returncode == 0, r.stdout


def test_copia_ammessa_from_branch_commits(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG})
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True)
    git("init", "-q", "-b", "main")
    git("-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-q", "--allow-empty", "-m", "base")
    (root / "src" / "b.py").write_text(PY_ORIG, encoding="utf-8")
    git("-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-q", "--allow-empty", "-m", "b\n\nCopia ammessa: voluta")
    assert run(root, "--base", "HEAD~1").returncode == 0
    assert run(root, "--base", "HEAD").returncode == 3
    # hook of the next commit on a branch: the line of the earlier commit of the branch still holds
    git("checkout", "-q", "-b", "lavoro", "HEAD~1")
    # messaggio diverso dal primo: con lo stesso messaggio e lo stesso secondo git darebbe lo stesso hash (lavoro == main) e il test sarebbe instabile
    git("-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-q", "--allow-empty", "-m", "b su lavoro\n\nCopia ammessa: voluta")
    msg = root.parent / "MSG-dopo"
    msg.write_text("commit dopo, senza la riga\n", encoding="utf-8")
    r = run(root, str(msg))
    # Diagnosi (Linux e macOS, 15/12): se il blocco scatta, il messaggio dice cosa vede git, non solo il codice di uscita.
    assert r.returncode == 0, "\n".join([r.stdout, r.stderr, "branch: " + git("branch", "--show-current").stdout,
                                         "main..HEAD: " + git("log", "--format=%h %s | %b", "main..HEAD").stdout,
                                         "tutti: " + git("log", "--all", "--format=%h %D %s").stdout])
    git("checkout", "-q", "main")
    git("reset", "-q", "--hard", "HEAD~1")
    assert run(root, str(msg)).returncode == 3, "su main, senza riga, la copia blocca"


def test_shrinking_list_gives_notice(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG, "src/c.py": OTHER_PY},
                   partenza={"kn7": [{"zona": "codice", "a": "src/a.py", "b": "src/b.py", "finestre": 999},
                                     {"zona": "codice", "a": "src/a.py", "b": "src/c.py", "finestre": 3}], "jscpd": []})
    r = run(root)
    assert r.returncode == 0, r.stdout
    assert r.stdout.count("aggiorna l'elenco") == 2, r.stdout


def test_zone_in_avvisa_mode_does_not_block(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG}, zones=[zone(modo="avvisa", precisione=0.12)])
    r = run(root)
    assert r.returncode == 0, r.stdout
    assert "[AVVISO]" in r.stdout and "copia nuova" in r.stdout


def test_blocca_without_measured_precision_is_refused(tmp_path):
    for bad in ({"precisione": 0.5}, {"precisione": None}, {"misurata": None}, {"ia": None}):
        root = project(tmp_path / str(len(list(tmp_path.iterdir()))), {"src/c.py": OTHER_PY}, zones=[zone(**bad)])
        r = run(root)
        assert r.returncode == 3, (bad, r.stdout)
        assert "0,67" in r.stdout, r.stdout



def test_blocca_needs_16_pairs_or_all_of_a_small_zone_but_at_least_5(tmp_path):
    casi = [({"guardate": 16, "coppie_zona": 40}, 0), ({"guardate": 7, "coppie_zona": 7}, 0), ({"guardate": 5, "coppie_zona": 5}, 0),
            ({"guardate": 10, "coppie_zona": 40}, 3), ({"guardate": 3, "coppie_zona": 3}, 3), ({"guardate": None}, 3)]
    for i, (campione, uscita) in enumerate(casi):
        root = project(tmp_path / f"c{i}", {"src/c.py": OTHER_PY}, zones=[zone(**campione)])
        r = run(root)
        assert r.returncode == uscita, (campione, r.stdout)
        if uscita:
            assert "almeno 5" in r.stdout, r.stdout
    root = project(tmp_path / "avvisa", {"src/c.py": OTHER_PY}, zones=[zone(modo="avvisa", guardate=3, coppie_zona=3)])
    assert run(root).returncode == 0, "sotto le 5 coppie la zona resta «avvisa»"

def test_subzone_uses_its_own_window(tmp_path):
    short = "x = compute_alpha(base)\ny = compute_beta(x)\nz = compute_gamma(y, x)\n"
    files = {"src/mail/a.py": short, "src/mail/b.py": short}
    root = project(tmp_path, files, zones=[zone(), zone(name="posta", prefissi=["mail/"], righe=3, distinte=0)])
    r = run(root)
    assert r.returncode == 3, r.stdout
    assert "zona posta" in r.stdout


def test_no_config_is_off(tmp_path):
    (tmp_path / "a.py").write_text(PY_ORIG, encoding="utf-8")
    r = run(tmp_path)
    assert r.returncode == 0 and "copie.json" in r.stdout


def test_jscpd_without_node_does_not_block(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG}, zones=[zone(modo="avvisa", precisione=None)], jscpd=True)
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("PATH",)}
    env["PATH"] = str(tmp_path / "vuoto")
    r = run(root, "--jscpd", env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "jscpd saltato: manca Node" in r.stdout


def test_jscpd_off_for_the_project(tmp_path):
    root = project(tmp_path, {"src/c.py": OTHER_PY}, zones=[zone(modo="avvisa", precisione=None)], jscpd=False)
    r = run(root, "--jscpd")
    assert r.returncode == 0 and "spento" in r.stdout, r.stdout


def test_misura_aree_has_copie_row(tmp_path):
    root = project(tmp_path, {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG})
    r = subprocess.run([sys.executable, str(MISURA), str(root)], capture_output=True, text=True, encoding="utf-8", env=UTF8)
    assert r.returncode == 0, r.stderr
    row = [line for line in r.stdout.splitlines() if line.startswith("| copie |")]
    assert row, r.stdout
    assert int(row[0].split("|")[2]) == windows(root, "src/a.py", "src/b.py")
    (root / ".metodo" / "copie.json").unlink()
    r = subprocess.run([sys.executable, str(MISURA), str(root)], capture_output=True, text=True, encoding="utf-8", env=UTF8)
    assert "| copie | non misurato" in r.stdout, r.stdout



def suite_repo(tmp_path: Path) -> Path:
    """A clean git repo with one test, a copy known only to jscpd (KN.7 off: zone with a huge window) and jscpd on."""
    root = project(tmp_path / "repo", {"src/a.py": PY_ORIG, "src/b.py": PY_ORIG, "tests/test_ok.py": "def test_ok():\n    pass\n"},
                   zones=[zone(modo="avvisa", precisione=None, righe=500)], jscpd=True)
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True)
    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-q", "-m", "base")
    return root


def run_suite(root: Path, path: str) -> tuple[subprocess.CompletedProcess, dict]:
    env = {**os.environ, "PATH": path, "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(ROOT / "_infra" / "metodo" / "suite.py"), "--radice", str(root), "--test", "tests",
                        "--fila"], capture_output=True, text=True, encoding="utf-8", env=env)
    rapporti = list((root / "_docs" / "suite").glob("SUITE-*.json"))
    assert rapporti, r.stdout + r.stderr
    return r, json.loads(rapporti[0].read_text(encoding="utf-8"))


def test_clean_run_without_node_says_jscpd_skipped(tmp_path):
    root = suite_repo(tmp_path)
    solo_git = str(Path(shutil.which("git")).parent)   # git, but no Node
    if shutil.which("npx", path=solo_git):   # macOS (Homebrew): git e npx stanno nella stessa cartella, Node non si può togliere dal PATH
        pytest.skip("npx sta accanto a git: il test non può togliere Node dal PATH")
    r, data = run_suite(root, solo_git)
    assert r.returncode == 0, r.stdout + r.stderr
    assert data["copie"]["esito"] == "saltato" and data["falliti"] == 0
    assert "jscpd saltato: manca Node" in r.stdout


def test_clean_run_blocks_a_new_jscpd_copy(tmp_path):
    root = suite_repo(tmp_path)
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "finto_jscpd.py").write_text(
        "import json, sys, pathlib\n"
        "out = pathlib.Path(sys.argv[sys.argv.index('-o') + 1])\n"
        "out.mkdir(parents=True, exist_ok=True)\n"
        "dup = {'firstFile': {'name': 'src/a.py', 'start': 1, 'end': 15}, 'secondFile': {'name': 'src/b.py', 'start': 1, 'end': 15}}\n"
        "(out / 'jscpd-report.json').write_text(json.dumps({'duplicates': [dup]}))\n", encoding="utf-8")
    (fake / "npx.cmd").write_text(f'@"{sys.executable}" "%~dp0finto_jscpd.py" %*\r\n', encoding="utf-8")
    (fake / "npx").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/finto_jscpd.py" "$@"\n', encoding="utf-8")
    (fake / "npx").chmod(0o755)
    r, data = run_suite(root, str(fake) + os.pathsep + os.environ.get("PATH", ""))
    assert r.returncode == 3, r.stdout + r.stderr
    assert data["copie"]["esito"] == "ROSSO" and data["falliti"] == 1
    assert "G.43 jscpd" in r.stdout and "src/a.py" in r.stdout
