# Vérifie data/questions.toml avant de s'en servir
# Pour lancer : python -m lexdrift.questions

import re
import sys
import tomllib
from datetime import date
from pathlib import Path

from lexdrift.chercher import lire_fiches

DATA_DIR = Path("data")
CHAMPS = ("id", "type", "question", "fiche", "reponse")


def lire_questions(chemin):
    with chemin.open("rb") as fichier:
        return tomllib.load(fichier).get("question", [])


def contient(texte, reponse):
    # sans ça, "105 €" serait trouvé dans "1 105 €"
    return re.search(r"(?<!\d)(?<!\d )" + re.escape(reponse), texte) is not None


def verifier(question, fiches):
    # renvoie la liste des problèmes, vide si tout va bien
    manquants = [champ for champ in CHAMPS if not question.get(champ)]
    if manquants:
        return ["il manque : " + ", ".join(manquants)]

    problemes = []
    reponse = question["reponse"]
    anciennes = question.get("anciennes", [])

    fiche = fiches.get(question["fiche"])
    if fiche is None:
        problemes.append(f"la fiche {question['fiche']} n'existe pas")
    elif not contient(fiche["texte"], reponse):
        autres = [f["id"] for f in fiches.values() if contient(f["texte"], reponse)]
        problemes.append(
            f"« {reponse} » n'est pas dans la fiche {question['fiche']}"
            f" (trouvé dans : {', '.join(autres[:5]) or 'aucune'})"
        )

    if question["type"] == "changee":
        if not anciennes:
            problemes.append("il faut au moins une ancienne réponse")
        if not isinstance(question.get("depuis"), date):
            problemes.append("depuis doit être une date, ex : depuis = 2026-04-01")
        if not question.get("sources"):
            problemes.append("il faut une source pour les anciennes réponses")
    elif question["type"] == "stable":
        if anciennes:
            problemes.append("une question stable n'a pas d'ancienne réponse")
    else:
        problemes.append("type doit être changee ou stable")

    # sinon on ne pourrait pas dire si l'IA est à jour ou périmée
    if reponse in anciennes:
        problemes.append("la réponse actuelle est aussi dans les anciennes")
    return problemes


def main():
    questions = lire_questions(DATA_DIR / "questions.toml")
    fiches = lire_fiches()

    erreurs = 0
    deja_vus = set()
    for question in questions:
        problemes = verifier(question, fiches)
        if question.get("id") in deja_vus:
            problemes.append("cet id est déjà utilisé")
        deja_vus.add(question.get("id"))
        for probleme in problemes:
            print(f"{question.get('id', '?')} : {probleme}")
        erreurs += len(problemes)

    changees = sum(q.get("type") == "changee" for q in questions)
    stables = sum(q.get("type") == "stable" for q in questions)
    print(f"{len(questions)} questions ({changees} changées, {stables} stables), {erreurs} erreurs")
    if erreurs:
        sys.exit(1)


if __name__ == "__main__":
    main()
