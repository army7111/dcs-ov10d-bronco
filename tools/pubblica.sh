#!/bin/sh
# Pubblica su GitHub la versione registrata (HEAD) senza i file di tools/non_pubblicare.txt e senza la cronologia locale:
# un commit nuovo sopra origin/main. Non tocca ne' l'indice ne' la cartella di lavoro.
# Uso: sh tools/pubblica.sh "messaggio" [--prova] [--primo] [--riportati SHA]
#   --prova           controlla tutto e non carica
#   --primo           primo commit di una repo nuova e vuota: senza genitore, quindi senza cronologia vecchia
#   --riportati SHA   i commit fatti su GitHub da altri (PR unite), fino a SHA, sono gia' stati riportati a mano nel ramo locale
# L'albero pubblicato e' solo quello locale: una modifica fatta su GitHub e non riportata qui verrebbe annullata. Per questo ci si ferma.
cd "$(git rev-parse --show-toplevel)" || exit 1
msg=; prova=; primo=; riportati=
while [ $# -gt 0 ]; do
  case $1 in
    --prova) prova=1 ;;
    --primo) primo=1 ;;
    --riportati) shift; riportati=$1; [ -n "$riportati" ] || { echo "manca lo SHA dopo --riportati"; exit 1; } ;;
    --*) echo "opzione sconosciuta: $1"; exit 1 ;;
    *) [ -z "$msg" ] || { echo "un messaggio solo, fra virgolette"; exit 1; }; msg=$1 ;;
  esac; shift
done
[ -n "$msg" ] || { echo "manca il messaggio"; exit 1; }
[ -f tools/non_pubblicare.txt ] || { echo "manca tools/non_pubblicare.txt: ce l'ha solo chi pubblica"; exit 1; }
firma="Pubblicato-con: tools/pubblica.sh"       # riga in fondo a ogni commit nostro: cosi' si riconoscono quelli degli altri
vecchi=4846178                                  # ultimo commit nostro di prima della firma
errori=0; errore() { errori=$((errori + 1)); echo "ERRORE: $*"; }

# --- albero da pubblicare: HEAD meno i file dell'elenco
GIT_INDEX_FILE="$(git rev-parse --absolute-git-dir)/index.pubblica"; export GIT_INDEX_FILE
righe="$GIT_INDEX_FILE.righe"; trap 'rm -f "$GIT_INDEX_FILE" "$righe"' EXIT
rm -f "$GIT_INDEX_FILE"
git read-tree HEAD || exit 1
tr -d '\r' < tools/non_pubblicare.txt | grep -v -e '^#' -e '^$' > "$righe"
while read -r p; do git rm -q --cached -- "$p" 2>/dev/null || errore "non_pubblicare.txt, nessun file per la riga: $p"; done < "$righe"
tree=$(git write-tree) || exit 1

# --- controlli: chiavi, email personale, parole e percorsi personali, file oltre il limite di GitHub (100 MB)
if git grep -IlE '(msy_[A-Za-z0-9]{12,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE[ ]KEY)' "$tree" --; then errore "chiavi nei file qui sopra"; fi
mail=$(git config user.email || true)
if [ -n "$mail" ] && git grep -lF "$mail" "$tree" --; then errore "email personale nei file qui sopra"; fi
python -X utf8 tools/parole.py --albero "$tree" || errore "parole o percorsi personali (elenco qui sopra), oppure manca il file delle parole"
big=$(git ls-tree -r -l "$tree" | awk '$4 > 95000000'); [ -z "$big" ] || { echo "$big"; errore "file troppo grandi qui sopra"; }
git ls-tree -r -l "$tree" | awk '{n++; t+=$4} END {printf "%d file, %.0f MB\n", n, t/1e6}'

# --- che cosa c'e' su GitHub adesso
parent=
if remoto=$(git ls-remote origin refs/heads/main); then
  if [ -n "$primo" ]; then
    [ -z "$remoto" ] || errore "--primo vuole una repo vuota, ma su origin c'e' gia' main ($(echo "$remoto" | cut -c1-7)): non si sovrascrive"
  elif [ -z "$remoto" ]; then errore "origin e' vuota: per il primo commit serve --primo"
  elif ! git fetch -q origin main:refs/remotes/origin/main; then errore "git fetch fallito: non so che cosa c'e' su GitHub"
  else
    parent=$(git rev-parse -q --verify refs/remotes/origin/main) || errore "origin/main non si legge"
    ultimo=$(git rev-list -1 --grep="^$firma\$" "$parent")
    [ -n "$ultimo" ] || ultimo=$(git rev-parse -q --verify "$vecchi^{commit}")
    altri=$(git rev-list "$parent" ${ultimo:+"^$ultimo"})
    if [ -n "$altri" ] && [ "$(git rev-parse -q --verify "${riportati:-x}^{commit}")" != "$parent" ]; then
      git log --format='  %h %an: %s' "$parent" ${ultimo:+"^$ultimo"}
      errore "commit fatti su GitHub e non da qui: riportali nel ramo locale (git cherry-pick), poi rilancia con --riportati $(git rev-parse --short "$parent")"
    fi
  fi
else errore "GitHub non risponde: non so che cosa c'e' su origin/main"; fi

if [ $errori -gt 0 ]; then echo "$errori errori: non si pubblica niente"; exit 1; fi
if [ -n "$prova" ]; then echo "prova riuscita: albero $tree, ${parent:+genitore $parent}${primo:+nessun genitore}"; exit 0; fi
if [ -n "$parent" ] && [ "$(git rev-parse "$parent^{tree}")" = "$tree" ]; then echo "gia' pubblicato"; exit 0; fi
# autore con nome e indirizzo noreply dell'account GitHub: quelli veri non diventano pubblici
who=$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"') && [ -n "$who" ] || { echo "ERRORE: gh non dice chi sei, non si carica con l'email vera"; exit 1; }
nome=${who#*+}; nome=${nome%@*}                 # e il nome e' quello dell'account, non quello scritto in git
export GIT_AUTHOR_EMAIL="$who" GIT_COMMITTER_EMAIL="$who" GIT_AUTHOR_NAME="$nome" GIT_COMMITTER_NAME="$nome"
c=$(printf '%s\n\n%s\n' "$msg" "$firma" | git commit-tree "$tree" ${parent:+-p "$parent"}) || exit 1
git -c pack.threads=4 push origin "$c:refs/heads/main" || exit 1
echo "pubblicato $c"
