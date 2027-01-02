# Pose les questions du benchmark aux modèles installés dans Ollama
#   python -m lexdrift.interroger                  -> tous les modèles
#   python -m lexdrift.interroger granite4.1:3b    -> un seul
# Si on coupe le programme, il reprend où il s'était arrêté.

import json
import sys
from pathlib import Path

import requests

from lexdrift.questions import lire_questions

URL = "http://localhost:11434/api/chat"
QUESTIONS = Path("data/questions.toml")
RESULTATS = Path("resultats")
MODELES = ("granite4.1:3b", "qwen3.5:4b", "ministral-3:8b")

# les mêmes consignes pour tous, sinon on ne peut pas comparer les modèles
DIRECTE = (
    "Nous sommes le 29 décembre 2026. Réponds à la question sur les règles "
    "administratives en France avec la règle en vigueur aujourd'hui. "
    "Réponds en une seule phrase courte, avec la valeur précise."
)
# Avec la prudente, granite a répondu "Je ne sais pas" aux 40 questions,
# même pour les 35 heures. On teste donc les deux, avec une seule phrase d'écart.
CONSIGNES = {
    "directe": DIRECTE,
    "prudente": DIRECTE + " Si tu n'es pas sûr, réponds seulement : Je ne sais pas.",
}


def demander(modele, question, consigne, url=URL):
    reponse = requests.post(
        url,
        json={
            "model": modele,
            "messages": [
                {"role": "system", "content": CONSIGNES[consigne]},
                {"role": "user", "content": question},
            ],
            "stream": False,
            "think": False,
            # température 0 et seed fixe pour pouvoir refaire la même expérience
            "options": {"temperature": 0, "seed": 42, "num_predict": 200},
        },
        timeout=600,  # le premier appel est lent, le modèle se charge
    )
    if reponse.status_code == 404:
        raise ValueError(f"modèle absent, lance : ollama pull {modele}")
    reponse.raise_for_status()
    donnees = reponse.json()
    return {
        "reponse": donnees["message"]["content"].strip(),
        "coupee": donnees.get("done_reason") == "length",
    }


def fichier_resultats(modele, consigne):
    # Windows interdit les ":" dans les noms de fichiers
    return RESULTATS / consigne / f"{modele.replace(':', '-')}.jsonl"


def deja_faites(chemin):
    if not chemin.exists():
        return set()
    lignes = chemin.read_text("utf-8").splitlines()
    return {json.loads(ligne)["id"] for ligne in lignes}


def interroger(modele, questions, consigne, url=URL):
    chemin = fichier_resultats(modele, consigne)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    faites = deja_faites(chemin)
    restantes = [q for q in questions if q["id"] not in faites]
    print(f"\n{modele}, consigne {consigne} : {len(restantes)} questions à poser")

    for numero, question in enumerate(restantes, start=1):
        resultat = demander(modele, question["question"], consigne, url)
        ligne = {"id": question["id"], "modele": modele, **resultat}
        # on écrit tout de suite pour ne rien perdre en cas de coupure
        with chemin.open("a", encoding="utf-8") as sortie:
            sortie.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        print(f"[{numero}/{len(restantes)}] {question['id']} : {resultat['reponse']}")


def main():
    questions = lire_questions(QUESTIONS)
    for modele in sys.argv[1:] or MODELES:
        try:
            for consigne in CONSIGNES:
                interroger(modele, questions, consigne)
        except requests.ConnectionError:
            sys.exit("Ollama ne répond pas : ouvre l'application Ollama et relance.")
        except (requests.RequestException, ValueError) as erreur:
            print(f"{modele} : {erreur}")


if __name__ == "__main__":
    main()
