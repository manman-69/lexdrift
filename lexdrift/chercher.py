# Aide à trouver des idées de questions dans les fiches
#   python -m lexdrift.chercher           -> les fiches changées récemment
#   python -m lexdrift.chercher passeport -> les fiches avec ce mot dans le titre
#   python -m lexdrift.chercher F19778    -> les phrases avec un montant

import json
import sys
from pathlib import Path

DATA_DIR = Path("data")


def lire_fiches():
    lignes = (DATA_DIR / "fiches.jsonl").read_text("utf-8").splitlines()
    return {fiche["id"]: fiche for fiche in map(json.loads, lignes)}


def recentes(fiches, nombre=40):
    # seulement celles qui ont un montant, c'est plus facile à noter
    gardees = [f for f in fiches.values() if f["date_importante"] and f["montants"]]
    return sorted(gardees, key=lambda f: f["date_importante"], reverse=True)[:nombre]


def par_mot(fiches, mot):
    return [f for f in fiches.values() if mot.lower() in f["titre"].lower()]


def phrases_avec_montant(fiche):
    phrases = []
    for ligne in fiche["texte"].split("\n"):
        # certaines fiches répètent la même phrase pour plusieurs cas
        if ligne not in phrases and any(m in ligne for m in fiche["montants"]):
            phrases.append(ligne)
    return phrases


def main():
    fiches = lire_fiches()
    recherche = " ".join(sys.argv[1:])

    if recherche in fiches:
        fiche = fiches[recherche]
        print(fiche["titre"], "-", fiche["url"], "\n")
        for phrase in phrases_avec_montant(fiche):
            print("-", phrase)
        return

    trouvees = par_mot(fiches, recherche) if recherche else recentes(fiches)
    for f in trouvees:
        print(f["id"], "|", f["date_importante"], "|", f["titre"], "|", f["montants"][:4])
    print(len(trouvees), "fiches")


if __name__ == "__main__":
    main()
