---
description: Opens the Plan of the project you are in (Metodo, one of your products…) and says in Easy mode what the pilot needs to do
---
Dashboard of the Metodo Yaoki (P.16, N.15). The Metodo is in `{{METODO}}`. The logic is in the script, valid for any AI: you run it, show the page and summarise. Without starting sessions:

1. **Run the script** on the working folder: `sh {{METODO}}/_infra/metodo/lancia.sh {{METODO}}/_infra/metodo/myaoki.py <working folder>`. It understands by itself whether it is the Metodo, a `PJ-<name>` project or another repository, looks at the state (copies of the Metodo, rules G.23, settings N.14), regenerates the Plan (for the Metodo `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista _docs/ACCETTAZIONE-PROGETTO-R01.md`; for a project `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py PJ-<name>`; all projects together: `_infra/piano/gen_piani.py` → `PIANO-DEI-PIANI.html`) and prints the path. If there is no ACCEPTANCE list, say «<name> has no Plan yet» and propose to create it (the ACCEPTANCE list is the only source of the state).
2. **Metodo missing or settings missing**: ask the pilot the button questions (pilot, project, metaphors, Easy or detailed answers, areas and phases, manual, language, spending cap, economical AI), then save with `myaoki.py <folder> --imposta key=value …` only after their ok. The settings never loosen production, «verified», secrets, personal data.
3. **Copies behind**: ask «shall I align or leave it». If align: first `--allinea` (it shows what would change), then `--allinea --conferma`. The commit is made by whoever holds that repository.
4. **Show the page** of the Plan with SendUserFile, display `render`.
5. **Summarise in Easy mode** (code — title, one line, metaphor written directly if the settings want them, one question only): «You need to decide», «Waiting for your verification», current phase, costs, reading them from the Plan just generated.

The states are not written by hand and not remembered: they are read from the Plan. If something fails, say so and do not invent numbers.
