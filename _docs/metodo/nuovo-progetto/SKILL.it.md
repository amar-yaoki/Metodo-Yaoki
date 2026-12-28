---
name: nuovo-progetto
description: "Si crea un progetto nuovo (o si porta nel Metodo uno che esiste): cartelle, lista ACCETTAZIONE iniziale, hook, KERNEL.md, livello 4 .claude/, copie del nucleo e delle skill."
---

# NUOVO PROGETTO — Dalla cartella vuota al primo punto della lista

> Modulo del Metodo Yaoki. Definito: 18/10/2026 (ultimo modulo della proposta R04). Autore: Amar Amoretti.
> È una lista di passi: il dettaglio di ogni passo sta nel suo modulo e qui non si copia.
> Vale anche per un progetto che esiste già e entra nel Metodo: si fanno i passi che mancano.

---

## Regola 1 — Prima la decisione, poi le cartelle

- Un progetto nuovo lo decide il pilota. La Regia del progetto nasce con lui (`_docs/metodo/regia/SKILL.md` Regola 1, Regola 6).
- Gli si dà una **sigla** (2–4 lettere, es. ALFA, SH) e, se il progetto sta nella radice del Metodo (`PJ-*`), una riga nel registro `_docs/PROGETTI.md`: sigla, nome, stack, percorso. Lo stato del progetto non va nel registro: sta nella lista (Regola 3).
- Stack dei prodotti nuovi: quello deciso dal pilota, salvo un motivo scritto in un ADR (`_docs/metodo/documentazione/SKILL.md`).

## Regola 2 — Cartelle e CLAUDE.md

Vedi `_docs/metodo/struttura/SKILL.md`, «Struttura progetto singolo».

## Regola 3 — Lista ACCETTAZIONE iniziale e Piano

- Senza lista un progetto non ha un Piano e non ha uno stato. File: `PJ-<nome>/docs/internal/ACCETTAZIONE-<SIGLA>-R01-<gg_mm_aaaa>.md`.
- Formato delle righe e stati: `_docs/metodo/lavoro/SKILL.md` («Formato standard di una lista punti»).
- In cima, nell'ordine (`_docs/metodo/regia/SKILL.md` Regole 5, 7, 8): **Obiettivo 8+**, **Rotta** (scritta dal pilota), **Urgenze** (anche vuota).
- Modello dell'Obiettivo: titolo `## Obiettivo 8+ — voto per area (misurato il gg/mm)`, colonne `Area | Oggi | Obiettivo | Punti che portano a 8 | Come si misura`. «Oggi» è un numero: finché un'area non è misurata il Piano avvisa, e la prima misura è uno dei primi punti.
- I primi punti sono quelli di questa lista che mancano (hook, KERNEL.md, deploy), ognuno con criterio e stato `da approvare`.
- Piano: `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py PJ-<nome>`. Il Piano dei Piani lo trova da solo (`_infra/piano/gen_piani.py` legge ogni `PJ-*` con una lista).

## Regola 4 — Repository del codice: nucleo, skill, hook

- Copie del Metodo nel repository (nucleo `AGENTS.md`, skill, `controlla_kernel.py`, `tipo_giro.py`), per qualsiasi progetto anche fuori dalla radice: `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <PJ-cartella> --allinea --conferma`. Per i `PJ-*` della radice: `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi` copia `AGENTS.md` in ogni `PJ-*/app` con Git. Skill: `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi` (in `.claude/skills/`). Il commit lo fa chi tiene quel repository; senza `--scrivi` i due script controllano che le copie siano fresche.
- Lo stesso comando copia in `.metodo/` le guardie del Metodo (guardia, guardia_prove, guardia_stati, guardia_cartella, i loro pattern e `guardia.json`): girano nel progetto senza la radice del Metodo. Se il progetto non ha hook, scrive i due hook modello `deploy/hooks/pre-commit` e `commit-msg` che le chiamano; se li ha già, non li tocca e dice cosa aggiungere. La pagella (`--applica`) dà ✓ solo se l'hook installato blocca davvero un caso sbagliato.
- Pre-commit del progetto in `deploy/hooks/pre-commit`, installato nel repository: `_docs/metodo/sessione-memoria/SKILL.md` («Pre-commit hooks dei progetti»). Se blocca si corregge il lavoro (`AGENTS.md` §5).
- Segreti: mai nel repository, `.env` ignorato da Git, valori solo nel gestore di password (`_docs/metodo/sicurezza/SKILL.md`).
- Regole del codice per il linguaggio scelto: `_docs/metodo/standard-codice/SKILL.md`.

## Regola 5 — KERNEL.md dal primo giorno

Vedi `_docs/metodo/kernel-fla/SKILL.md`, «KERNEL.md — modello».

## Regola 6 — Livello 4 `.claude/` solo quando serve

Vedi `documentazione` Regola 6.

## Regola 7 — Produzione e pagine pubbliche

Vedi `AGENTS.md` §7.

---

## Controllo finale (il progetto è nel Metodo quando)

- [ ] riga in `_docs/PROGETTI.md` con sigla e percorso (solo progetti nella radice del Metodo)
- [ ] `PJ-<nome>/CLAUDE.md` che richiama il nucleo
- [ ] lista `ACCETTAZIONE-<SIGLA>-R01` con Obiettivo 8+, Rotta, Urgenze; Piano generato
- [ ] `AGENTS.md` e skill freschi nel repository del codice (i due script senza `--scrivi` dicono «fresca»)
- [ ] pre-commit installato; `KERNEL.md` scritto
- [ ] `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <PJ-cartella> --applica`: la pagella completa, regola per regola; ogni ✗ si corregge o diventa un punto della lista (le righe proposte sono già pronte, `--scrivi` le salva in `_docs/proposte/`)
- [ ] in dettaglio, `sh _infra/metodo/lancia.sh _infra/metodo/regole_progetti.py <PJ-cartella>` dalla radice del Metodo: ✓ per ogni regola che chiede qualcosa al progetto (cartelle e CLAUDE.md, anteprima, smoke check, limiti di risorse, accessibilità, manuale se il progetto è «grande», permesso del giro pulito). Il permesso del giro pulito nei permessi di Claude lo aggiunge il pilota a mano
- [ ] `sh _infra/metodo/lancia.sh _infra/metodo/controlla_checklist.py <repository> --registro`: voci del pilota da firmare. Ogni ✗ si corregge o diventa un punto della lista
- [ ] commit e push del repository documentale con i soli file del progetto, per nome
