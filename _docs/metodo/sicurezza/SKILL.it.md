---
name: sicurezza
description: Segreti, accessi, dati personali, contenuti esterni, regole dei fornitori di IA.
---

# SICUREZZA — Dati dei clienti, segreti, isolamento, incidenti

> Modulo del Metodo Yaoki. Definito: 06/10/2026 (R02). Autore: Amar Amoretti.
> Principio: **se bucano un cliente, non devono bucare tutti; se bucano il server, devono trovare il meno possibile.**
> Prima applicazione: un prodotto con dati di clienti.

---

## Regola 1 — Isolamento tra clienti

Mai codice speciale per un singolo cliente: `AGENTS.md` §4.

- Nei prodotti multi-cliente ogni cliente ha **dati, database e segreti propri** (installazione separata); un errore di codice o un accesso rubato su un cliente non espone gli altri.
- Il pannello di gestione **gestisce le installazioni senza poter leggere i dati** dei clienti; vede solo stato, versioni, numeri.

## Regola 2 — Segreti

- I segreti (chiavi API, password, token, chiavi di cifratura) stanno **solo** nei file env del server o cifrati nel DB; **mai** nel repo, nei log, nelle risposte API, nei documenti, nella chat con le AI.
- **Un segreto per installazione/cliente**: niente chiave unica che apre tutto. Le chiavi verso servizi a pagamento (es. IA) hanno un **tetto di spesa**.
- Ogni segreto ha **data di rotazione** registrata; si ruota subito se esposto (anche solo incollato in una chat).
- Repository documentale: il `.githooks/pre-commit` (regole in `.githooks/secret-patterns.txt`) blocca i segreti; password e chiavi solo nel **gestore di password**. Perché: il 07/10/2026 sono state trovate e tolte credenziali WordPress da documenti di un progetto.
- Credenziali di terzi salvate (password IMAP, token OAuth) sono **cifrate** e write-only verso il frontend.

## Regola 3 — Accessi

- Accesso al server solo con **chiave SSH**; niente password. Le operazioni di routine non si fanno da root se esiste un utente dedicato.
- **Verifica in due passaggi obbligatoria** per ogni account amministrativo (pannello piattaforma, hosting, Google Cloud, GitHub, registrar).
- Permessi minimi: ogni account/token ha solo i permessi che servono (es. token GitHub fine-grained per repo).
- Ruoli (A.11): `lavoro/DICHIARATI.md`.

## Regola 4 — Server e dipendenze

- Firewall attivo: aperte solo le porte necessarie.
- Aggiornamenti di sicurezza del sistema **automatici**; dipendenze applicative controllate ogni mese (`pip-audit`, `npm audit`, `composer audit`).
- Prodotti con dati di clienti su **server dedicato** quando possibile: un sito vulnerabile sullo stesso server è una porta d'ingresso.

## Regola 5 — Backup

- Backup del DB **prima di ogni deploy** e **giornaliero**, **cifrati**, copiati **su un altro server**.
- Un backup non provato non è un backup: **prova di ripristino** almeno una volta al mese (OPERAZIONI).

## Regola 6 — Contenuti esterni e input

- HTML/testo di provenienza esterna (mail, pagine web, CMS, input utente) è **non fidato**: sanificato prima di salvarlo o mostrarlo; mai `v-html`/`innerHTML` senza sanitizer.
- URL forniti dall'esterno passano dai controlli SSRF; i link verso l'esterno hanno `rel="noopener noreferrer"`.

## Regola 7 — Dati personali e privacy

- Ogni prodotto pubblico ha **informativa privacy e termini** veri (titolare, dove stanno i dati, fornitori, conservazione, diritti).
- Dati fuori UE: **dichiarati** all'utente; trasferimento in UE prima del servizio a pagamento.
- Ogni fornitore che riceve dati (hosting, IA, monitoraggio) è elencato nell'informativa.
- Cancellazione dei dati personali (N.39): a una richiesta si tiene, bloccato e visibile solo all'admin, ciò che serve per obbligo di legge o per una lite; i dati anonimi restano; il resto si cancella. Ogni richiesta va in un registro (chi, quando, cosa cancellato, cosa tenuto e per quale legge). Non è un parere legale: l'elenco esatto lo conferma un legale per ogni prodotto.
- Analisi delle minacce (N.43): prima di accendere una funzione delicata (IA che legge dati esterni, connettori, pagamenti) c'è una pagina con come può essere attaccata e quale punto o test chiude ogni minaccia; con una minaccia senza difesa la funzione non si accende.

## Regola 8 — Incidente di sicurezza

1. **Contenere**: revocare accessi/chiavi coinvolti, isolare l'installazione.
2. **Capire**: cosa è stato esposto, di chi, da quando (log, audit).
3. **Notificare**: se coinvolge dati personali, valutare la notifica al Garante **entro 72 ore** e agli interessati.
4. **Correggere e prevenire**: correzione + controllo automatico nuovo (OPERAZIONI Regola 5).
5. **Registrare** tutto nel registro degli incidenti (ALCOA).

---

## Regola 9 — Regole dei fornitori di IA (Anthropic)

> Aggiunta il 12/10/2026 (Metodo Yaoki R04, punto U.3, decisione del pilota). Serve anche come dichiarazione scritta
> e datata di come lavoriamo, nel caso di contestazioni con Anthropic. Si riverifica a ogni cambio delle regole.

**Fonti controllate il 12/10/2026:**
- Usage Policy: https://www.anthropic.com/legal/aup — revisione pubblicata l'08/10/2026, in vigore dal 12/11/2026.
- Consumer Terms: https://www.anthropic.com/legal/consumer-terms — in vigore dall'08/10/2025.
- Privacy Policy: https://www.anthropic.com/legal/privacy — «Effective September 10, 2026» (letto il 12/10/2026). Fonti secondarie citano una revisione di luglio 2026 su dati dei compiti agentici e verifica d'identità.

**Cosa facciamo (e cosa no):**
1. **Un account per persona.** Le credenziali di Claude non si condividono con nessuno, nemmeno con altre IA. Niente account multipli per aggirare limiti o controlli: oltre il limite si usano i crediti extra ufficiali.
2. **Accesso solo dai prodotti di Anthropic** (app Claude, Claude Code) o con una chiave API. I nostri script (Piano, guardie, controlli) non comandano Claude. Un prodotto che usa Claude (per esempio un assistente dentro il prodotto) passa **solo** da una chiave API commerciale, mai dall'abbonamento personale.
3. **Le risposte di Claude non allenano i pesi di nessun modello**, assistenti dei prodotti compresi: niente fine-tuning, distillazione o raccolta di risposte di Claude per addestrare un'IA, senza un'autorizzazione scritta di Anthropic. Conservarle e usarle come conoscenza (documenti, RAG), con fonte e data, è ammesso (N.41, il pilota 18/11).
   - **Permesso e voluto:** misurare il lavoro (modello, potenza, data, durata, esito, chi ha verificato: P.12) per scegliere modelli e migliorare brief e assistenti dei prodotti; usare nel prodotto il codice e i testi che Claude produce per noi; addestrare o migliorare l'assistente di un prodotto con dati propri (testi scritti da persone, documenti dei clienti con il loro consenso, correzioni umane) e con RAG e prompt migliori.
   - **Cosa salva il Metodo:** solo numeri e nomi (modello, durata, esito, verifica), **mai il testo delle conversazioni** con Claude.
4. **Nessun tracciamento di persone senza consenso.** Nei prodotti (es. timeline dei contatti, aperture delle mail) serve una base legale e un'informativa che lo dice (SICUREZZA Regola 7, scheda privacy A.5).
5. **Rispetto verso il modello:** la frustrazione normale va bene; niente comportamenti abusivi ripetuti e senza scopo (Usage Policy dal 12/11/2026).
6. **Dati dei clienti nelle chat:** solo quanto serve al compito; segreti mai (Regola 2). L'opzione di Anthropic sull'uso delle chat per migliorare i modelli si controlla nelle impostazioni dell'account.

## Checklist prima di aprire un prodotto a clienti paganti
- [ ] Isolamento per cliente attivo e testato
- [ ] Server in UE (o garanzie GDPR per il trasferimento)
- [ ] 2FA su tutti gli account amministrativi
- [ ] Backup cifrati altrove + prova di ripristino
- [ ] Informativa e termini rivisti da un professionista
- [ ] Revisione di sicurezza esterna (per Gmail: valutazione richiesta da Google)
