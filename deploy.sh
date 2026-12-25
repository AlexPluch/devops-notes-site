#!/usr/bin/env bash
# deploy.sh : publie le site sur GitHub Pages (branche gh-pages de AlexPluch/devops-notes-site).
#
# Usage :
#   bash deploy.sh            simulation (par défaut) : synchro, build, scan, aucun push
#   bash deploy.sh --apply    idem, puis pousse public/ sur la branche gh-pages (force)
#
# Étapes :
#   1. python3 sync.py --apply : copie filtrée et masquée des notes (la-capsule-devops/files/notes) vers content/
#      (s'arrête si une note est bloquée ou contient une image externe)
#   2. npx quartz build : génère public/ (s'arrête si le build échoue)
#   3. scan final de public/ : valeurs de ~/.config/devops-notes-site/sensibles.txt,
#      ID de compte AWS, clés et jetons. Un seul résultat arrête tout.
#   4. (--apply) dépôt git jetable dans le scratch, commit de public/ + .nojekyll,
#      push --force sur gh-pages. L'historique de gh-pages n'est pas gardé : c'est un artefact.
set -euo pipefail

ICI="$(cd "$(dirname "$0")" && pwd)"
DEPOT="https://github.com/AlexPluch/devops-notes-site.git"
SENSIBLES="$HOME/.config/devops-notes-site/sensibles.txt"
APPLY=0
for a in "$@"; do
  case "$a" in
    --apply) APPLY=1 ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "Option inconnue : $a" >&2; exit 2 ;;
  esac
done
cd "$ICI"

echo "== 1. Synchro des notes"
SORTIE="$(python3 -I sync.py --apply)"
echo "$SORTIE" | grep -E '^== |^Copié'
if ! echo "$SORTIE" | grep -q '^== Bloquées (motif sensible) : 0$'; then
  echo "ARRÊT : des notes sont bloquées (python3 sync.py --detail pour voir)." >&2
  exit 1
fi

if ! echo "$SORTIE" | grep -q '^== Images externes .* : 0$'; then
  echo "ARRÊT : des images viennent d'un autre site (python3 sync.py pour la liste)." >&2
  exit 1
fi

echo "== 2. Build"
# Quartz télécharge les polices pendant le build : délai de connexion porté à 5 s par tentative
# (sans IPv6, le délai par défaut de Node peut expirer : « Fonts: fetch failed »).
if ! BUILD="$(NODE_OPTIONS="${NODE_OPTIONS:-} --network-family-autoselection-attempt-timeout=5000" \
    npx quartz build 2>&1)"; then
  tail -n 20 <<< "$BUILD" >&2
  echo "ARRÊT : le build a échoué, public/ est incomplet, rien n'est publié." >&2
  exit 1
fi
grep -E 'Parsed|Emitted' <<< "$BUILD" || true
[[ -f public/index.html ]] || { echo "ARRÊT : public/index.html absent, build raté." >&2; exit 1; }

echo "== 3. Scan final de public/"
ALERTES=0
if [[ -f "$SENSIBLES" ]]; then
  while IFS= read -r v; do
    [[ -z "$v" || "$v" == \#* ]] && continue
    if grep -rqlF -- "$v" public; then
      echo "  valeur personnelle trouvée (${v:0:2}…) dans : $(grep -rlF -- "$v" public | head -3 | tr '\n' ' ')"
      ALERTES=$((ALERTES + 1))
    fi
  done < "$SENSIBLES"
else
  echo "  (attention : $SENSIBLES absent)"
fi
# 12 chiffres isolés hors exemples de la doc AWS, clés AWS, jetons, clés privées
MOTIFS='(^|[^[:alnum:].])[0-9]{12}([^[:alnum:].]|$)|AKIA[0-9A-Z]{16}|glpat-|ghp_|github_pat_|BEGIN [A-Z ]*PRIVATE KEY'
TROUVES="$(grep -rlE --include='*.html' --include='*.json' --include='*.xml' "$MOTIFS" public || true)"
while IFS= read -r f; do
  [[ -z "$f" ]] && continue
  if grep -oE "$MOTIFS" "$f" | grep -vqE '(111111111111|222222222222|123456789012)'; then
    echo "  motif sensible dans : $f"
    ALERTES=$((ALERTES + 1))
  fi
done <<< "$TROUVES"
if (( ALERTES > 0 )); then
  echo "ARRÊT : $ALERTES alerte(s), rien n'est publié." >&2
  exit 1
fi
echo "  aucune alerte ($(find public -type f | wc -l) fichiers, $(du -sh public | cut -f1))"

if (( ! APPLY )); then
  echo
  echo "(simulation : rien n'a été poussé ; relancer avec --apply pour publier sur gh-pages)"
  exit 0
fi

echo "== 4. Publication sur gh-pages"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/devops-notes-pages.XXXXXX")"
# Supprimé à la sortie, même en cas d'erreur ; garde-fou : seulement un dossier créé par ce mktemp
nettoyer() { [[ "$TMP" == */devops-notes-pages.?????? && -d "$TMP" ]] && rm -rf -- "$TMP"; }
trap nettoyer EXIT
cp -a public/. "$TMP/"
touch "$TMP/.nojekyll"   # sinon Jekyll ignore les fichiers en _ (_recap-docker…)
git -C "$TMP" init -q -b gh-pages
git -C "$TMP" add -A
git -C "$TMP" -c user.name="$(git config user.name)" -c user.email="$(git config user.email)" \
  commit -q -m "site: build du $(date '+%Y-%m-%d %H:%M') depuis $(git rev-parse --short HEAD)"
git -C "$TMP" push -q --force "$DEPOT" gh-pages
echo "Publié (dossier temporaire supprimé)."
echo "Site : https://alexpluch.github.io/devops-notes-site/ (1 à 2 minutes de délai)"
