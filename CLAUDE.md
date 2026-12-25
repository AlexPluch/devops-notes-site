# devops-notes-site

Site Quartz v5 de mes notes de formation DevOps. Suivi : `About.md`.

## Commandes
- `python3 sync.py` : simulation de la copie des notes → `content/` (`--detail` pour les alertes)
- `python3 sync.py --apply` : copie réelle (ne supprime rien)
- `bash deploy.sh` : simulation de publication (synchro, build, scan) ; `--apply` pousse sur `gh-pages`
- `NODE_OPTIONS=--network-family-autoselection-attempt-timeout=5000 npx quartz build --serve` : aperçu local sur http://localhost:8080 (ou `.claude/launch.json`, nom `quartz`) ; sans ce délai, le téléchargement des polices peut échouer

## Règles
- La source est `../la-capsule-devops/files/notes/` (dépôt privé), plus Obsidian. Ne jamais modifier les notes depuis `content/`.
- Toujours lancer `sync.py` en simulation et relire les bloquées avant `--apply`.
- Accueil et `index.md` de module : générés par `sync.py`, ne pas les éditer dans `content/` ; textes dans `modules.txt`.
- Fichiers du filtrage : `exemples-autorises.txt` (mots de passe fictifs publiables), `images-bloquees.txt` (images avec des données perso), `~/.config/devops-notes-site/sensibles.txt` (valeurs masquées, hors dépôt).
- `content/` est ignoré par `.git/info/exclude`, jamais par `.gitignore` (Quartz ne lirait plus rien).
- Adaptations du site (script, sommaire mobile, polices, graphe) : `personnalisation.ts` et `quartz/styles/custom.scss`, jamais dans le cœur de Quartz.
- Aucune image externe dans les notes publiées : `deploy.sh` s'arrête. Les ranger dans `attachments/` (préfixe `cours-` : hors galerie).
- Config du site : `quartz.config.yaml` (ne pas toucher `quartz.config.default.yaml`, il vient de Quartz).

## Interdits
- Jamais de `symlink` de `content/` vers les notes (publierait tout).
- Ne pas versionner `content/` ni `~/.config/devops-notes-site/sensibles.txt`.
- Pas d'analytics ni de service tiers ajouté sans accord.
