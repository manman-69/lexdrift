from datetime import date
from pathlib import Path

import pytest

from lexdrift.chercher import par_mot, phrases_avec_montant, recentes
from lexdrift.questions import contient, lire_questions, verifier

FICHES = {
    "F1": {
        "id": "F1",
        "titre": "Aide au Passeport",
        "texte": "Le montant est de 120 €.\nAutre phrase.\nLe montant est de 120 €.",
        "montants": ["120 €"],
        "date_importante": "2026-04-01",
    },
    "F2": {
        "id": "F2",
        "titre": "Permis",
        "texte": "Rien",
        "montants": [],
        "date_importante": "2026-05-01",
    },
}

BONNE = {
    "id": "aide",
    "type": "changee",
    "question": "Quel est le montant de l'aide ?",
    "fiche": "F1",
    "reponse": "120 €",
    "depuis": date(2026, 4, 1),
    "anciennes": ["100 €"],
    "sources": ["https://exemple.fr"],
}


def test_bonne_question():
    assert verifier(BONNE, FICHES) == []


def test_question_stable():
    stable = {c: BONNE[c] for c in ("id", "question", "fiche", "reponse")}
    assert verifier(stable | {"type": "stable"}, FICHES) == []


@pytest.mark.parametrize(
    "changement, message",
    [
        ({"question": ""}, "il manque"),
        ({"fiche": "F999"}, "n'existe pas"),
        ({"reponse": "130 €"}, "n'est pas dans la fiche"),
        ({"anciennes": []}, "au moins une ancienne"),
        ({"anciennes": ["120 €"]}, "aussi dans les anciennes"),
        ({"depuis": "avril 2026"}, "une date"),
        ({"sources": []}, "une source"),
        ({"type": "stable"}, "pas d'ancienne"),
        ({"type": "autre"}, "changee ou stable"),
    ],
)
def test_erreurs(changement, message):
    problemes = verifier(BONNE | changement, FICHES)
    assert len(problemes) == 1
    assert message in problemes[0]


def test_le_fichier_du_projet_se_lit():
    questions = lire_questions(Path("data/questions.toml"))
    ids = [q["id"] for q in questions]
    assert ids and len(ids) == len(set(ids))


def test_recherche():
    assert [f["id"] for f in par_mot(FICHES, "passeport")] == ["F1"]
    assert [f["id"] for f in recentes(FICHES)] == ["F1"]
    assert phrases_avec_montant(FICHES["F1"]) == ["Le montant est de 120 €."]


def test_contient_ne_confond_pas_les_montants():
    assert contient("La taxe est de 105 €.", "105 €")
    assert not contient("La taxe est de 1 105 €.", "105 €")
    assert not contient("Le taux est de 12,50 %.", "2,50 %")


def test_propose_une_autre_fiche():
    problemes = verifier(BONNE | {"fiche": "F2"}, FICHES)
    assert "trouvé dans : F1" in problemes[0]
