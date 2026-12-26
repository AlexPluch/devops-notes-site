---
status: active
updated: 2026-12-25
---

# devops-notes-site

Site statique qui met en forme mes notes de la formation DevOps (La Capsule) : concepts, synthèses, schémas. La source est `~/projets/la-capsule-devops/files/notes` depuis le 2026-12-24 (avant : le coffre Obsidian ; « coffre » plus bas désigne maintenant ce dossier) ; le site ne fait que le lire.

## État (2026-12-25)
Site passé au crible (`/impeccable` : design 24/40, technique 12/20), puis corrigé et **publié le 2026-12-25**. Build : 1000 fichiers, 479 pages comme avant, scan sans alerte.
- **Images** : les 53 images de cours chargées depuis `googleusercontent.com` (07 et 08) sont rapatriées dans `la-capsule-devops/files/notes/<module>/Cours/attachments/cours-*`, avec un texte alternatif. Couleur de texte fixée dans le schéma « Le cycle DevOps complet » (illisible en sombre).
- **`sync.py`** : titre « # » en double retiré, durée de lecture à côté de chaque note (à 1 min près de celle de Quartz), description des pages générées, texte alternatif des images, images externes signalées (`deploy.sh` s'arrête s'il en reste).
- **`personnalisation.ts`** (branché dans `quartz.ts`) : sommaire repliable sur mobile et tablette, liens vers les notes non publiées en texte simple (49), dossiers et menu utilisables au clavier, lien « Aller au contenu », modules sur la page 404, polices WOFF2, d3 et pixi servis depuis `quartz/static/vendor/`.
- **Styles et configuration** : contrastes d'au moins 4,5:1 (mesurés sur 4 pages, en clair et/ou en sombre), encadré Properties masqué, tags en bas de page, section en cours visible dans le sommaire, « réduire les animations » respecté.
- Non testé : lecteur d'écran, vrai téléphone, autre navigateur que celui de l'application.

## État (2026-12-23)
- **Schémas Hackatweet 1 et 3 régénérés sans IP** (« IP fixe », `http://IP-de-la-prod:3000`) dans `la-capsule-devops/output/hackatweet-schemas/` et dans le coffre ; retirés de `images-bloquees.txt`. Originaux dans `~/projets/archives/devops-notes-site/2026-12-23/` (`schemas/` et `coffre/`).
- **21 vidéos francophones ajoutées** dans `liens-videos.txt` : les 11 modules en ont maintenant. Choisies sur leur fiche (sujet, chapitres, date, langue, audience), pas visionnées. Écartées : traductions automatiques, contenus promotionnels, tutoriels propres à un outil hors programme.
- Build en simulation : 933 fichiers, 21 images, scan sans alerte. Publié le 2026-12-23. devops-drill lit aussi `liens-videos.txt` : déjà à jour (sa publication du 2026-12-23 à 12h37 contient les 46 vidéos de ses modules).
- **13 vidéos des chaînes suivies ajoutées** (abonnements relevés dans le navigateur intégré) : cocadmin, Cookie connecté, Hafnium, khgcode, devops REX ; 04, 07, 08, 10 et 11. Publiées le 2026-12-23. À explorer si besoin : la série Kubernetes de khgcode (35 épisodes), les scripts Bash de Christophe Casalegno.
- **Mermaid est déjà hébergé avec le site** (vérifié en ligne) : le plugin utilise Pele, servi depuis `static/plugins/`, le CDN ne sert qu'en secours. Tiers restants : d3 et pixi (jsDelivr) dans le script du graphe.
- **KaTeX désactivé** (plugin `latex`, `quartz.config.yaml`) : 932 fichiers au lieu de 933, texte des 479 pages inchangé. Publié le 2026-12-23.
- Coffre corrigé : `title:` de `AWS - Storage.md` mis entre guillemets, `Le cycle DevoOps.md` renommé en `Le cycle DevOps.md` (le lien depuis `Matériel informatique` fonctionne). Originaux et ancienne copie de `content/` dans `~/projets/archives/devops-notes-site/2026-12-23/`.
- Copie locale et build à jour (931 fichiers, scan sans alerte, 37 liens morts). **Publié le 2026-12-23** et vérifié en ligne (pages corrigées, lien, polices en 200) ; la page « Le cycle DevOps » a changé d'adresse (ancienne en 404). Suppression du dossier temporaire par `deploy.sh` confirmée.
- **Build en échec deux fois** : `Failed to emit from plugin Fonts: fetch failed` (polices téléchargées au build). Réussi avec `NODE_OPTIONS="--network-family-autoselection-attempt-timeout=5000"`. Cause probable : délai de connexion de Node trop court pendant le build, sur une machine sans IPv6.
- `deploy.sh` corrigé : il s'arrête si le build échoue (avant, l'erreur était ignorée et un site incomplet aurait pu être publié) et porte le délai de connexion à 5 s. Testé en simulation : échec provoqué → code 1, build réel → 931 fichiers.

## État (2026-12-22)
- Site republié le 2026-12-22 avec les **vidéos « Pour aller plus loin »** (`liens-videos.txt`, 17 liens sur 5 modules) et « Pour pratiquer » sur l'accueil ; vérifié en ligne (page 07 · Docker : 3 liens, accueil : 2).
- `deploy.sh` supprime désormais son dossier temporaire (commit `ed2f023`) ; à confirmer à la prochaine publication (« Publié (dossier temporaire supprimé). »).
- Tout est commité et poussé (`master` = `origin/master`).

## État (2026-12-21)
- **En ligne depuis le 2026-12-21 : https://alexpluch.github.io/devops-notes-site/** (dépôt public `AlexPluch/devops-notes-site`, branche `master` = code sans les notes, `gh-pages` = site généré, Pages activé automatiquement au premier push de `gh-pages`, HTTPS forcé). Vérifié en ligne : pages clés en 200, polices auto-hébergées, Mermaid rendu, 16 images de la galerie chargées, aucune valeur personnelle dans `static/contentIndex.json`.
- Mettre à jour le site : `bash deploy.sh` (simulation), puis `bash deploy.sh --apply`.
- Projet créé avec `nouveau-projet.sh`. La branche s'appelle `master` (défaut de `git init` ici), pas `main`. Premier commit `7f62d6a` le 2026-12-21 (253 fichiers, dont le code de Quartz).
- Quartz **v5.5.0** copié depuis le tag officiel (sans son `.git`, `docs/`, `content/`, `.github/`), `npm i` fait, `npx quartz create --template obsidian --strategy new`.
- `quartz.config.yaml` : titre « Formation DevOps », `locale: fr-FR`, `analytics: null`, plugin Excalidraw désactivé (introuvable sur npm, aucune note Excalidraw), dates = frontmatter puis fichier (pas Git : `content/` n'est pas versionné), pied de page sans liens Discord/GitHub.
- `sync.py` (simulation par défaut, `--apply`, `--detail`). Dernière copie le 2026-12-21 : **71 notes, 19 images**, 0 bloquée, 24 exclues, 2 images bloquées.
  - Masquage dans la copie : valeurs de `~/.config/devops-notes-site/sensibles.txt` → `x.x.x.x` / `<masqué>`, ID de compte AWS → `<compte-aws>` (14 remplacements, dans les 3 notes Hackatweet). Contrôle : aucune valeur personnelle dans `content/`.
  - `exemples-autorises.txt` : mots de passe fictifs des cours (`secret`, etc.).
  - `images-bloquees.txt` : `hackatweet-1-vue-ensemble.png` et `hackatweet-3-un-tweet.png` (IP écrites dans le schéma) ; leurs pages affichent un lien d'image manquant.
  - `reparer_frontmatter` : met entre guillemets un `title:` contenant « : » (cas de `AWS - Storage.md`, YAML invalide).
- **Accueil et index de module (2026-12-21)**, générés par `sync.py` à chaque copie (12 pages) :
  - `content/index.md` : titre « Formation DevOps », alias `La Capsule` (les 56 liens `[[La Capsule]]` mènent à l'accueil ; la note du coffre est vide), tableau du parcours (n°, module, description de `modules.txt`, lien « Synthèse », nombre de notes).
  - `content/<module>/index.md` : « En une phrase » repris de la synthèse (sinon la description de `modules.txt`), puis synthèses, cours, autres fiches ; Quartz ajoute la liste des sous-dossiers.
  - Synthèse principale : 3e colonne de `modules.txt` si présente (01 → `Fiche révision QCM`), sinon la note `Récap/_*` au nom le plus court.
  - Cours triés par ordre chronologique : `date:` du frontmatter, sinon date de création du fichier (`stat %W`). Les 13 cours sans date ont reçu une ligne `date:` avec l'heure le 2026-12-24, car une copie ou un clone perd la date de création.
  - Vérifié dans le navigateur : les 22 liens du tableau répondent 200, `[[La Capsule]]` → `/`.
- **Galerie des schémas (2026-12-21)**, `content/Galerie des schémas.md`, générée par `sync.py` : 81 schémas (65 Mermaid + 16 images), une section par module, un titre par schéma (titre de la section d'origine) et un lien « Source » vers `note#section`. Captures d'écran écartées, images bloquées écartées, doublons affichés une fois. Lien depuis l'accueil, alias `Schémas`. Vérifié : 65 diagrammes rendus sans erreur, 16 images chargées, 81 liens source en 200.
- **Style « doc technique » (2026-12-21, choix d'Alexandre)** :
  - `quartz.config.yaml` : Inter (titres et texte) + JetBrains Mono (code), accent bleu `#2563eb` en clair / `#60a5fa` en sombre (fond bleu nuit `#0f172a`), thème `@quartz-themes/core` (Obsidian, violet) désactivé.
  - Polices **auto-hébergées** (`fonts.fontOrigin: selfHosted`, `cdnCaching: false`) : téléchargées au build, servies depuis `static/fonts/`, aucun appel à Google pendant la visite (vérifié : 0 lien googleapis).
  - `quartz/styles/custom.scss` : tableaux compacts (en-tête teinté, lignes alternées), explorateur allégé, titres h2 soulignés, code en ligne sur fond discret, Mermaid centré, encadré Properties masqué sur l'accueil ; mobile : titre du site sans coupure dans le mot, tableau d'accueil réduit à n°, module et synthèse.
  - Vérifié en clair, en sombre et en mobile 375 px (pas de débordement horizontal).
- **Hébergement préparé (2026-12-21)** : `deploy.sh` (simulation par défaut) = `sync.py --apply` (arrêt si une note est bloquée) → `npx quartz build` → scan final de `public/` (valeurs perso, ID AWS, clés, jetons ; arrêt au moindre résultat) → avec `--apply`, push forcé de `public/` + `.nojekyll` sur la branche `gh-pages`. Simulation du jour : 931 fichiers, 21 Mo, aucune alerte. `baseUrl: alexpluch.github.io/devops-notes-site`. README propre au projet (celui de Quartz → `README.quartz.md`). Historique Git vérifié : aucune valeur personnelle.
- Pied de page : liens retirés (`links: {}`), Quartz affiche déjà « Créé avec Quartz ».
- Premier aperçu OK (`npx quartz build --serve`, http://localhost:8080) : callouts, tags, explorateur, Mermaid (avec zoom) et les 30 images contrôlées se chargent.
- 38 liens morts (94 avant l'accueil), attendus : journaux, flashcards et quiz exclus, quelques `[[ :digit: ]]` de Bash. Un vrai : `[[Le cycle DevOps]]` alors que le fichier du coffre s'appelle `Le cycle DevoOps.md` (faute de frappe).
- Les captures GitLab montrent le nom « Alexandre Pluchot » : sans importance en local, à revoir avant toute publication en ligne.

## Prochaines étapes
- Fiche CI-CD (`Récap/Fiche CI-CD.md`, 9 min) : rédigée et publiée le 2026-12-25.
- Fiche Kubernetes (`Récap/Fiche Kubernetes.md`, 9 min, Helm compris) : rédigée et publiée le 2026-12-25.
- Fiche Docker (`Récap/Fiche Docker.md`, 8 min, Compose compris) : rédigée et publiée le 2026-12-26.
- Fiche AWS (`Récap/Fiche AWS.md`, 8 min) : rédigée et publiée le 2026-12-26.
- Fiche Réseau (`Récap/Fiche Réseau.md`, 9 min) : rédigée et publiée le 2026-12-26.
- Fiche Git (`Récap/Fiche Git.md`, 8 min) : rédigée et publiée le 2026-12-26.
- Fiches Terminal, Python, Backend, Bases de données et Gestion de projet (7 à 8 min chacune) : rédigées et publiées le 2026-12-26. **Les 11 modules ont leur fiche** (même modèle : 9 ou 10 parties, 10 questions repliées).
- Notes corrigées et republiées le 2026-12-26 : guide Git (`git reset --hard <ID>` après `git reflog`, définition d'une branche), synthèse Kubernetes (rolling update réglé par `maxSurge` et `maxUnavailable`, rôle de la `readinessProbe`). Les deux flashcards Git correspondantes sont corrigées dans `devops-drill` : le site ne contient pas les `Quizz/`.

## Idée pour la suite (2026-12-21) : réalisée, voir le projet `devops-drill`
Après le site : une petite app d'apprentissage DevOps aux mécaniques type Duolingo (leçons courtes, série de jours, répétition espacée, progression par module), nourrie par les quiz et flashcards du coffre (`Quizz/`, exclus du site pour l'instant). Projet à part, à cadrer (plan + choix techniques) quand le site sera fini. App originale, pas une copie de Duolingo (ni nom, ni visuel, ni mascotte).

## Décisions
- **Fiches courtes « Récap/Fiche <module>.md »** (2026-12-25) : `sync.py` les place en tête de la page du module, sous « Réviser en 10 minutes ». Elles ne reprennent que les notes, renvoient aux sections de la synthèse et finissent par des questions (encadrés `[!question]-`, titre « Question N : » car « N. » serait lu comme une liste).
- **`personnalisation.ts` plutôt que modifier Quartz ou ses plugins** (2026-12-25) : une mise à jour écraserait les changements. Si le plugin `graph` change de version de d3 ou pixi, le build affiche un avertissement : remplacer alors les fichiers de `quartz/static/vendor/` et les adresses dans `personnalisation.ts`.
- **Images de cours nommées `cours-*`** (2026-12-25) : exclues de la galerie des schémas (surtout des pictogrammes).
- **Aperçu local réparé** (2026-12-24) : même délai de connexion de 5 s que `deploy.sh` (`NODE_OPTIONS`) dans `.claude/launch.json`, pour le téléchargement des polices. Le plantage `EMFILE` venait de la limite inotify du poste, passée à 1024 (voir `poste-thinkpad/About.md`).
- **Plugin `latex` désactivé** (2026-12-23) : il chargeait KaTeX depuis jsDelivr sur chaque page alors qu'aucune note n'a de formule. À remettre sur `enabled: true` si une note en contient un jour.
- **`deploy.sh` s'arrête si `quartz build` échoue** (2026-12-23) : vérifier `public/index.html` ne suffit pas, ce fichier est écrit avant l'étape des polices. Délai réglé par `NODE_OPTIONS` dans le script seulement ; pas de modification du code de Quartz (écrasée à la prochaine mise à jour).
- **`deploy.sh` supprime son dossier temporaire** (2026-12-22) : `trap nettoyer EXIT`, avec un garde-fou qui ne supprime qu'un dossier `*/devops-notes-pages.??????` (même correction que devops-drill). Auparavant le dossier restait dans `/tmp`.
- **Vidéos « Pour aller plus loin »** (2026-12-22) : `liens-videos.txt` (module | titre | URL), lu par `sync.py` (section en bas de chaque page de module, « Pour pratiquer » en bas de l'accueil) **et par devops-drill/extraire.py**. Seulement titres et liens YouTube : le contenu des vidéos (Stéphane Robert) reste privé dans le coffre (droits d'auteur). Premier lot : 17 liens sur 5 modules + 2 sur l'accueil. Un module inconnu dans le fichier est signalé par `sync.py`.
- **Quartz** comme moteur (2026-12-21) : gère nativement wikilinks, callouts, Mermaid, rétroliens, graphe, recherche. Rejetés : MkDocs Material (plugins pour wikilinks/callouts, pas de graphe), script Python maison (tout le rendu à réécrire).
- **Quartz v5** et non v4 : v5.5.0 est la version courante au 2026-12-21 (config en YAML, plugins npm `@quartz-community/*`).
- **Copie filtrée** et non `symlink` vers le coffre : un lien publierait tout, journaux et données personnelles compris. `content/` est dans `.gitignore` (généré).
- **V1 = Cours/ et Récap/** ; exclus : `00 - Infos & liens`, `Quizz/`, journaux d'exercices.
- Une note avec un motif sensible est **bloquée entière** (pas copiée) ; IP publiques, IDs de ressources et e-mails sont seulement « à vérifier ».
- **Masquer plutôt que bloquer** les notes Hackatweet (2026-12-21, choix d'Alexandre) : la copie remplace les valeurs, la note Obsidian n'est jamais modifiée. Les mots de passe d'exercice des cours sont autorisés par une liste explicite, tout autre mot de passe bloque la note.
- Une image ne peut pas être masquée : liste `images-bloquees.txt`.
- `content/` exclu par `.git/info/exclude` et **non** par `.gitignore` : Quartz ignore tout fichier listé dans `.gitignore` (`gitignore: true` dans `quartz/util/glob.ts`), le site sortait vide.
- **Accueil et index générés** par `sync.py` (2026-12-21) et non écrits à la main : ils suivent les notes à chaque copie. Le texte éditable est dans `modules.txt`. Rejeté : remplir la note `La Capsule` du coffre (elle serait à tenir à jour à la main).
- Ordre des cours = **chronologique**, l'ordre du programme ; rejeté : l'ordre alphabétique (« Docker Compose » avant « Docker »).
- Galerie = **une seule page** avec sommaire à droite (81 schémas, rendu fluide) ; rejeté : une galerie par module (pages plus courtes, mais on perd la vue d'ensemble).
- Style « doc technique » ; rejetés : « Terminal » (sombre, titres en mono : plus geek mais moins reposant à lire longtemps) et garder le thème Obsidian violet.
- **GitHub Pages public** sur AlexPluch (2026-12-21, choix d'Alexandre) : vitrine de la formation, même méthode que `lorcana-site`. Rejetés : AWS S3 + CloudFront (plus de pièces à gérer et à nettoyer), rester en local (pas consultable ailleurs). Le compte gratuit ne publie Pages que depuis un dépôt public.
- Nom « Alexandre Pluchot » **gardé** sur les captures GitLab (choix d'Alexandre : c'est sa vitrine).
- `gh-pages` = artefact poussé en force à chaque publication (pas d'historique) ; `main` = le code, sans les notes.
- Analytics désactivé (Plausible par défaut) : rien n'est envoyé à un tiers.
