# Metodo Yaoki R04, R.5: le frasi degli hook git, prese da stile/testi.json (chiavi `script.hooks.*`) nella lingua della radice.
# Senza Python: gli hook devono parlare anche quando manca. Lingua come `originali.lingua_scelta`: italiano nel banco di lavoro;
# nella copia pubblica (c'è AGENTS.it.md) la voce `lingua` di .metodo/impostazioni.json, altrimenti inglese.
# Si usa con `. frasi.sh`, dopo TOP=<radice>. Senza dizionario o senza la voce si stampa la chiave con i suoi dati.

# Letta una volta sola e senza programmi esterni: ogni processo in più rallenta tutti i commit.
LINGUA=it
if [ -f "$TOP/AGENTS.it.md" ]; then
  impostazioni=""; [ -f "$TOP/.metodo/impostazioni.json" ] && impostazioni="$(<"$TOP/.metodo/impostazioni.json")"
  [[ "$impostazioni" =~ \"lingua\"[[:space:]]*:[[:space:]]*\"it\" ]] || LINGUA=en
fi

# frase <nome della chiave> [campo=valore …]: la frase, con i {campi} riempiti.
frase() {
  LC_ALL=C awk '
    BEGIN {
      file = ARGV[1]; key = "script.hooks." ARGV[2]; lang = ARGV[3]; text = ""; found = 0; data = ""
      for (i = 4; i < ARGC; i++) { p = index(ARGV[i], "="); name[i] = "{" substr(ARGV[i], 1, p - 1) "}"; value[i] = substr(ARGV[i], p + 1); data = data " " ARGV[i] }
      while ((getline line < file) > 0) {
        if (index(line, "  \"" key "\": {") == 1) { found = 1; continue }
        if (found && index(line, "    \"" lang "\": \"") == 1) {
          text = substr(line, length("    \"" lang "\": \"") + 1); sub(/",?\r?$/, "", text); break
        }
        if (found && index(line, "  }") == 1) break
      }
      if (text == "") { print key data; exit }
      out = ""
      while (text != "") {
        c = substr(text, 1, 1); n = 1
        if (c == "\\") { c = substr(text, 2, 1); n = 2; if (c == "n") c = "\n" }
        else if (c == "{") for (i = 4; i < ARGC; i++) if (index(text, name[i]) == 1) { c = value[i]; n = length(name[i]); break }
        out = out c; text = substr(text, n + 1)
      }
      print out
    }' "$TOP/_infra/metodo/stile/testi.json" "$1" "$LINGUA" "${@:2}"
}

# guasto <ID> <chiave di ciò che non ha funzionato> <codice> [commit|push]: riga nel registro e avviso; il lavoro passa.
guasto() {
  what="$(frase "$2")"
  mkdir -p "$TOP/_infra/metodo/log"
  printf '%s\tguasto\t%s\t%s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" "$(frase log what="$what" code="$3")" >> "$TOP/_infra/metodo/log/guardia.log"
  frase "broken_${4:-commit}" what="$what" code="$3" >&2
}
