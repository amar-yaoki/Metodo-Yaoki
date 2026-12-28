# BRIEF SESSIONE — Modello per le sessioni di lavoro di Claude

> Metodo Yaoki R04, punto M.12. Regole d'uso: `_docs/metodo/lavoro/SKILL.md` e `_docs/metodo/regia/SKILL.md` Regola 2.
> La Regia copia il blocco «modello» nel messaggio di avvio della sessione di lavoro (o in un file fuori dal repository),
> riempie solo i «da riempire» (punto, criterio, file, prove) e lancia `sh _infra/metodo/lancia.sh _infra/metodo/controlla_brief.py <file>`:
> con codice 3 il brief non parte. Le regole fisse restano in ogni copia: la sessione di lavoro legge solo il brief.
> Stesse sezioni del brief delle IA esterne (`_docs/metodo/collaborazione-ia/BRIEF.md`), così lo stesso controllo vale per tutti.

~~~markdown modello
# BRIEF «da riempire: SIGLA» «da riempire: ID» — per «da riempire: modello, es. claude-sonnet-5-5»

> Scritto da: Regia «da riempire: progetto», «da riempire: gg/mm/aaaa». Approvato dal pilota: «da riempire: gg/mm».
> Leggi tutto il brief prima di cominciare. Vale questo brief più il nucleo `AGENTS.md`: nient'altro da cercare.
> Il tuo lavoro è «provato» solo con le prove sotto; «verificato» lo dichiara solo il pilota.

## ID e criterio
- ID — titolo: «da riempire: es. C.3 — Ricerca dei contatti per nome»
- Criterio (una riga, approvata dal pilota): «da riempire: un comportamento che si osserva»

## Contesto minimo
«da riempire: al massimo 10 righe. Cosa c'è oggi, perché va cambiato, dove sta il codice. Niente storia.»
Connettori: questa sessione non usa documenti, grafici, browser né controllo del computer, salvo «da riempire: quello che serve, oppure "nessuno"» (M.7).

## Pezzi da riusare (obbligatori)
Il codice non si copia (G.43). Usi questi pezzi che esistono già; non ne scrivi un altro che fa la stessa cosa:
- «da riempire: componenti, composable, funzioni o classi per nome e percorso, oppure "nessuno: punto senza codice"»
Se ti serve un pezzo che non c'è o che fa quasi la stessa cosa di uno di questi, ti fermi e lo chiedi alla Regia.

## File ammessi
Puoi creare o modificare **solo** questi file (percorsi esatti dalla radice del repository):
- «da riempire»
- la **tua** riga della lista ACCETTAZIONE (stato, data, prove): nessun'altra riga.

## File vietati
Oltre a ogni file non elencato sopra, non tocchi mai:
- le altre righe della lista, la Rotta, i Piani (`PIANO-*`), `AGENTS.md`, `CLAUDE.md`, i moduli `_docs/metodo/`;
- hook, guardie e CI (`.githooks/`, `.github/`, `_infra/metodo/guardia*`);
- file `.env`, chiavi, password, token: non li apri e non li copi;
- «da riempire: file vietati propri di questo punto, oppure "nessun altro"»

## Comandi ammessi
Puoi eseguire solo:
- `git worktree add .claude/worktrees/<ID> -b claude/<progetto>-<ID> <main>` (poi lavori solo dentro quella cartella; il ramo principale è `main` o `master`: controlla con `git symbolic-ref refs/remotes/origin/HEAD`), `git add <file>` (solo i file ammessi, uno per uno), `git commit`, `git diff`, `git status`;
- «da riempire: comandi dei test del punto, esatti»
- il giro pulito o la suite completa (`sh _infra/metodo/lancia.sh _infra/metodo/suite.py` nel Metodo) **solo con il via della Regia**, una volta, a fine punto.
Mai: push sul ramo principale, unioni, push forzato, deploy, `--no-verify`, comandi che cancellano dati o storia.

## Cosa non fare
- Non fare niente che il brief non chiede: niente ridisegni, refactoring, feature o «miglioramenti» in più.
- Non togliere docblock, commenti, testi tradotti (`$t()`); non cambiare stringhe dell'interfaccia senza IT/EN.
- Non saltare né modificare i controlli automatici (hook, test, CI): se un controllo blocca, correggi il lavoro.
- Non cancellare né sovrascrivere nulla fuori dai file del punto: prima di ogni cancellazione chiedi conferma alla Regia e aspetta la risposta (R.7).
- Non scrivere "completato", "risolto", "100%": scrivi cosa hai fatto e cosa hai provato.
- Non indovinare: se il brief non basta, ti fermi e lo chiedi alla Regia con un messaggio diretto.
- Non avviare altre sessioni; non unire il tuo ramo: lo unisce la Regia.
- «da riempire: divieti propri di questo punto, oppure "nessun altro"»

## Consegna attesa
1. Il ramo `claude/<progetto>-<ID>` con i tuoi commit; ogni commit ha la riga `Punto: <ID>`.
2. La tua riga della lista portata a `provato`, con le prove e la data.
3. Un messaggio diretto alla Regia che comincia con «NOTA PER LA REGIA:» (Regola 9 della Regia): fatto, non fatto, file toccati, comandi con l'esito, domande. Note fuori dal repository.
4. Forma della consegna per questo punto: «da riempire: ramo e commit attesi»

## Prove richieste
1. Prima del codice: un test che riproduce il criterio e **fallisce**: il suo output rosso va nella nota.
2. Dopo il codice lo stesso test passa. Comandi da eseguire e di cui allegare l'output:
   - «da riempire: comandi esatti»
3. A fine punto, con il via della Regia, la suite completa o il giro pulito: il suo rapporto va nella riga (`suite:`, `giro:` o `ci:`, G.34).

## Attribuzione
Ogni prova e ogni commit dicono chi l'ha prodotto: `ia:«da riempire: modello»` nella riga
e la riga `Co-Authored-By` del modello in ogni commit.
~~~
