#!/usr/bin/env python3
"""sync.py : copie les notes publiables de la-capsule-devops/files/notes vers content/ (Quartz).

Usage :
  python3 sync.py            simulation (par défaut) : liste ce qui serait copié, exclu, bloqué
  python3 sync.py --apply    copie réellement dans content/
  python3 sync.py --detail   affiche aussi chaque alerte (fichier:ligne, extrait masqué)

Règles :
  - Publiés : les dossiers Cours/ et Récap/ de chaque module « NN - Nom ».
  - Exclus : « 00 - Infos & liens », les Quizz/, les journaux d'exercices.
  - Masqués dans la copie (la note d'origine n'est jamais modifiée) : les valeurs personnelles
    de ~/.config/devops-notes-site/sensibles.txt (→ x.x.x.x ou <masqué>) et les ID de
    compte AWS (→ <compte-aws>).
  - Bloqués : les notes où il reste un motif sensible après masquage (clé, jeton, mot de
    passe en clair absent de exemples-autorises.txt).
  - « À vérifier » : IP publiques, IDs de ressources AWS, e-mails ; la note est copiée,
    mais le rapport les liste pour relecture.
  - Les images intégrées (![[x.png]]) des notes copiées sont copiées aussi, sauf celles de
    images-bloquees.txt (une image ne peut pas être masquée : IP écrite dans un schéma…).
  - Pages générées : content/index.md (accueil, alias « La Capsule ») et un index.md par
    module (résumé « En une phrase » de sa synthèse, puis par où commencer), et
    « Galerie des schémas.md » (blocs Mermaid et images des notes, hors captures d'écran).
    Descriptions de l'accueil : modules.txt.
  - Mis en forme dans la copie : le titre « # » en double de celui affiché par Quartz est
    retiré, et une image sans texte alternatif reçoit le titre de sa section.
  - Images externes (![](https://…)) : signalées, car elles échappent aux contrôles et
    transmettent l'adresse IP du lecteur à un tiers.
  - Rien n'est supprimé dans content/ : les fichiers en trop sont seulement signalés.
"""
import argparse
import ipaddress
import os
import re
import shutil
import subprocess
from datetime import datetime
import sys
from pathlib import Path

SOURCE = Path(os.environ.get(
    "NOTES_SOURCE",
    Path(__file__).resolve().parent.parent / "la-capsule-devops/files/notes"))
DEST = Path(__file__).resolve().parent / "content"
SENSIBLES = Path.home() / ".config/devops-notes-site/sensibles.txt"
EXEMPLES = Path(__file__).resolve().parent / "exemples-autorises.txt"
IMAGES_BLOQUEES = Path(__file__).resolve().parent / "images-bloquees.txt"

DOSSIERS_PUBLIES = {"Cours", "Récap"}
DOSSIERS_EXCLUS = {"00 - Infos & liens"}
NOTES_EXCLUES = [re.compile(r"^Journal des exercices", re.I)]
MODULES = Path(__file__).resolve().parent / "modules.txt"
LIENS_VIDEOS = Path(__file__).resolve().parent / "liens-videos.txt"
PHRASE = re.compile(r"^> \[!abstract\] En une phrase\s*\n((?:>.*\n?)+)", re.M)
FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)

BLOQUANTS = {
    "clé AWS": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "clé privée": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    # 12 chiffres isolés : pas au milieu d'un hash Git ni d'un nombre plus long
    "ID de compte AWS": re.compile(r"\b\d{4}-\d{4}-\d{4}\b|(?<![\w.])\d{12}(?![\w.])"),
    "mot de passe en clair": re.compile(
        r"(password|passwd|mot de passe|mdp)\s*[:=]\s*[\"']?(?!\$|<|\{|\*|x{3})(?P<val>[^\s\"'`\]]{6,})", re.I),
    "jeton": re.compile(r"\b(glpat-|ghp_|github_pat_|xox[bp]-)[A-Za-z0-9_-]{10,}"),
}
A_VERIFIER = {
    "ID de ressource AWS": re.compile(r"\b(i|sg|eipalloc|vpc|subnet|vol|fs|eni)-0[0-9a-f]{7,16}\b"),
    # domaine avec des lettres : exclut user@192.168.1.10 et paquet@2.0.34
    "e-mail": re.compile(r"[\w.+-]+@[A-Za-z][\w-]*(?:\.[\w-]+)*\.[A-Za-z]{2,}\b"),
}
IP = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")
IP_ANODINES = {"8.8.8.8", "8.8.4.4", "1.1.1.1", "9.9.9.9"}
# Valeurs d'exemple de la documentation AWS : jamais de vrais comptes
EXEMPLES_DOC = {"111111111111", "222222222222", "123456789012", "1111-2222-3333"}
EMBED = re.compile(r"!\[\[([^\]|#]+)")
IMAGE_EXTERNE = re.compile(r"!\[[^\]]*\]\(\s*<?https?://|<img[^>]+src=[\"']https?://", re.I)
MOTS_PAR_MINUTE = 200  # même vitesse de lecture que Quartz
EXT_MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".pdf"}


def valeurs_sensibles():
    if not SENSIBLES.exists():
        return []
    lignes = SENSIBLES.read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lignes if l.strip() and not l.lstrip().startswith("#")]


def lire_liste(chemin):
    if not chemin.exists():
        return set()
    lignes = chemin.read_text(encoding="utf-8").splitlines()
    return {l.split("#")[0].strip() for l in lignes if l.split("#")[0].strip()}


def exemples_autorises():
    """Mots de passe d'exercice publiables (valeurs fictives des cours), un par ligne."""
    if not EXEMPLES.exists():
        return set()
    lignes = EXEMPLES.read_text(encoding="utf-8").splitlines()
    return {l.strip() for l in lignes if l.strip() and not l.lstrip().startswith("#")}


def masquer_texte(texte, sensibles):
    """Remplace les valeurs personnelles et les ID de compte AWS. Renvoie (texte, nombre)."""
    total = 0
    for v in sorted(sensibles, key=len, reverse=True):
        remplacement = "x.x.x.x" if IP.fullmatch(v) else "<masqué>"
        total += texte.count(v)
        texte = texte.replace(v, remplacement)

    def compte(m):
        nonlocal total
        if m.group(0) in EXEMPLES_DOC:
            return m.group(0)
        total += 1
        return "<compte-aws>"
    texte = BLOQUANTS["ID de compte AWS"].sub(compte, texte)
    return texte, total


TITRE_A_CITER = re.compile(r'^(title|aliases?): (?!["\'\[|>])(.*: .*)$', re.M)


def reparer_frontmatter(texte):
    """Met entre guillemets un title: contenant « : » (YAML invalide, refusé par Quartz)."""
    if not texte.startswith("---"):
        return texte
    fin = texte.find("\n---", 3)
    if fin < 0:
        return texte
    entete = TITRE_A_CITER.sub(lambda m: f'{m.group(1)}: "{m.group(2).replace(chr(34), chr(92) + chr(34))}"',
                               texte[:fin])
    return entete + texte[fin:]


def mots(titre):
    return set(re.findall(r"\w+", titre.lower()))


def fixer_titre(texte):
    """Quartz affiche déjà title: en titre principal : retire le premier « # » de la note s'il le
    répète, et passe les autres « # » en « ## » (un seul titre principal par page). Un titre plus
    complet que title: le remplace (« Awk » → « Awk — traitement de texte par colonnes »)."""
    m = FRONTMATTER.match(texte)
    entete, corps = (m.group(0), texte[m.end():]) if m else ("", texte)
    titre = titre_de(entete, "")
    lignes, premier, dans_code = [], None, False
    for ligne in corps.splitlines(keepends=True):
        if ligne.lstrip().startswith("```"):
            dans_code = not dans_code
        if not dans_code and ligne.startswith("# "):
            if premier is None and not any(re.match(r"#{2,6} ", l) for l in lignes):
                premier = ligne[2:].strip()
                continue
            ligne = "#" + ligne
        lignes.append(ligne)
    corps = "".join(lignes)
    if premier and (not titre or mots(titre) < mots(premier)):
        ligne_titre = 'title: "' + premier.replace('"', '\\"') + '"\n'
        if titre:
            entete = re.sub(r"^title:.*\n", lambda _: ligne_titre, entete, count=1, flags=re.M)
        elif entete:
            entete = "---\n" + ligne_titre + entete[4:]
        else:
            entete = f"---\n{ligne_titre}---\n"
    return entete + corps


def decrire_images(texte):
    """Donne aux images intégrées sans texte alternatif le titre de leur section."""
    section, dans_code, lignes = titre_de(texte, ""), False, []
    for ligne in texte.splitlines(keepends=True):
        if ligne.lstrip().startswith("```"):
            dans_code = not dans_code
        elif not dans_code:
            if m := TITRE_MD.match(ligne):
                section = re.sub(r"[*_`|\[\]]", "", m.group(2)).strip() or section
            elif section:
                ligne = IMAGE_NUE.sub(lambda m: f"![[{m.group(1)}|Schéma : {section}]]", ligne)
        lignes.append(ligne)
    return "".join(lignes)


def minutes_de_lecture(texte):
    # signes seuls (puces, barres de tableau) comptés pour moitié : durée proche de celle de Quartz
    nb = sum(2 if re.search(r"\w", m) else 1 for m in FRONTMATTER.sub("", texte).split()) // 2
    return max(1, -(-nb // MOTS_PAR_MINUTE))


def duree(minutes):
    return f"≈\u00a0{minutes}\u00a0min" if minutes < 60 else f"≈\u00a0{minutes // 60} h {minutes % 60:02d}"


def masquer(texte):
    texte = texte.strip()
    return texte if len(texte) <= 4 else texte[:2] + "…" + texte[-2:]


def scanner(texte, sensibles, exemples):
    """Renvoie (bloquants, a_verifier) : listes de (motif, numéro de ligne, extrait masqué)."""
    bloq, verif = [], []
    for n, ligne in enumerate(texte.splitlines(), 1):
        for nom, rx in BLOQUANTS.items():
            for m in rx.finditer(ligne):
                if m.group(0) in EXEMPLES_DOC:
                    continue
                if "val" in rx.groupindex and m.group("val") in exemples:
                    continue
                bloq.append((nom, n, masquer(m.group(0))))
        for v in sensibles:
            if v in ligne:
                bloq.append(("valeur personnelle", n, masquer(v)))
        for nom, rx in A_VERIFIER.items():
            for m in rx.finditer(ligne):
                verif.append((nom, n, masquer(m.group(0))))
        for m in IP.finditer(ligne):
            try:
                ip = ipaddress.ip_address(m.group(1))
            except ValueError:
                continue
            if ip.is_global and m.group(1) not in IP_ANODINES:
                verif.append(("IP publique", n, m.group(1)))
    return bloq, verif


def classer(note):
    """Renvoie None si la note est publiable, sinon la raison de l'exclusion."""
    parties = note.relative_to(SOURCE).parts
    if len(parties) < 3:
        return "hors d'un dossier Cours/ ou Récap/"
    if parties[0] in DOSSIERS_EXCLUS:
        return "dossier exclu"
    if parties[1] not in DOSSIERS_PUBLIES:
        return f"dossier {parties[1]}/ non publié"
    if any(rx.search(note.stem) for rx in NOTES_EXCLUES):
        return "journal d'exercices"
    return None


def lien(note_rel, texte=None):
    """Wikilink par chemin complet (sans .md) : pas d'ambiguïté entre notes homonymes."""
    cible = note_rel.with_suffix("").as_posix()
    return f"[[{cible}|{texte}]]" if texte else f"[[{cible}]]"


def titre_de(texte, defaut):
    m = re.search(r'^title:\s*"?(.*?)"?\s*$', texte[:2000], re.M)
    return m.group(1) if m else defaut


def date_de(texte, source):
    """Clé de tri chronologique : date: du frontmatter, sinon date de création du fichier
    d'origine (stat %W : Python 3.12 n'expose pas st_birthtime sous Linux)."""
    m = re.search(r"^date:\s*\"?(\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2})?)", texte[:2000], re.M)
    if m:
        return m.group(1)
    try:
        naissance = int(subprocess.run(["stat", "-c", "%W", str(source)], capture_output=True,
                                       text=True, check=True).stdout.strip())
    except (OSError, ValueError, subprocess.CalledProcessError):
        naissance = 0
    if naissance <= 0:  # système de fichiers sans date de création
        naissance = int(source.stat().st_mtime)
    return datetime.fromtimestamp(naissance).strftime("%Y-%m-%dT%H:%M:%S")


def est_fiche(note):
    """« Récap/Fiche <module>.md » : révision courte, placée en tête de la page du module."""
    return note.parts[1] == "Récap" and note.name.startswith("Fiche ")


def synthese(notes, imposee=None):
    """Les synthèses d'un module, la principale d'abord : celle imposée par modules.txt,
    sinon les Récap/_*.md du nom le plus court au plus long (« _Recap Docker » avant
    « _Recap Docker Compose »), sinon les notes de Récap/."""
    recaps = [n for n in notes if n.parts[1] == "Récap"]
    soulignees = [n for n in recaps if n.name.startswith("_")] or [n for n in recaps if not est_fiche(n)]
    ordre = sorted(soulignees, key=lambda n: (len(n.stem), n.stem))
    if imposee:
        choix = [n for n in recaps if n.stem == imposee]
        ordre = choix + [n for n in ordre if n not in choix]
    return ordre


TITRE_MD = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
IMAGE_EMBED = re.compile(r"!\[\[([^\]|#]+\.(?:png|svg|jpe?g|gif|webp))(?:\|[^\]]*)?\]\]", re.I)
IMAGE_NUE = re.compile(r"!\[\[([^\]|#]+\.(?:png|svg|jpe?g|gif|webp))\]\]", re.I)
# hors de la galerie : captures d'écran et illustrations des supports de cours
HORS_GALERIE = re.compile(r"capture|^cours-", re.I)


def schemas_de(texte, images_ok):
    """Liste ordonnée des schémas d'une note : (titre de section, bloc ou embed).
    Un bloc ```mermaid est repris tel quel ; les autres blocs de code sont sautés."""
    trouves, section, bloc, dans_code = [], None, None, False
    for ligne in FRONTMATTER.sub("", texte).splitlines():
        if bloc is not None:
            bloc.append(ligne)
            if ligne.strip().startswith("```"):
                trouves.append((section, "\n".join(bloc)))
                bloc = None
            continue
        if ligne.strip().startswith("```"):
            if ligne.strip() == "```mermaid":
                bloc = [ligne.strip()]
            else:
                dans_code = not dans_code
            continue
        if dans_code:
            continue
        m = TITRE_MD.match(ligne)
        if m:
            section = re.sub(r"[*_`]", "", m.group(2)).strip()
            continue
        for m in IMAGE_EMBED.finditer(ligne):
            nom = Path(m.group(1).strip()).name
            if not HORS_GALERIE.search(nom) and nom in images_ok:
                trouves.append((section, nom))
    return trouves


def page_galerie(par_module, textes_rel, images_ok):
    corps = ["---", "title: Galerie des schémas", "aliases: [Schémas]",
             "description: Tous les schémas des notes de formation DevOps, module par module.", "---", "",
             "Tous les schémas des notes, module par module : diagrammes Mermaid et illustrations. "
             "Chaque titre renvoie à la section de la note d'où vient le schéma.", ""]
    vus, total = set(), 0
    for module, notes in sorted(par_module.items()):
        num, _, nom = module.partition(" - ")
        section_module = []
        for n in sorted(notes, key=lambda n: (n.parts[1] != "Récap", n.stem)):
            for section, contenu in schemas_de(textes_rel[n], images_ok):
                if contenu in vus:  # bloc Mermaid ou nom d'image
                    continue
                vus.add(contenu)
                titre_note = titre_de(textes_rel[n], n.stem)
                if not contenu.startswith("```"):
                    contenu = f"![[{contenu}|Schéma : {re.sub(r'[|\[\]]', '', section or titre_note)}]]"
                cible = n.with_suffix("").as_posix() + (f"#{section}" if section else "")
                section_module += [f"### {section or titre_note}", "",
                                   f"*Source : [[{cible}|{titre_note}]]*", "", contenu, ""]
                total += 1
        if section_module:
            corps += [f"## {num} · {nom}", ""] + section_module
    corps.insert(7, f"*{total} schémas.*\n")
    return "\n".join(corps)


def charger_liens_videos(chemin=LIENS_VIDEOS):
    """{module ou « accueil »: [(titre, url)]} depuis liens-videos.txt (titres et liens seulement)."""
    liens = {}
    if chemin.exists():
        for l in chemin.read_text(encoding="utf-8").splitlines():
            if l.count("|") == 2 and not l.lstrip().startswith("#"):
                module, titre, url = (c.strip() for c in l.split("|"))
                if url.startswith("https://"):
                    liens.setdefault(module, []).append((titre, url))
    return liens


def section_videos(titre, videos):
    """Section Markdown « titre » listant des vidéos externes (lien seul)."""
    if not videos:
        return []
    # [ et ] dans un titre casseraient le lien Markdown
    propre = lambda t: t.replace("[", "(").replace("]", ")")
    return [f"## {titre}\n", *(f"- [{propre(t)}]({u})" for t, u in videos), ""]


def generer_pages(publies_rel, textes_rel, images_ok):
    """Renvoie {chemin relatif: texte} pour l'accueil et les index de module."""
    descriptions, imposees = {}, {}
    if MODULES.exists():
        for l in MODULES.read_text(encoding="utf-8").splitlines():
            if "|" in l and not l.lstrip().startswith("#"):
                champs = [c.strip() for c in l.split("|")]
                descriptions[champs[0]] = champs[1]
                if len(champs) > 2 and champs[2]:
                    imposees[champs[0]] = champs[2]
    videos = charger_liens_videos()
    par_module = {}
    for n in publies_rel:
        par_module.setdefault(n.parts[0], []).append(n)

    pages = {}
    lignes = []
    for module, notes in sorted(par_module.items()):
        num, _, nom = module.partition(" - ")
        syntheses = synthese(notes, imposees.get(module))
        # ordre chronologique (date: du frontmatter) : l'ordre où les cours ont été suivis
        chrono = lambda n: (date_de(textes_rel[n], SOURCE / n), n.stem)
        cours = sorted((n for n in notes if n.parts[1] == "Cours"), key=chrono)
        fiches = [n for n in notes if est_fiche(n) and n not in syntheses]
        autres = sorted((n for n in notes if n.parts[1] == "Récap" and n not in syntheses + fiches), key=chrono)
        # dans un tableau, le | d'un wikilink s'échappe en \| (comme dans Obsidian)
        debut = (lien(syntheses[0], "Synthèse").replace("|", "\\|") +
                 f" · {duree(minutes_de_lecture(textes_rel[syntheses[0]]))}" if syntheses else "–")
        module_lien = lien(Path(module) / "index", nom).replace("|", "\\|")
        lignes.append(f"| {num} | {module_lien} | "
                      f"{descriptions.get(module, '')} | {debut} | {len(notes)} |")

        resume = descriptions.get(module, "").replace('"', "'")
        corps = [f'---\ntitle: "{num} · {nom}"\n' +
                 (f'description: "{resume}"\n' if resume else "") + "---\n"]
        phrase = next((m.group(1) for s in syntheses if (m := PHRASE.search(textes_rel[s]))), None)
        if phrase:
            corps.append(f"> [!abstract] En une phrase\n{phrase.rstrip()}\n")
        elif module in descriptions:
            corps.append(f"> [!abstract] En une phrase\n> {descriptions[module]}\n")
        for titre, groupe in (("Réviser en 10 minutes", fiches), ("Commencer par la synthèse", syntheses),
                              ("Les cours", cours), ("Autres fiches et projets", autres)):
            if groupe:
                corps.append(f"## {titre}\n")
                corps += [f"- {lien(n, titre_de(textes_rel[n], n.stem))}"
                          f" · {duree(minutes_de_lecture(textes_rel[n]))}" for n in groupe]
                corps.append("")
        corps += section_videos("Pour aller plus loin", videos.get(module))
        pages[Path(module) / "index.md"] = "\n".join(corps)

    pages[Path("Galerie des schémas.md")] = page_galerie(par_module, textes_rel, images_ok)
    total = len(publies_rel)
    pages[Path("index.md")] = "\n".join([
        "---",
        "title: Formation DevOps",
        "aliases: [La Capsule]",
        'description: "Notes de la formation DevOps de La Capsule, module par module : concepts, '
        'synthèses et schémas."',
        "---",
        "",
        "Mes notes de la formation **DevOps de La Capsule** (6 mois, cours du soir), mises en forme : "
        "les concepts, les synthèses et les schémas, module par module.",
        "",
        "> [!tip] Comment lire ce site",
        "> Chaque module commence par une **synthèse** (sa durée de lecture est indiquée), puis "
        "viennent les **cours** détaillés. Les liens entre notes, le **graphe** et la **recherche** (Ctrl+K) relient les "
        "idées d'un module à l'autre.",
        "",
        "Tous les schémas sont aussi réunis dans la [[Galerie des schémas]].",
        "",
        "## Le parcours",
        "",
        "| N° | Module | En bref | Pour commencer | Notes |",
        "|---|---|---|---|---|",
        *lignes,
        "",
        "",
        *section_videos("Pour pratiquer", videos.get("accueil")),
        f"*{total} notes au total.*",
        "",
    ])
    inconnus = set(videos) - set(par_module) - {"accueil"}
    if inconnus:
        print(f"  ⚠ liens-videos.txt : module(s) inconnu(s), liens ignorés : {', '.join(sorted(inconnus))}")
    return pages


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="copier réellement (sinon simulation)")
    ap.add_argument("--detail", action="store_true", help="afficher chaque alerte")
    args = ap.parse_args()

    if not SOURCE.is_dir():
        sys.exit(f"Source introuvable : {SOURCE}")
    sensibles = valeurs_sensibles()
    exemples = exemples_autorises()
    images_bloquees = lire_liste(IMAGES_BLOQUEES)
    images_refusees = set()
    medias = {p.name: p for p in SOURCE.rglob("*") if p.suffix.lower() in EXT_MEDIA}

    publies, exclus, bloques, alertes, images = [], [], [], {}, {}
    textes, masques, externes = {}, {}, {}
    for note in sorted(SOURCE.rglob("*.md")):
        raison = classer(note)
        if raison:
            exclus.append((note, raison))
            continue
        brut = note.read_text(encoding="utf-8", errors="replace")
        texte, nb = masquer_texte(reparer_frontmatter(brut), sensibles)
        bloq, verif = scanner(texte, sensibles, exemples)
        if bloq:
            bloques.append((note, bloq))
            continue
        publies.append(note)
        textes[note] = decrire_images(fixer_titre(texte))
        if n_ext := len(IMAGE_EXTERNE.findall(texte)):
            externes[note] = n_ext
        if nb:
            masques[note] = nb
        if verif:
            alertes[note] = verif
        for cible in EMBED.findall(texte):
            nom = Path(cible.strip()).name
            if nom in images_bloquees:
                images_refusees.add(nom)
            elif nom in medias:
                images[nom] = medias[nom]

    rel = lambda p: p.relative_to(SOURCE)
    pages = generer_pages([rel(n) for n in publies], {rel(n): textes[n] for n in publies},
                          set(images))
    print(f"Source : {SOURCE}")
    print(f"Destination : {DEST}")
    print(f"Valeurs personnelles chargées : {len(sensibles)} ({SENSIBLES})")
    print(f"Mots de passe d'exemple autorisés : {len(exemples)} ({EXEMPLES.name})\n")

    print(f"== Publiées : {len(publies)} notes, {len(images)} images")
    module = None
    for n in publies:
        if rel(n).parts[0] != module:
            module = rel(n).parts[0]
            print(f"  [{module}]")
        marque = f"   ⚠ {len(alertes[n])} à vérifier" if n in alertes else ""
        marque += f"   🔒 {masques[n]} masquée(s)" if n in masques else ""
        print(f"    {'/'.join(rel(n).parts[1:])}{marque}")

    print(f"\n== Bloquées (motif sensible) : {len(bloques)}")
    for n, bloq in bloques:
        motifs = sorted({b[0] for b in bloq})
        print(f"  {rel(n)}  ({len(bloq)} : {', '.join(motifs)})")
        if args.detail:
            for nom, ligne, extrait in bloq:
                print(f"      l.{ligne} {nom} : {extrait}")

    print(f"\n== Images bloquées (images-bloquees.txt) : {len(images_refusees)}")
    for nom in sorted(images_refusees):
        print(f"  {nom}")

    print(f"\n== Images externes (à rapatrier dans attachments/) : {sum(externes.values())}")
    for n, nb in externes.items():
        print(f"  {rel(n)} : {nb}")

    print(f"\n== Pages générées : {len(pages)} (accueil, galerie, {len(pages) - 2} modules)")

    print(f"\n== Exclues : {len(exclus)}")
    par_raison = {}
    for n, raison in exclus:
        par_raison.setdefault(raison, []).append(n)
    for raison, notes in sorted(par_raison.items()):
        print(f"  {raison} : {len(notes)}")
        if args.detail:
            for n in notes:
                print(f"      {rel(n)}")

    if args.detail and alertes:
        print("\n== À vérifier dans les notes publiées")
        for n, verif in alertes.items():
            print(f"  {rel(n)}")
            for nom, ligne, extrait in verif:
                print(f"      l.{ligne} {nom} : {extrait}")

    attendus = {DEST / rel(n) for n in publies}
    attendus |= {DEST / rel(p) for p in images.values()}
    attendus |= {DEST / f for f in pages}
    en_trop = sorted(p for p in DEST.rglob("*") if p.is_file() and p not in attendus
                     and p.name != ".gitkeep") if DEST.exists() else []

    if not args.apply:
        print("\n(simulation : rien n'a été copié ; relancer avec --apply)")
    else:
        for src in publies:
            cible = DEST / rel(src)
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_text(textes[src], encoding="utf-8")
            shutil.copystat(src, cible)  # garde la date de modification (affichée par Quartz)
        for src in images.values():
            cible = DEST / rel(src)
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, cible)
        for chemin, texte in pages.items():
            (DEST / chemin).parent.mkdir(parents=True, exist_ok=True)
            (DEST / chemin).write_text(texte, encoding="utf-8")
        print(f"\nCopié : {len(publies)} notes, {len(images)} images et "
              f"{len(pages)} pages générées dans {DEST}")
    if en_trop:
        print(f"\n{len(en_trop)} fichier(s) dans content/ hors de la sélection (non supprimés) :")
        for p in en_trop:
            print(f"  {p.relative_to(DEST)}")


if __name__ == "__main__":
    main()
