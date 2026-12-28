---
name: regia
description: "Sessione di Regia: Supervisore sopra le Regie, una regia per progetto, sessioni di lavoro, Rotta, urgenze, obiettivo 8+, messaggi con LETTO."
---

# REGIA — Una regia per progetto, una fonte di stato, sessioni di lavoro brevi

> Modulo del Metodo Yaoki. Definito: 09/10/2026 (R03). Autore: Amar Amoretti.
> Nato da un caso reale (07–09/10/2026): sessioni avviate a catena, stato in sei documenti che si contraddicevano, nessuno con la vista d'insieme.

---

## Regola 1 — Una sessione di Regia per progetto

- Ogni progetto attivo ha **una** sessione di Regia, permanente. Il suo nome è `<Progetto> — Regia`.
- Una suite intera alla volta per PC, con `una_suite.py` (G.53). Un push su `main` che porta `_infra` o `.githooks`, di qualsiasi Regia, vuole la suite completa verde su quei commit e l'ok del pilota (G.54).
- La Regia **non scrive codice**. Tiene la lista ACCETTAZIONE e il Piano, scrive i brief, controlla le prove, pubblica il Piano.
- Solo la Regia aggiunge punti, cambia l'ordine, apre e chiude sessioni di lavoro.
- Se la Regia si allunga troppo, se ne apre una nuova che riparte **solo dai file** (Regola 6). Nessuno stato vive nella conversazione.

## Regola 2 — Sessioni di lavoro: una per punto, brevi, chiuse alla fine

- Una sessione di lavoro fa **un solo punto** (o un gruppo stretto deciso dalla Regia), così il contesto della Regia resta libero.
- Punti piccoli e vicini della stessa area (N.20, M.9): 2–3 in una sessione, con un brief dal modello `_docs/metodo/lavoro/BRIEF-SESSIONE.md` (M.12), un ramo, un giro o una suite e una nota; ogni punto tiene il suo test che prima fallisce e la sua riga.
- Cestino dei ritocchi (M.19): un ritocco piccolo e non critico ha `cestino` nelle Prove e parte insieme agli altri (un ramo, un giro, un deploy) quando sono 10–20 o con il primo giro grande; ognuno tiene test e riga. Il Piano li conta.
- Token al prodotto (N.45): il consumo del processo (Regia, analisi, censimenti, Metodo) resta sotto il 30% del consumo settimanale, misurato con `get_usage` alla chiusura di ogni sessione; sola lettura, misura, censimento e analisi usano il modello economico, il modello caro solo la Regia e il lavoro di progetto difficile.
- La avvia **solo la Regia, con l'ok del pilota**, in un worktree proprio, mai nella radice condivisa (G.25). Al massimo **una** attiva per area.
- Una sessione senza interfaccia parte senza i connettori che non le servono (documenti, grafici, browser, controllo del computer): scritto nel brief, spenti dove l'app lo permette; il risparmio si misura con il contesto all'avvio (M.7).
- Nella sua riga aggiorna stato, prove e data. Un problema nuovo lo scrive nella nota finale: non lo aggiunge lei alla lista.
- Dopo la verifica del pilota la Regia la **archivia**; con «NON approvato» riparte la stessa sessione, che ha ancora il contesto.

## Regola 3 — Ciclo di vita di un punto

| Passo | Chi | Cosa |
|---|---|---|
| 1 | Pilota | Approva il punto nel Piano (o dice "approvato" alla Regia) |
| 2 | Regia | Scrive il brief: criterio, file, prove richieste, cosa non toccare; con l'ok del pilota avvia la sessione di lavoro |
| 3 | Lavoro | Test che fallisce → correzione → prove → riga aggiornata (stato `provato`, colonna Prove) → nota alla Regia |
| 4 | Regia | Controlla le prove (commit, CI, test), committa la lista, chiede la verifica; rigenera il Piano una volta per gruppo di cambi, non a ogni riga (M.10) |
| 5 | Pilota | Verifica (in produzione quando serve) |
| 6 | Regia | Segna `verificato` con la data, chiude la sessione di lavoro |

## Regola 4 — Una sola fonte di stato

Vedi `AGENTS.md` §1.

## Regola 5 — Corsia Urgenze

- In cima alla lista c'è la sezione **Urgenze**: errori gravi (sicurezza, perdita di dati, produzione ferma) appena trovati, da chiunque.
- La Regia ce li mette subito, con criterio e stato `da approvare`; il pilota decide se passano davanti al resto.
- Un'urgenza segue il ciclo normale (Regola 3).

## Regola 6 — Avvio (o riavvio) di una Regia

1. Leggere `CLAUDE.md`, questo modulo, il `CLAUDE.md` del progetto.
2. Leggere la vista corta della lista (`sh _infra/metodo/lancia.sh _infra/metodo/vista_corta.py <lista>`, N.22; una riga verificata si apre solo se serve), aprire il Piano (`sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella>`) e seguire le impostazioni del progetto in `.metodo/impostazioni.json` (N.14).
3. Elencare le sessioni di lavoro collegate e il loro stato; chiudere quelle verificate.
4. Dire al pilota, in poche righe: urgenze, cosa attende la sua verifica, cosa è in lavorazione, prossimo punto proposto.

## Regola 7 — Obiettivo di qualità: 8+ in ogni area, misurato con durezza

- In cima alla lista c'è la tabella **Obiettivo 8+**: per ogni area il voto di oggi, l'obiettivo (8 o più), i punti che portano a 8 e **come si misura**.
- I voti si danno **solo con misure** (audit delle dipendenze, lint, copertura, header, Lighthouse, conteggi), mai a impressione; misura e data stanno nel documento di critica (`CRITICA-<SIGLA>-Rnn`).
- La Regia **rimisura a ogni cambio di fase** e aggiorna la tabella. Un'area sotto 8 tiene aperti i suoi punti; un'area non si dichiara a 8 finché la misura non lo dice.
- La critica è **dura e franca**: si scrive cosa non va anche quando è scomodo (anche sul processo e sul lavoro delle AI stesse), con il numero che lo prova.
- La Regia risponde agli avvisi del Piano: voti oltre 30 giorni (G.48), area più bassa fuori dalla Rotta (G.50), misure senza `misura_aree.py` (G.51) o ferme (G.52). Un punto non valido nella tabella blocca il commit (G.49).

## Regola 8 — La rotta è scritta, non ricordata

- In cima alla lista, dopo la tabella Obiettivo 8+, c'è la sezione **Rotta**: l'ordine di lavoro deciso dal pilota, a passi numerati.
- La Regia propone sempre il **prossimo punto della Rotta**; si passa davanti solo con un'**urgenza** (Regola 5). La Rotta la cambia solo il pilota, e la Regia la riscrive subito nella lista.
- Ogni fase della Rotta contiene almeno un punto dell'**area con il voto più basso** (misure dell'Obiettivo 8+): la Regia lo propone al pilota quando scrive la fase, senza cambiare la Rotta da sola.
- I punti nuovi trovati durante il lavoro entrano nella loro fase come `da approvare`: **non cambiano la Rotta** finché il pilota non lo decide.
- Quando una regola nuova chiede qualcosa ai progetti (un file, un hook, una copia), la Regia del Metodo la aggiunge al registro `REGOLE` di `_infra/metodo/regole_progetti.py` nello stesso punto: così compare nel Piano dei progetti che non la applicano (G.23).

## Regola 9 — Ogni messaggio ha una conferma di lettura (N.7)

- Le note tra sessione di lavoro e Regia passano **sempre con un messaggio diretto** (SendMessage), anche quelle scritte a metà lavoro: la nota finale arriva troncata, le note in mezzo alla conversazione non arrivano.
- Chi riceve risponde **subito** con un messaggio che comincia con **«LETTO»** e cita in una riga cosa ha ricevuto.
- Poi la Regia **esegue** (riga della lista, Piano) e lo dice al pilota **con la prova**, cioè il commit. Il pilota non deve controllare se le cose sono state segnate.
- Un messaggio che comincia con «LETTO» **non si conferma**: niente giro infinito.
- L'ultimo messaggio di una sessione di lavoro comincia con **«NOTA PER LA REGIA:»**.
- Messaggi al pilota, brief e PR citano un punto come **«ID — titolo breve»** (≤ 6 parole, es. «N.10 — Sigla sempre con titolo», «PR #n — titolo»), mai la sigla da sola (N.10).
- Modo Easy, predefinito: ogni messaggio al pilota è breve e, per ogni punto o decisione, dà nell'ordine «ID — titolo», una spiegazione di una riga, una metafora semplice scritta direttamente, senza etichetta «Metafora:» e la decisione da prendere (una sola domanda alla volta). Il modo dettagliato solo su richiesta del pilota (G.22).
- Controllo: `sh _infra/metodo/lancia.sh _infra/metodo/controlla_letto.py` elenca i messaggi ricevuti senza «LETTO». Vede solo le sessioni Claude di questo PC; le IA esterne consegnano con il canale della fase IA.

## Regola 10 — Supervisore sopra le Regie (N.9)

- Gerarchia: **Supervisore** → una **Regia** per progetto (Regola 1) → **sessioni di lavoro** (Regola 2).
- Il Supervisore si apre **a richiesta** del pilota, per una domanda sull'insieme dei progetti; risposto, si chiude.
- **Legge solo il Piano dei Piani** (`_docs/piano/PIANO-DEI-PIANI.html`, generato da `_infra/piano/gen_piani.py`). Non tiene stati: la fonte resta la lista di ogni progetto (Regola 4).
- Porta le richieste tra progetti **alla Regia giusta**, che le scrive nella sua lista come `da approvare`; una richiesta tra progetti non è mai scritta direttamente nella lista dell'altro.
- Il Supervisore **non scrive nelle liste**, **non apre sessioni** e non scrive brief.
- **Niente fork** (copie del contesto di un'altra sessione): sotto la Regia solo sessioni di lavoro pulite, con un brief.
- **Nomi fissi** delle sessioni: «Supervisore», «<Progetto> — Regia», «<Progetto> — <ID>» (es. «Prodotto — C.3», «Metodo — N.9»).

## Regola 11 — Il codice non si copia (G.43, «AI-Slop prevention»)

- Una copia tra due moduli è il segnale che manca un pezzo nel Kernel: il Kernel dice cosa esiste una volta sola, la guardia lo fa rispettare.
- Tre tipi di copia: letterale, quasi uguale (nomi cambiati), ragionata (la stessa cosa scritta in due modi). I primi due li blocca la macchina (`_infra/metodo/non_copiare.py`, regole del progetto in `.metodo/copie.json`); il terzo no.
- Censimento delle copie ragionate: prima del primo blocco su un modulo, una sessione di sola lettura elenca le cose che il modulo fa in più di un modo (dove, quante volte, quale pezzo resta); le copie diventano punti `da approvare` per il Kernel, non lavoro del blocco.
- Ogni brief ha la sezione «Pezzi da riusare (obbligatori)»: i pezzi esistenti per nome e percorso, presi dal Kernel e dal censimento. Se la sessione ne vuole uno nuovo che somiglia a uno elencato, si ferma e chiede.
- Le unificazioni si fanno in due passi: prima si tolgono le copie senza cambi visibili, con i test esistenti verdi e non modificati; poi le modifiche visibili, ognuna approvata dal pilota.
- Una copia nuova si ammette solo con la riga «Copia ammessa: motivo» scritta dal pilota nel commit.
