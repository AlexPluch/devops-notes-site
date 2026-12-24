# Formation DevOps : mes notes en site

Site statique de mes notes de la formation **DevOps de La Capsule** : concepts, synthèses et schémas, module par module (Linux, Git, Python, réseau, backend, bases de données, Docker, Kubernetes, CI/CD, AWS).

**Site : https://alexpluch.github.io/devops-notes-site/**

## Comment il est fait

- Les notes sont dans un dépôt privé, **pas** dans celui-ci : `sync.py` en copie une sélection dans `content/` (ignoré par Git).
- `sync.py` filtre (cours et synthèses seulement), masque les données personnelles (IP, ID de compte AWS), bloque toute note où il reste un secret, puis génère l'accueil, les pages de module et la galerie des schémas.
- [Quartz v5](https://quartz.jzhao.xyz) transforme le Markdown Obsidian (liens `[[...]]`, callouts, Mermaid) en site.
- `deploy.sh` enchaîne synchro, build et un scan final du site généré, puis pousse `public/` sur la branche `gh-pages`. Simulation par défaut, `--apply` pour publier.

```bash
python3 sync.py            # simulation de la copie
NODE_OPTIONS=--network-family-autoselection-attempt-timeout=5000 npx quartz build --serve   # aperçu sur http://localhost:8080
bash deploy.sh             # simulation de la publication
```

Le README d'origine de Quartz est dans `README.quartz.md`. Licence de Quartz : `LICENSE.txt` (MIT).
