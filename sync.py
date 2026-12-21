#!/usr/bin/env python3
"""sync.py : copie les notes publiables du coffre Obsidian vers content/ (Quartz).

Usage :
  python3 sync.py            simulation (par défaut) : liste ce qui serait copié, exclu, bloqué
  python3 sync.py --apply    copie réellement dans content/
  python3 sync.py --detail   affiche aussi chaque alerte (fichier:ligne, extrait masqué)

Règles :
  - Publiés : les dossiers Cours/ et Récap/ de chaque module « NN - Nom ».
  - Exclus : « 00 - Infos & liens », les Quizz/, les journaux d'exercices.
  - Masqués dans la copie (la note Obsidian n'est jamais modifiée) : les valeurs personnelles
    de ~/.config/devops-notes-site/sensibles.txt (→ x.x.x.x ou <masqué>) et les ID de
    compte AWS (→ <compte-aws>).
  - Bloqués : les notes où il reste un motif sensible après masquage (clé, jeton, mot de
    passe en clair absent de exemples-autorises.txt).
  - « À vérifier » : IP publiques, IDs de ressources AWS, e-mails ; la note est copiée,
    mais le rapport les liste pour relecture.
  - Les images intégrées (![[x.png]]) des notes copiées sont copiées aussi, sauf celles de
    images-bloquees.txt (une image ne peut pas être masquée : IP écrite dans un schéma…).
  - Rien n'est supprimé dans content/ : les fichiers en trop sont seulement signalés.
"""
import argparse
import ipaddress
import os
import re
import shutil
import sys
from pathlib import Path

SOURCE = Path(os.environ.get(
    "NOTES_SOURCE",
    Path.home() / "Documents/Obsidian Vault/Formation La Capsule DevOps"))
DEST = Path(__file__).resolve().parent / "content"
SENSIBLES = Path.home() / ".config/devops-notes-site/sensibles.txt"
EXEMPLES = Path(__file__).resolve().parent / "exemples-autorises.txt"
IMAGES_BLOQUEES = Path(__file__).resolve().parent / "images-bloquees.txt"

DOSSIERS_PUBLIES = {"Cours", "Récap"}
DOSSIERS_EXCLUS = {"00 - Infos & liens"}
NOTES_EXCLUES = [re.compile(r"^Journal des exercices", re.I)]
# Pages laissées par Quartz ou écrites à la main dans content/ : jamais signalées « en trop »
GEREES_A_LA_MAIN = {"index.md"}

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
    textes, masques = {}, {}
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
        textes[note] = texte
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
    attendus |= {DEST / f for f in GEREES_A_LA_MAIN}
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
        print(f"\nCopié : {len(publies)} notes et {len(images)} images dans {DEST}")
    if en_trop:
        print(f"\n{len(en_trop)} fichier(s) dans content/ hors de la sélection (non supprimés) :")
        for p in en_trop:
            print(f"  {p.relative_to(DEST)}")


if __name__ == "__main__":
    main()
