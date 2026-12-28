---
description: Apre il Piano del progetto in cui sei (Metodo, un tuo prodotto…) e dice in modo Easy cosa serve al pilota
---
Cruscotto del Metodo Yaoki (P.16, N.15). Il Metodo sta in `{{METODO}}`. La logica sta nello script, valido per qualsiasi IA: tu lo lanci, mostri la pagina e riassumi. Senza avviare sessioni:

1. **Lancia lo script** sulla cartella di lavoro: `sh {{METODO}}/_infra/metodo/lancia.sh {{METODO}}/_infra/metodo/myaoki.py <cartella di lavoro>`. Capisce da solo se è il Metodo, un progetto `PJ-<nome>` o un altro repository, guarda lo stato (copie del Metodo, regole G.23, impostazioni N.14), rigenera il Piano (per il Metodo `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista _docs/ACCETTAZIONE-PROGETTO-R01.md`; per un progetto `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py PJ-<nome>`; tutti i progetti insieme: `_infra/piano/gen_piani.py` → `PIANO-DEI-PIANI.html`) e stampa il percorso. Se non c'è una lista ACCETTAZIONE, di' «<nome> non ha ancora un Piano» e proponi di crearla (la lista ACCETTAZIONE è la sola fonte dello stato).
2. **Metodo assente o impostazioni mancanti**: fai al pilota le domande a bottoni (pilota, progetto, metafore, risposte Easy o dettagliate, aree e fasi, manuale, lingua, tetto di spesa, IA economica), poi salva con `myaoki.py <cartella> --imposta chiave=valore …` solo dopo il suo ok. Le impostazioni non allentano mai produzione, «verificato», segreti, dati personali.
3. **Copie indietro**: chiedi «allineo o lascio così». Se allinea: prima `--allinea` (mostra cosa cambierebbe), poi `--allinea --conferma`. Il commit lo fa chi tiene quel repository.
4. **Mostra la pagina** del Piano con SendUserFile, display `render`.
5. **Riassumi in modo Easy** (sigla — titolo, una riga, metafora scritta direttamente se le impostazioni le vogliono, una sola domanda): «Ti serve decidere», «Attendono la tua verifica», fase in corso, costi, leggendoli dal Piano appena generato.

Gli stati non si scrivono a mano e non si ricordano: si leggono dal Piano. Se qualcosa fallisce, dillo e non inventare numeri.
