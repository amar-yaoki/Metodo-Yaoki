# DICHIARATI — Ciò che un progetto dichiara e un controllo verifica

> Metodo Yaoki R04, punti A.11, A.12, A.14 e A.15. Vale con la Regola 3 di `_docs/metodo/lavoro/SKILL.md` e di `_docs/metodo/sicurezza/SKILL.md`.
> Un progetto che non ha una delle tre parti scrive `{"nessuno": "motivo"}`: una parte che manca è rossa.

- Chi vede cosa (A.11): un progetto con ruoli dichiara in `.metodo/dichiarati.json` la tabella rotte per ruolo, generata dal codice con `sh _infra/metodo/lancia.sh _infra/metodo/controlla_dichiarati.py <project> --ruoli --scrivi`; per ogni rotta scrive se porta dati personali, e un test del progetto prova ogni ruolo. Una rotta nuova senza riga è rossa.
- Molti dati (A.12): le pagine che crescono con i dati stanno in `.metodo/dichiarati.json` («crescita») con soglie di tempo e memoria, e un test le prova con almeno 100.000 righe.
- Numeri veri (A.15): i campi dietro le cifre di una pagina stanno in «campi»; prima di `provato` `sh _infra/metodo/lancia.sh _infra/metodo/controlla_dichiarati.py <project> --campi` li conta in produzione in sola lettura. Un campo sempre vuoto è rosso, salvo un motivo scritto in `vuoti_ammessi`.
- Un controllo cieco si ferma (A.14): un hook o un controllo che non riesce a leggere ciò che deve controllare esce rosso e dice cosa non ha letto, mai verde.
