import json

import pytest

from lexdrift import parse
from lexdrift.parse import lire_date, lire_fiche

# une mini fiche avec les pièges vus dans les vraies
FICHE = """<?xml version="1.0" encoding="UTF-8"?>
<Publication xmlns:dc="http://purl.org/dc/elements/1.1/" ID="F1"
    spUrl="https://exemple.fr/F1" dateDerniereModificationImportante="2026-04-01T00:00:00">
  <dc:title>Aide\u00a0test</dc:title>
  <dc:subject>Social - Santé</dc:subject>
  <dc:date>modified 2026-05-02</dc:date>
  <Introduction><Texte><Paragraphe>Une <MiseEnEvidence>aide</MiseEnEvidence>.</Paragraphe></Texte></Introduction>
  <ListeSituations><Situation>
    <Titre>Seul</Titre><TitreRiche><Paragraphe>Seul</Paragraphe></TitreRiche>
    <Texte>
      <Paragraphe>Le montant est de <Valeur>1\u00a0200 €</Valeur>.</Paragraphe>
      <Tableau><Rangée><Cellule><Paragraphe>2 enfants</Paragraphe></Cellule>
        <Cellule><Paragraphe><Valeur>1\u00a0500 €</Valeur></Paragraphe></Cellule></Rangée></Tableau>
      <Paragraphe>Rappel : <Valeur>1\u00a0200 €</Valeur>.</Paragraphe>
      <OuSAdresser><Texte><Paragraphe>11 rue Test</Paragraphe></Texte></OuSAdresser>
    </Texte>
  </Situation></ListeSituations>
  <Definition><Texte><Paragraphe>Glossaire</Paragraphe></Texte></Definition>
</Publication>"""


@pytest.fixture
def fichier(tmp_path):
    chemin = tmp_path / "F1.xml"
    chemin.write_text(FICHE, encoding="utf-8")
    return chemin


def test_lire_date():
    assert lire_date("modified 2026-04-01") == "2026-04-01"


def test_infos(fichier):
    fiche = lire_fiche(fichier)
    assert fiche["id"] == "F1"
    assert fiche["titre"] == "Aide test"
    assert fiche["theme"] == "Social - Santé"
    assert fiche["url"] == "https://exemple.fr/F1"
    assert fiche["date"] == "2026-05-02"
    assert fiche["date_importante"] == "2026-04-01"


def test_montants_sans_doublon(fichier):
    assert lire_fiche(fichier)["montants"] == ["1 200 €", "1 500 €"]


def test_texte(fichier):
    assert lire_fiche(fichier)["texte"].split("\n") == [
        "Une aide.",
        "Seul",
        "Le montant est de 1 200 €.",
        "2 enfants | 1 500 €",
        "Rappel : 1 200 €.",
    ]


def test_sans_date_importante(tmp_path):
    # cet attribut n'est pas dans toutes les fiches
    chemin = tmp_path / "F2.xml"
    chemin.write_text(
        FICHE.replace('dateDerniereModificationImportante="2026-04-01T00:00:00"', ""),
        encoding="utf-8",
    )
    assert lire_fiche(chemin)["date_importante"] is None


def test_recherche_guidee_ecartee(tmp_path, monkeypatch):
    dossier = tmp_path / "raw" / "2026-12-29"
    dossier.mkdir(parents=True)
    (dossier / "F1.xml").write_text(FICHE, encoding="utf-8")
    (dossier / "F3.xml").write_text(
        FICHE.replace('ID="F1"', 'ID="F3" type="Recherche guidée"'), encoding="utf-8"
    )
    monkeypatch.setattr(parse, "DATA_DIR", tmp_path)
    parse.main()

    lignes = (tmp_path / "fiches.jsonl").read_text("utf-8").splitlines()
    assert [json.loads(ligne)["id"] for ligne in lignes] == ["F1"]
