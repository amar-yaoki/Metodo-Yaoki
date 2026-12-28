---
name: collaborazione-ia
description: "Si coinvolge un'IA diversa da Claude (DeepSeek, Qwen, GPT, Nemotron, OpenCode…) o un prodotto con più IA: ruoli, brief, consegna, controllo, attribuzione."
---

# COLLABORAZIONE TRA IA — Meccanici esterni con brief e consegna delimitati

> Modulo del Metodo Yaoki R04 (punto IA.1, 15/10/2026). Autore: Amar Amoretti.
> Fonte: proposta R04, sezione (d). Sostituisce il prompt OpenCode
> (fermo al 14/07, in archivio nel repository del pilota).
> Immagine del pilota: i meccanici puliscono l'auto, sistemano le gomme, lucidano. Il pilota verifica e guida.

---

## Regola 1 — Ruoli

| Ruolo | Chi | Può | Non può |
|---|---|---|---|
| Meccanico esterno | DeepSeek, Qwen, GPT, Nemotron, Cline, OpenCode… | Lavorare sul brief, su un ramo `ia/<modello>/<ID>` o una patch in `_interchange/` | Push su `main`, deploy, lista, segreti, file fuori dal brief |

Il meccanico esterno non conosce il Metodo, non ha la memoria, non legge la lista: sa solo ciò che c'è nel suo brief.

## Regola 2 — Quando si usa un'IA esterna

- Lo decide la Regia, con l'ok del pilota, punto per punto. Mai un'IA esterna su un punto senza criterio approvato.
- Va bene per lavoro **delimitato e controllabile dalla macchina** (uno script, una funzione con test, una traduzione, una conversione di file): il criterio si prova con un test che gira senza di lei.
- Non va bene per: decisioni di Rotta o di interfaccia, sicurezza e segreti, produzione, liste e Piani, moduli del Metodo,
  codice che tocca dati di clienti reali.

## Regola 3 — Brief delimitato

- Senza brief un'IA esterna non lavora. Il brief nasce **solo** dal modello unico `_docs/metodo/collaborazione-ia/BRIEF.md`.
- Sezioni fisse: ID e criterio · contesto minimo · file ammessi · file vietati · comandi ammessi · cosa non fare ·
  consegna attesa · prove richieste · attribuzione. Le regole fisse del modello restano in ogni copia.
- Il brief sta in `_interchange/BRIEF-<SIGLA>-<ID>-<modello>.md`.
- Prima di mandarlo la Regia lancia `sh _infra/metodo/lancia.sh _infra/metodo/controlla_brief.py <brief>`: codice 3 (sezione mancante, vuota
  o ancora «da riempire») = il brief non parte.
- File ammessi: percorsi esatti, il meno possibile. Comandi ammessi: esatti, copiabili.

## Regola 4 — Consegna delimitata (IA.2)

- La consegna arriva su un ramo `ia/<modello>/<ID>` o come patch in `_interchange/`, con la nota `CONSEGNA-<SIGLA>-<ID>-<modello>.md` a formato fisso (sezioni Fatto · Non fatto · File toccati · Comandi eseguiti · Domande, nel modello di brief).
- All'arrivo la Regia lancia `sh _infra/metodo/lancia.sh _infra/metodo/controlla_consegna.py <nota CONSEGNA> [--ramo <ramo>]`: codice 3 (nome della
  nota fuori forma, sezione mancante, vuota o ripetuta, ramo `main`/`master` o con modello o ID diversi dalla nota) = respinta.
- Mai push su `main`, deploy, modifiche alla lista o ai segreti da un meccanico esterno.

## Regola 5 — Non fidato finché non passa i test

- La Regia (o la sessione di lavoro del punto) **riesegue** i test e la CI sul commit della consegna.
- Una prova scritta da un meccanico esterno (output incollato, "tutti i test verdi") non vale finché la macchina non la riproduce.
- Prima di applicare: test rosso sul codice di partenza, verde sul commit della consegna.

## Regola 6 — File toccati controllati (IA.3)

- I file toccati dalla consegna si confrontano con i file ammessi del brief. Un file fuori lista → consegna respinta, intera.
- La Regia lancia `sh _infra/metodo/lancia.sh _infra/metodo/controlla_consegna.py <nota> --brief <brief> --base <rif> --ramo ia/<modello>/<ID>`
  (o `--brief <brief> --patch <file.patch>`): file fuori dai «File ammessi» (la nota esclusa) → codice 3, elencati tutti; contano rinomine e cancellazioni; senza «File ammessi» leggibili → codice 3.

## Regola 7 — Attribuzione

- Tag `ia:<modello>` nella colonna Prove della riga (es. `ia:deepseek-v3.2`): lo scrive chi tiene la riga, non il meccanico esterno.
- Sui commit della consegna il trailer `Yaoki-IA: <modello>` (o `Co-Authored-By`). Il Piano mostra chi ha prodotto cosa.

## Regola 8 — `_interchange/` pulito (IA.4)

- In `_interchange/` restano solo brief e consegne aperti. Chiuso il punto, brief, patch e nota CONSEGNA vanno in
  `_interchange-archive/` con la riga di INDEX.

## Regola 9 — Prodotto con più IA

- Un prodotto con più IA usa lo stesso schema: più "teste" producono, un verificatore controlla, l'umano approva;
  ogni risposta registra il modello.
- La proposta per quel prodotto va alla sua Regia: questo metodo non la decide.

---

## Come la Regia controlla una consegna

1. La nota CONSEGNA c'è, con le cinque sezioni (`controlla_consegna.py`, con `--ramo` se arriva su un ramo); le «Domande» hanno risposta prima di andare avanti.
2. File toccati (Regola 6): `controlla_consegna.py` con `--brief` (e `--base`+`--ramo` o `--patch`). Codice 3 → respinta, si dice al meccanico quali file.
6. Lettura del diff: niente fuori dal criterio, niente docblock o `$t()` tolti, niente controlli indeboliti.
7. Tutto in regola → la Regia applica il lavoro (merge del ramo o `git am` della patch) e porta la riga a `provato`
   con `ia:<modello>`. "Verificato" resta del pilota.
8. Respinta → nota breve al meccanico con il motivo misurato; un nuovo giro parte da un brief corretto.
