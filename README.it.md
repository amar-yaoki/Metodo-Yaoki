# Metodo Yaoki

<a href="README.md">English</a>

**L'IA scrive. Una macchina controlla le prove. Solo una persona dice «verificato».**

> **v1.0 beta** · gratis, da usare e da modificare, basta citare l'autore, Amar Amoretti · i consigli sono benvenuti: [apri una issue](https://github.com/amar-yaoki/Metodo-Yaoki/issues)<br>
> 七転び八起き — cadi sette volte, rialzati otto.

<a href="#perché-esiste">Perché</a> · <a href="#che-cosa-fa-oggi-v1">Che cosa fa oggi</a> · <a href="#rispetto-ai-modi-più-comuni">Rispetto agli altri modi</a> · <a href="#dove-va-v2">Dove va</a> · <a href="#limiti-detti-chiari">Limiti</a> · <a href="#installare-una-volta-su-un-pc-nuovo">Installare</a>

## Perché esiste
Le IA sono veloci, e dicono «fatto» anche quando non è vero. Chi costruisce software con loro finisce per farsi sempre le stesse domande: è finito davvero? chi l'ha controllato? dove eravamo rimasti ieri?

Il Metodo Yaoki è un modo di lavorare, con gli script che lo fanno rispettare. È nato dagli errori fatti costruendo progetti veri con le IA, per non ripeterli.

## Che cosa fa oggi (v1)
- **Una sola lista dice a che punto è il lavoro.** Niente stati sparsi tra chat, appunti e memorie.
- **«Provato» vuole una prova.** Il lavoro indica un commit o un test: se non esiste, il commit si ferma.
- **«Verificato» lo dice solo una persona.** La regola è scritta per ogni IA, e la firma resta nella lista.
- **I segreti si fermano prima del commit**, quando somigliano a una password o a una chiave.
- **L'IA legge poco.** Un nucleo corto sempre, i 13 moduli solo quando servono.
- **Non sei legato a una sola IA.** Le regole sono testo semplice e i controlli sono hook di Git. Claude Code è la più collegata; le altre lavorano con un brief scritto.
- **Si torna indietro.** Un comando lo toglie da un progetto e rimette i file com'erano.

## Rispetto ai modi più comuni
| | Solo chat | Un file di regole | Strumenti che partono da una specifica | Metodo Yaoki |
|---|---|---|---|---|
| Dove sta lo stato del lavoro | nella conversazione | di solito da nessuna parte | nei documenti della specifica | in una lista sola, in Git |
| Chi dice che è finito | l'IA | l'IA | spesso una persona, passo per passo | la macchina controlla la prova, una persona firma |
| Se l'IA salta una regola | non se ne accorge nessuno | te ne accorgi se rileggi | dipende dallo strumento | le regole controllate fermano il commit |
| Fatica per cominciare | nessuna | pochi minuti | media | **la più alta** |

La tabella descrive come funzionano di solito questi modi: i singoli strumenti possono essere diversi. **Non abbiamo misure** che provino che il Metodo Yaoki dia risultati migliori degli altri. Se lo provi, è il consiglio che ci serve di più.

**Non fa per te se** scrivi uno script usa e getta o un prototipo veloce: chiede più passi all'inizio per avere meno errori dopo.

## Dove va (v2)
Il disegno è il **progetto della v2, non quello che installi oggi**.

<img src="_docs/metodo-v2-stella.svg" alt="Progetto della v2: un nucleo al centro, i servizi intorno, le prove che tornano e un recinto di controlli intorno a tutto" width="900">

| | v1, oggi | v2, in progetto |
|---|---|---|
| Nucleo | corto, caricato sempre | lo stesso, con un tetto di lunghezza |
| Moduli | 13, alcuni ne richiamano altri | servizi che non si chiamano tra loro, tranne la guida d'avvio |
| Script | tutti in una cartella | ognuno appartiene a un solo servizio |
| Controlli | sui commit, sui push su `main` e in CI | più regole controllate da una macchina, e una prova prima di ogni uscita |
| Regole | cresciute a ogni errore | per ognuna che entra, si guarda quale può uscire |

La v2 comincia dopo che qualcuno ha usato davvero la v1: quello che ci dite decide che cosa resta.

## Limiti, detti chiari
- **È una beta di un solo autore.** Nessuno fuori l'ha ancora usato a lungo.
- **Meno della metà delle regole la controlla una macchina.** Le altre dipendono da chi lavora.
- **Un controllo locale si può saltare apposta**, se uno vuole: per questo la CI li ripete.
- **Alcune parole restano in italiano** anche nella versione inglese, per esempio gli stati `provato` e `verificato`. Sono spiegate nelle [sigle](_docs/SIGLE.it.md).
- **I test girano su Windows, Linux e Mac** nella CI. A mano è stato usato solo su Windows.

## Come è fatto (cosa richiama cosa)
Il Metodo Yaoki è un modo di lavorare con le IA in cui lo stato dei lavori sta in **un solo posto**, ogni prova la controlla una macchina e "verificato" lo dice solo una persona. Questo repository contiene le regole, gli script che le fanno rispettare e i documenti dei tuoi progetti. Il **codice** dei progetti sta nei loro repository. **Mai segreti** qui: il pre-commit li blocca.

- `AGENTS.md` è il **nucleo**: lo legge sempre ogni IA, in poche righe, e rimanda ai moduli. `CLAUDE.md` lo importa per Claude Code.
- I **moduli** stanno in `_docs/metodo/<nome>/SKILL.it.md` (regia, lavoro, sessione-memoria, sicurezza…). Le copie che le IA caricano stanno in `.claude/skills/` e si generano, non si scrivono a mano.
- La **lista ACCETTAZIONE** di un progetto (`_docs/ACCETTAZIONE-*.md`, o `PJ-<nome>/docs/internal/…`) è la sola fonte dello stato dei lavori. Il **Piano** è la pagina generata da quella lista.
- Gli **script** stanno in `_infra/metodo/` (guardie e misure) e `_infra/piano/` (il Piano).
- Trovi una **sigla** come G.25? È il numero di una regola: ognuna è spiegata, con esempi, in [SIGLE](_docs/SIGLE.it.md).
- Non è una scorciatoia: il Metodo chiede più passi all'inizio per avere meno errori dopo. L'IA legge sempre solo il nucleo; gli altri moduli li apre quando servono.

## Installare (una volta, su un PC nuovo)
Servono Git, Python 3.10 o più recente, `pytest`, `pytest-xdist`, `pyyaml` e i programmi che misurano il codice, `ruff`, `radon`, `lizard` e `shellcheck` (dentro la cartella del Metodo: `sh _infra/metodo/lancia.sh -m pip install pytest pytest-xdist pyyaml ruff radon lizard shellcheck-py`, così finiscono nel Python che il Metodo usa, anche se sul PC ce n'è più di uno). Se ne manca uno e il progetto ha codice da misurare, «non peggiorare» ferma il commit e dice come installarlo.
I comandi usano `sh`: su Windows lanciali da **Git Bash**; da **PowerShell** `sh` non è nel PATH, scrivi il percorso intero (`& 'C:\Program Files\Git\bin\sh.exe' _infra/metodo/lancia.sh ...`) oppure aggiungi `C:\Program Files\Git\bin` al PATH.
Dove è provato: su **Windows** sì (dove il Metodo è nato); su **Linux** in CI (`ubuntu-latest`; la data dell'ultima prova sta nella CI del repository); su **Mac** nella CI (`macos-latest`); l'autore non l'ha provato a mano.
1. Clona il repository (hai una copia senza clone? vedi sotto) e attiva i controlli: `git config core.hooksPath .githooks` (blocca segreti, prove false e manuale non rigenerato).
2. Genera le copie per le IA: `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi` (moduli) e `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi` (nucleo nei repository dei progetti).
3. Installa i comandi nel tuo utente: `sh _infra/metodo/lancia.sh _infra/metodo/gen_comandi.py --scrivi` (oggi `/myaoki`).
4. Prova che sia tutto a posto: `sh _infra/metodo/lancia.sh -m pytest -q -n auto _infra/metodo/tests _infra/piano/tests`.

### Da una copia, senza clone
Se hai ricevuto la cartella e non c'è ancora un repository Git, al posto del passo 1 lancia questi comandi dentro la cartella, in ordine; poi continua dal passo 2.

```
git init -b main
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/commit-msg .githooks/pre-push   # solo Linux e Mac: su Windows salta questa riga
git add -A
git add --chmod=+x .githooks/pre-commit .githooks/commit-msg .githooks/pre-push
git commit -m "Primo commit del Metodo" -m "Regia: Metodo" -m "Kernel: primo commit della copia"
```

- Il ramo deve chiamarsi `main`: su un altro ramo (per esempio `master`) il commit viene bloccato (G.25).
- Il bit di esecuzione: senza, Linux e Mac ignorano gli hook; un commit fatto su Windows lo perde per chi poi clona.
- `Regia:` e `Kernel:` servono perché il primo commit contiene la lista ACCETTAZIONE e i file del Kernel.

## Dove tenerlo
Scegli tu dove tenere il Metodo. Tre strade, e per ognuna cosa funziona e cosa si perde:
- **GitHub**: è la strada provata. Gli hook dei commit funzionano e la CI (Linux, Windows, Mac) è già pronta in `.github/workflows/`.
- **Un altro servizio Git** (GitLab, Bitbucket, un server tuo): gli hook dei commit funzionano uguale, perché sono Git. La CI non c'è: la imposti tu con il tuo servizio; `rapporto_ci.py` oggi legge solo GitHub, quindi per la prova sul commit usi il giro pulito locale.
- **Nessun Git** (senza Git): la lista ACCETTAZIONE, il Piano e il pannello funzionano. Si perdono le guardie dei commit (segreti, prove false, manuale non rigenerato) e le prove legate ai commit. `myaoki.py` parte lo stesso e te lo dice in una riga; con `--applica` stampa invece la pagella completa, e le righe sugli hook dicono che senza Git non possono essere attivi.

## Usarlo ogni giorno
- **`/myaoki`** (in una sessione di Claude Code, dentro un progetto): apre il Piano di quel progetto e riassume cosa devi decidere e verificare.
- Il Piano si rigenera a mano con `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista _docs/ACCETTAZIONE-PROGETTO-R01.md` (Metodo) o `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py PJ-<nome>` (un progetto).
- Un lavoro alla volta: criterio approvato, test che fallisce, codice, prove. Il dettaglio è in `_docs/metodo/lavoro/SKILL.it.md`.

## Aggiungere un progetto
1. Crea la cartella `PJ-<nome>/` con un `CLAUDE.md` che importa `AGENTS.md`.
2. Crea la sua lista `PJ-<nome>/docs/internal/ACCETTAZIONE-<NOME>-…md` (formato in `_docs/metodo/lavoro/SKILL.it.md`): senza lista un progetto non ha un Piano.
3. Se il progetto ha un suo repository: `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi` ci copia il nucleo.

Tutti i passi, con il controllo finale: `_docs/metodo/nuovo-progetto/SKILL.it.md`.

## Disinstallare
Hai cambiato idea? Il Metodo si toglie da un progetto con un comando, o dal pannello (scheda «Allineamento», «Disinstallare»):
1. `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --disinstalla` mostra cosa toglie e cosa lascia, senza scrivere.
2. `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --disinstalla --conferma` salva una copia di tutto in `~/.metodo-disinstallati/`, poi toglie il Metodo e rimette i file e gli hook di prima. Il commit lo fai tu.
3. Ci ripensi? `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --rimetti` riporta tutto.

Codice, lista ACCETTAZIONE, documenti e storia di Git non si toccano. Se un passo fallisce torna tutto com'era; se ci sono modifiche non committate nei file da togliere si ferma. Le regole del Metodo nella memoria dell'IA le elenca e le toglie solo se lo dici: `--memoria=tutte` o `--memoria=<file,file>`.

Mappa completa dei moduli: `_docs/metodo/struttura/SKILL.it.md`. Storia e archivio: solo nel repository del pilota.

<!-- strati:inizio -->
## Inizio
Per chi lavora da solo con un'IA: in un'ora hai il nucleo, la lista ACCETTAZIONE e le guardie.

- [lavoro](_docs/metodo/lavoro/SKILL.it.md) — Sessione di lavoro su un punto: ciclo del punto, formato della lista ACCETTAZIONE, prove, stati, revisioni.
- [sessione-memoria](_docs/metodo/sessione-memoria/SKILL.it.md) — Apertura, durante e chiusura di una sessione; commit; messaggi tra sessioni; memoria e backup.
- [nuovo-progetto](_docs/metodo/nuovo-progetto/SKILL.it.md) — Si crea un progetto nuovo (o si porta nel Metodo uno che esiste): cartelle, lista ACCETTAZIONE iniziale, hook, KERNEL.md, livello 4 .claude/, copie del nucleo e delle skill.
- [struttura](_docs/metodo/struttura/SKILL.it.md) — Cartelle del workspace e dei progetti, repository documentale, nomi e revisioni dei documenti, archivio, interscambio tra IA.

Il Piano (lo stato dei lavori) si apre con `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista <lista ACCETTAZIONE>`.

## Squadra
Per chi fa lavorare più sessioni o più IA sullo stesso progetto.

- [regia](_docs/metodo/regia/SKILL.it.md) — Sessione di Regia: Supervisore sopra le Regie, una regia per progetto, sessioni di lavoro, Rotta, urgenze, obiettivo 8+, messaggi con LETTO.
- [collaborazione-ia](_docs/metodo/collaborazione-ia/SKILL.it.md) — Si coinvolge un'IA diversa da Claude (DeepSeek, Qwen, GPT, Nemotron, OpenCode…) o un prodotto con più IA: ruoli, brief, consegna, controllo, attribuzione.
- [documentazione](_docs/metodo/documentazione/SKILL.it.md) — Manuale, documenti generati, livello 4 .claude/, decisioni (ADR) e loro registro.

## Avanzato
Per la produzione e il codice: deploy, sicurezza, pagine pubbliche, interfacce, architettura.

- [operazioni](_docs/metodo/operazioni/SKILL.it.md) — Deploy, produzione, controlli dopo il deploy, monitoraggio, incidenti.
- [sicurezza](_docs/metodo/sicurezza/SKILL.it.md) — Segreti, accessi, dati personali, contenuti esterni, regole dei fornitori di IA.
- [seo](_docs/metodo/seo/SKILL.it.md) — Si crea o si cambia una pagina pubblica di un sito (qualsiasi progetto): regole SEO di base e il loro controllo automatico.
- [ux](_docs/metodo/ux/SKILL.it.md) — Si progetta o si cambia un'interfaccia (qualsiasi progetto): sistema grafico e dizionari condivisi, usabilità, leggibilità per tutti, responsive, prove.
- [kernel-fla](_docs/metodo/kernel-fla/SKILL.it.md) — Si progetta o si rivede l'architettura del codice: Kernel (nucleo stabile, moduli indipendenti) e i 5 principi FLA. Vale per qualsiasi progetto e linguaggio.
- [standard-codice](_docs/metodo/standard-codice/SKILL.it.md) — Si scrive codice: regole per linguaggio (PHP/Laravel, Python/FastAPI, Vue) e regole trasversali.

Il Piano dei Piani (tutti i progetti, con i costi) si fa con `sh _infra/metodo/lancia.sh _infra/piano/gen_piani.py`.
<!-- strati:fine -->

## Licenza
Il Metodo è di Amar Amoretti ed è libero e gratuito, con attribuzione obbligatoria: testi CC BY 4.0, script MIT. Vedi `LICENSE`.
