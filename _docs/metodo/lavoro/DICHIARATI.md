# DECLARED — What a project declares and a check verifies

> Metodo Yaoki R04, points A.11, A.12, A.14 and A.15. It goes with Rule 3 of `_docs/metodo/lavoro/SKILL.md` and of `_docs/metodo/sicurezza/SKILL.md`.
> A project without one of the three parts writes `{"nessuno": "motivo"}`: a missing part is red.

- Who sees what (A.11): a project with roles declares in `.metodo/dichiarati.json` the table of the routes per role, generated from the code with `sh _infra/metodo/lancia.sh _infra/metodo/controlla_dichiarati.py <project> --ruoli --scrivi`; for every route it writes whether it carries personal data, and a test of the project tries every role. A new route without a line is red.
- A lot of data (A.12): the pages that grow with the data are in `.metodo/dichiarati.json` («crescita») with limits of time and memory, and a test tries them with at least 100,000 rows.
- Real numbers (A.15): the fields behind the figures of a page are in «campi»; before `provato` `sh _infra/metodo/lancia.sh _infra/metodo/controlla_dichiarati.py <project> --campi` counts them in production, read only. A field that is always empty is red, unless `vuoti_ammessi` gives the reason.
- A blind check stops (A.14): a hook or a check that cannot read what it must check exits red and says what it did not read, never green.
