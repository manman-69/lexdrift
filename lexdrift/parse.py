# Lit les fiches XML et les range dans data/fiches.jsonl (une fiche par ligne)
# Pour lancer : python -m lexdrift.parse

import json
import xml.etree.ElementTree as ET
from pathlib import Path

DATA_DIR = Path("data")

# préfixe des balises dc:title, dc:date...
DC = "{http://purl.org/dc/elements/1.1/}"

# les parties qui contiennent la règle (le reste : liens, références, glossaire)
CORPS = ("Introduction", "Texte", "ListeSituations")

# adresses, téléservices et images : pas utile pour nos questions
A_IGNORER = {"OuSAdresser", "ServiceEnLigne", "Image"}


def nettoyer(element):
    if element is None:  # balise absente de la fiche
        return ""
    # split() enlève aussi les retours à la ligne et les espaces insécables
    return " ".join("".join(element.itertext()).split())


def lire_lignes(element):
    if element.tag in A_IGNORER:
        return []
    if element.tag == "Paragraphe":
        return [nettoyer(element)]
    if element.tag == "Rangée":
        # une ligne de tableau reste sur une ligne, sinon on perd le lien
        # entre "2 enfants" et son montant
        return [" | ".join(nettoyer(cellule) for cellule in element)]
    lignes = []
    for enfant in element:
        lignes += lire_lignes(enfant)
    return lignes


def lire_date(texte):
    # "modified 2026-04-01" -> "2026-04-01"
    mots = texte.split()
    return mots[-1] if mots else None


def lire_montants(racine):
    montants = []
    for balise in racine.iter("Valeur"):
        montant = nettoyer(balise)
        if montant not in montants:
            montants.append(montant)
    return montants


def lire_fiche(chemin):
    racine = ET.parse(chemin).getroot()

    lignes = []
    for partie in racine:
        if partie.tag in CORPS:
            lignes += lire_lignes(partie)

    # pas présent dans toutes les fiches
    date_importante = racine.get("dateDerniereModificationImportante")
    if date_importante:
        date_importante = date_importante[:10]  # on enlève l'heure

    return {
        "id": racine.get("ID"),
        "type": racine.get("type"),
        "titre": nettoyer(racine.find(DC + "title")),
        "theme": nettoyer(racine.find(DC + "subject")),
        "url": racine.get("spUrl"),
        "date": lire_date(nettoyer(racine.find(DC + "date"))),
        "date_importante": date_importante,
        "montants": lire_montants(racine),
        "texte": "\n".join(lignes),
    }


def main():
    copie = sorted((DATA_DIR / "raw").iterdir())[-1]  # la plus récente
    chemins = [p for p in sorted(copie.rglob("F*.xml")) if p.stem[1:].isdigit()]

    gardees = ecartees = vides = 0
    with (DATA_DIR / "fiches.jsonl").open("w", encoding="utf-8") as sortie:
        for chemin in chemins:
            fiche = lire_fiche(chemin)
            # menus qui renvoient vers d'autres fiches, sans texte à eux
            if fiche["type"] == "Recherche guidée":
                ecartees += 1
                continue
            gardees += 1
            if not fiche["texte"]:
                vides += 1
            sortie.write(json.dumps(fiche, ensure_ascii=False) + "\n")
    print(f"{gardees} fiches gardées, {ecartees} écartées, {vides} sans texte")


if __name__ == "__main__":
    main()
