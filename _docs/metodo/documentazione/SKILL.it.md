---
name: documentazione
description: Manuale, documenti generati, livello 4 .claude/, decisioni (ADR) e loro registro.
---

# DOCUMENTAZIONE — Manuale tecnico, documenti generati, freschezza

> Modulo del Metodo Yaoki. Definito: 06/10/2026 (R02). Autore: Amar Amoretti.
> Principio: **un documento sbagliato è peggio di nessun documento** (ALCOA: Accurate).
> Lezione di un progetto: una memoria che descriveva un "wrapper di deploy" inesistente ha portato a lanciare lo script sbagliato;
> `CLAUDE.md` riportava numeri (head migrazioni, numero test) vecchi di settimane.

---

## Regola 1 — Due tipi di contenuto, due modi di mantenerli

| Tipo | Contenuto | Come si mantiene |
|---|---|---|
| **Generato** | Rotte API, schema DB (tabelle, colonne, relazioni), mappa file e righe, versioni (migrazioni, dipendenze), numero test | **Script nel repo** che lo rigenera dal codice; mai scritto a mano |
| **Scritto a mano** | Il **perché**: decisioni (ADR), architettura, flussi con diagrammi, regole di dominio, guida operativa | Aggiornato quando cambia una decisione o un flusso |

## Regola 2 — Il Manuale tecnico (LaTeX/PDF)

Ogni progetto grande (Livello 4 del Metodo) ha un **Manuale tecnico** per umani e AI:

```
app/docs/manuale/                 ← nel repo: versionato con il codice
├── MANUALE-TECNICO-<SIGLA>.tex   ← documento principale (\input dei capitoli)
├── capitoli/                     ← scritti a mano (il perché)
│   ├── 00-registro.tex           ← registro aggiornamenti + promemoria per fase
│   ├── 01-visione.tex            ← cosa fa il prodotto, perimetro
│   ├── 02-architettura.tex       ← componenti, flusso richiesta, diagrammi
│   ├── 03-flussi.tex             ← flussi chiave (es. sync mail, OAuth, IA)
│   ├── 04-decisioni.tex          ← indice ADR
│   ├── 05-operazioni.tex         ← deploy, smoke check, monitoraggio
│   └── 06-sicurezza.tex          ← isolamento, segreti, backup
└── generati/                     ← prodotti dallo script, MAI modificati a mano
    ├── rotte.tex  database.tex  file.tex  versioni.tex
```

- Sta **nel repo** (non solo sul PC): versionato, attribuibile, recuperabile.
- Il PDF si compila con `pdflatex`; le tabelle lunghe usano `longtable`/`adjustbox` (le tabelle non devono uscire dalla pagina).
- `ai-context/` resta **breve** (< 200 righe per file): è l'indice per le AI e rimanda al manuale.

## Regola 3 — Controllo di freschezza automatico

- La CI rigenera la parte `generati/` e **fallisce se differisce** da quella nel repo: chi cambia rotte, modelli o file deve rigenerare il manuale nello stesso commit.
- Il registro (`00-registro.tex`) riporta data, versione e cosa è cambiato a ogni aggiornamento dei capitoli scritti a mano.

## Regola 4 — Promemoria a fasi (quando aggiornare cosa)

| Evento | Aggiornare |
|---|---|
| Ogni commit che tocca rotte/modelli/file | `generati/` (script) — controllato dalla CI |
| Ogni modifica della lista ACCETTAZIONE | Piano (`_infra/piano/gen_piano.py`) e appendice "Stato dei lavori" del manuale — generati, mai a mano (REGIA, R03) |
| Nuova decisione architetturale | ADR + capitolo 04 |
| Nuovo flusso o flusso cambiato | capitolo 03 (diagramma incluso) |
| Cambio deploy/monitoraggio | capitolo 05 + OPERAZIONI del progetto |
| Cambio isolamento/segreti/backup | capitolo 06 |
| Fine di ogni fase della lista ACCETTAZIONE | registro 00 + verifica che i capitoli toccati siano allineati |
| Ogni mese | rilettura dei capitoli scritti a mano (MANUTENZIONE-PERIODICA) |

## Regola 5 — Memoria delle AI

Niente numeri che cambiano in memoria: `AGENTS.md` §1.

## Regola 6 — Contesto intra-progetto per le IA (livello 4)

> Spostata alla lettera dal vecchio `CLAUDE.md` globale, regola 7 (Metodo Yaoki R04, 12/10/2026).

Per progetti grandi o complessi, creare una cartella `app/.claude/` (o `.claude/` nella root del codice) con docs modulari su architettura, rotte, deploy, logica di dominio.

**Scopo**: far capire il progetto a qualsiasi AI senza esplorare il codice da zero a ogni sessione.

**Struttura standard:**
```
.claude/
├── CLAUDE.md          ← entry point: stack, comandi, regole locali, link a docs formali
├── architecture.md    ← struttura cartelle, modelli, services, flusso request
├── api-routes.md      ← rotte API raggruppate per dominio/ruolo
├── frontend.md        ← pages, stores, components, CSS/temi
├── deploy.md          ← VPS/server, build, cron, env vars, checklist
└── [dominio].md       ← uno per area complessa (games, i18n, payments...)
```

**Principi:**
- Ogni file < 200 righe, focalizzato su un dominio
- Revisioni tracciate con header `<!-- Rev: R01 YYYY-MM-DD -->`
- Non duplicare info derivabile dal codice — mappa relazioni e decisioni architetturali
- Cross-reference ai docs formali LaTeX/PDF (quelli sono per umani, questi per AI)
- Entry point `.claude/CLAUDE.md` linkato dal CLAUDE.md di progetto (Livello 3)
- Aggiornare quando il codice cambia significativamente
- `.claude/skills/` (radice del Metodo e repository di progetto): copie GENERATE dei moduli, mai a mano; si rigenerano con `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi` (senza `--scrivi` controlla: fresca/vecchia/mancante) e si committano nel repository che le contiene

**Quando crearlo:** quando il progetto supera ~20 file di logica o ha 3+ domini distinti.
Primo progetto applicato: un gioco online (luglio 2026).

---

# DECISIONI — Architecture Decision Records (ADR)

> Modulo del Metodo Yaoki. Definito: 06/10/2026 (R02). Autore: Amar Amoretti.
> Principio: **ogni decisione architetturale ha una scheda breve con il perché**, così nessuna AI o persona
> la rimette in discussione per sbaglio, e nessuno la cambia senza saperlo.

---

## Quando scrivere un ADR

Quando una scelta è **costosa da cambiare**: dove stanno i dati, isolamento, stack, integrazioni esterne,
modello di costi, struttura dei moduli, formato dei dati, strategia di deploy.
Non per dettagli di interfaccia (stanno nel dizionario UI e in ACCETTAZIONE).

## Dove e come si chiama

- File: `app/docs/decisioni/ADR-<SIGLA>-<nnn>-<titolo-breve>.md` (nel repo, accanto al manuale).
- Numerazione progressiva, mai riusata. Un ADR **non si cancella**: se cambia idea, si scrive un ADR nuovo che lo **sostituisce** e il vecchio passa a stato «sostituito da» `ADR-…`.

## Formato (massimo una pagina)

```markdown
# ADR-ALFA-001 — Un'installazione separata per cliente

- Stato: approvato | proposto | sostituito da ADR-ALFA-0xx
- Data: 06/10/2026 — Decisore: Amar Amoretti — Redatto da: Claude (Opus 5.5)
- Fonte: VISIONE-CRITICA-ALFA-R02 §9.1

## Contesto
Perché serviva decidere (fatti, vincoli, problemi osservati).

## Decisione
Cosa si fa, in 3–6 punti verificabili.

## Alternative scartate
Ognuna con il motivo in una riga.

## Conseguenze
Cosa diventa più facile, cosa costa, cosa va fatto (con i riferimenti ai punti ACCETTAZIONE).
```

## Regole

- Un ADR approvato vincola tutte le AI: per cambiarlo serve un nuovo ADR approvato dal pilota.
- Le decisioni prese in chat o nei documenti di visione vengono **trascritte in ADR** entro la sessione.
- Il capitolo "Decisioni" del Manuale tecnico è l'indice degli ADR (numero, titolo, stato, data).
