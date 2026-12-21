---
status: active
updated: 2026-12-21
---

# devops-notes-site

Site statique qui met en forme mes notes Obsidian de la formation DevOps (La Capsule) : concepts, synthèses, schémas. La source reste le coffre Obsidian (`~/Documents/Obsidian Vault/Formation La Capsule DevOps`) ; le site ne fait que le lire.

## État (2026-12-21)
- Projet créé avec `nouveau-projet.sh`, Git local (pas de dépôt distant). Premier commit `7f62d6a` le 2026-12-21 (253 fichiers, dont le code de Quartz).
- Quartz **v5.5.0** copié depuis le tag officiel (sans son `.git`, `docs/`, `content/`, `.github/`), `npm i` fait, `npx quartz create --template obsidian --strategy new`.
- `quartz.config.yaml` : titre « Formation DevOps », `locale: fr-FR`, `analytics: null`, plugin Excalidraw désactivé (introuvable sur npm, aucune note Excalidraw), dates = frontmatter puis fichier (pas Git : `content/` n'est pas versionné), pied de page sans liens Discord/GitHub.
- `sync.py` (simulation par défaut, `--apply`, `--detail`). Dernière copie le 2026-12-21 : **71 notes, 19 images**, 0 bloquée, 24 exclues, 2 images bloquées.
  - Masquage dans la copie : valeurs de `~/.config/devops-notes-site/sensibles.txt` → `x.x.x.x` / `<masqué>`, ID de compte AWS → `<compte-aws>` (14 remplacements, dans les 3 notes Hackatweet). Contrôle : aucune valeur personnelle dans `content/`.
  - `exemples-autorises.txt` : mots de passe fictifs des cours (`secret`, etc.).
  - `images-bloquees.txt` : `hackatweet-1-vue-ensemble.png` et `hackatweet-3-un-tweet.png` (IP écrites dans le schéma) ; leurs pages affichent un lien d'image manquant.
  - `reparer_frontmatter` : met entre guillemets un `title:` contenant « : » (cas de `AWS - Storage.md`, YAML invalide).
- Premier aperçu OK (`npx quartz build --serve`, http://localhost:8080) : callouts, tags, explorateur, Mermaid (avec zoom) et les 30 images contrôlées se chargent.
- 94 liens morts, attendus : `[[La Capsule]]` (56, note-hub hors du dossier), journaux, flashcards et quiz exclus, et quelques `[[ :digit: ]]` de Bash.
- Les captures GitLab montrent le nom « Alexandre Pluchot » : sans importance en local, à revoir avant toute publication en ligne.

## Prochaines étapes
1. Corriger le `title:` de `AWS - Storage.md` dans le coffre (guillemets) ; régénérer les schémas Hackatweet 1 et 3 sans IP (`la-capsule-devops/output/hackatweet-schemas/schemas.py`) puis les retirer de `images-bloquees.txt`.
2. Accueil (parcours des 12 modules, page cible de `[[La Capsule]]`) et pages d'index par module.
3. Galerie des schémas ; style.
4. Hébergement éventuel (décision à prendre ; voir la remarque sur les captures).

## Décisions
- **Quartz** comme moteur (2026-12-21) : gère nativement wikilinks, callouts, Mermaid, rétroliens, graphe, recherche. Rejetés : MkDocs Material (plugins pour wikilinks/callouts, pas de graphe), script Python maison (tout le rendu à réécrire).
- **Quartz v5** et non v4 : v5.5.0 est la version courante au 2026-12-21 (config en YAML, plugins npm `@quartz-community/*`).
- **Copie filtrée** et non `symlink` vers le coffre : un lien publierait tout, journaux et données personnelles compris. `content/` est dans `.gitignore` (généré).
- **V1 = Cours/ et Récap/** ; exclus : `00 - Infos & liens`, `Quizz/`, journaux d'exercices.
- Une note avec un motif sensible est **bloquée entière** (pas copiée) ; IP publiques, IDs de ressources et e-mails sont seulement « à vérifier ».
- **Masquer plutôt que bloquer** les notes Hackatweet (2026-12-21, choix d'Alexandre) : la copie remplace les valeurs, la note Obsidian n'est jamais modifiée. Les mots de passe d'exercice des cours sont autorisés par une liste explicite, tout autre mot de passe bloque la note.
- Une image ne peut pas être masquée : liste `images-bloquees.txt`.
- `content/` exclu par `.git/info/exclude` et **non** par `.gitignore` : Quartz ignore tout fichier listé dans `.gitignore` (`gitignore: true` dans `quartz/util/glob.ts`), le site sortait vide.
- Analytics désactivé (Plausible par défaut) : rien n'est envoyé à un tiers.
