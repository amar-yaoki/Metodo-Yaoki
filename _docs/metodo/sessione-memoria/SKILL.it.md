---
name: sessione-memoria
description: Apertura, durante e chiusura di una sessione; commit; messaggi tra sessioni; memoria e backup.
---

# SESSIONE — Apertura, lavoro e chiusura di una sessione IA

<!-- Rev: R01 2026-10-12 -->

## Apertura sessione
1. Leggi il nucleo `AGENTS.md` (Claude Code lo carica da solo tramite `CLAUDE.md`)
2. Leggi il CLAUDE.md del progetto specifico e le impostazioni del Metodo (`.metodo/impostazioni.json`, N.14): metafore, risposte Easy o dettagliate, lingua, tetto di spesa; se il file manca, lo propone `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella>` (N.15, `/myaoki`). Non allentano mai produzione, «verificato», segreti, dati personali
3. Leggi la lista ACCETTAZIONE corrente del progetto (unica fonte di stato) — è una sessione di Regia? segui `_docs/metodo/regia/SKILL.md` Regola 6; è una sessione di lavoro? leggi il brief e la riga del tuo punto
4. Se un'altra AI ha lavorato sul progetto, leggi il file di interscambio in `_interchange/`

## Durante la sessione (periodicamente, prima di compattazioni)
- Salva un riassunto della sessione in `_backup-claude-memory/sessioni/SESSIONE-<data>-<tema>.md`
- Aggiorna l'indice `_backup-claude-memory/sessioni/INDEX.md` con one-liner
- Il riassunto contiene: cosa fatto, decisioni prese, cosa resta da fare
- Costo (M.5): una riga `Costo: <numero> <USD|EUR> · Punto: <ID>[, <ID>]` (più punti: costo diviso in parti uguali); il Piano del Metodo la somma per punto e per fase
- Risparmio (M.6): almeno una riga `Risparmio: <consiglio>` con la misura su cui si basa (es. «finestra di 5 ore al 74%», «contesto al 45%»), anche ai passaggi importanti; un consiglio senza misura non vale. Il Piano del Metodo avvisa per i riassunti che non ce l'hanno (dal 20/10).
- Sigle (M.17): una riga `Sigle G.30: <n>` con i blocchi dell'hook delle sigle della sessione, da `sh _infra/metodo/lancia.sh _infra/metodo/controlla_sigle_chat.py --conta` (il giorno, per sessione). Se per 3 sessioni di fila sono più di 1, la Regia propone l'hook che chiede di riscrivere solo le righe con la sigla.
- Fallo PRIMA che il contesto venga compattato, così non si perde nulla

## Chiusura sessione
1. Aggiorna la riga del punto nella lista ACCETTAZIONE (stato, data, prove) e committa la lista (il checkpoint non si scrive più: R03). Il Piano si rigenera e ripubblica una volta per gruppo di cambi (M.10), non a ogni riga; la lista si committa sempre
2. Salva/aggiorna riassunto sessione in `_backup-claude-memory\sessioni\`
3. Backup memoria Claude in `_backup-claude-memory/`
4. Se serve interscambio con altra AI, crea/aggiorna file in `_interchange/`
5. **Commit e push del repository documentale** (vedi `_docs/metodo/struttura/SKILL.md`, sezione «Repository documentale»)
6. Consumo (N.45): `get_usage`, scritto nella riga «Risparmio:» del riassunto

## Messaggi tra sessioni (N.7)
- Note, «LETTO», formato: `_docs/metodo/regia/SKILL.md` Regola 9.
- Le note per la Regia vanno a «parent» (la sessione che ha avviato quella di lavoro) o alla Regia attiva del progetto, mai a un id scritto a mano nel brief. Chi subentra come Regia scrive subito a ogni sessione figlia «ora la Regia sono io», con il proprio id (G.20).

## Commit: chi ha fatto il lavoro (P.12)
Ogni commit di lavoro su un punto ha nell'oggetto l'ID del punto (`fix(c10): …` oppure `… (C.10)`) e, in fondo al messaggio, la riga:

    IA: <modello> · <potenza>        es.  IA: claude-opus-5-5 · alta

Nei commit di lavoro aggiungi anche la riga `Punto: <ID>`: senza, il Piano non sa chi ha lavorato sul punto. **Un commit per punto** (il pilota 13/10): la guardia legge una sola riga `Punto:`; più righe della lista insieme solo con `Regia: <progetto>`.

Il Piano del progetto ne ricava modello, potenza, data e durata stimata (tabella «Chi ha lavorato»). Una sessione che non conosce la propria potenza scrive solo il modello. Solo numeri e nomi: mai il testo delle conversazioni (`_docs/metodo/sicurezza/SKILL.md` Regola 9). Un'IA esterna dichiara il modello con la prova `ia:<modello>` nella riga della lista.

## Pre-commit hooks dei progetti (enforcement automatico)
Ogni progetto con Git ha un pre-commit hook in `deploy/hooks/pre-commit` che blocca il commit se:
- Metodi PHP pubblici/protetti senza docblock
- Componenti Vue senza commento `/**` in cima a `<script setup>`
- Stringhe italiane hardcoded nel codice PHP (fuori da TranslationService)
- Classi Dart pubbliche senza doc comment `///`

Per installare/reinstallare: `cp deploy/hooks/pre-commit app/.git/hooks/pre-commit && chmod +x app/.git/hooks/pre-commit`
Se il hook blocca: `AGENTS.md` §5.

Il repository documentale del Metodo ha i suoi hook in `.githooks/` (segreti, guardie del Metodo): vedi `_docs/metodo/struttura/SKILL.md`.

## Durante la sessione — comportamento
- Nella radice del Metodo (cartella condivisa da tutte le sessioni) non si cambia ramo: si resta su `main`. Un lavoro su un ramo si fa in un worktree, mai con `git switch` o `git checkout` nella cartella condivisa (G.18).
- Le sessioni di lavoro lavorano sempre in un worktree, anche senza cambiare ramo; nella radice condivisa stanno solo le Regie, che fanno commit con `git commit -- <file>` dopo `git branch --show-current`. La guardia `guardia_cartella.py` lo controlla al commit (G.25).
- Se trovi codice non conforme, segnalalo: `AGENTS.md` §4.

---

# Struttura memoria Claude e backup

> Come funziona la memoria persistente di Claude Code, come fare backup, come sincronizzare tra PC.

---

## Dove si trova la memoria

```
C:\Users\<utente>\.claude\projects\C--Users-<utente>\memory\
  MEMORY.md          <- indice (caricato automaticamente ad ogni sessione)
  <tipo>_<nome>.md   <- file memoria individuali
```

### Tipi di memoria

Prefissi: `user_`, `feedback_`, `project_`, `reference_`.

---

## Backup obbligatorio

### Quando
- A **fine di ogni sessione** di lavoro
- Prima di spostare il progetto su un altro PC

### Dove
```
_backup-claude-memory/
  <data>\                            <- cartella con data del backup
    MEMORY.md
    project_<nome>.md
    feedback_context_loss_priority.md
    ...tutti i file memory
```

### Come
Copiare l'intera cartella memory in `_backup-claude-memory\<data>\`.

---

## Sincronizzazione tra PC

L'utente lavora su piu PC. La cartella `_backup-claude-memory\` viene copiata manualmente.
Al primo avvio su un nuovo PC:
1. Copiare il backup piu recente nella cartella memory di Claude
2. Verificare che MEMORY.md sia aggiornato
3. Procedere normalmente

---

## Regole di aggiornamento memoria

3. **MEMORY.md < 200 righe**: ogni entry e una riga con link + riassunto under 150 char
5. **Date assolute**: convertire sempre date relative ("giovedi") in assolute ("2026-07-03")
