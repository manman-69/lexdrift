# LexDrift

Est-ce que les IA connaissent les règles d'aujourd'hui, ou celles d'il y a deux ans ?

Quand une règle administrative change, une IA peut continuer à donner l'ancienne
sans prévenir. Ce projet mesure à quelle fréquence ça arrive, puis teste une
solution : lui donner la fiche officielle avant qu'elle réponde (RAG).

## comment lancer 

Il faut Python 3.11 ou plus

```bash
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt

python -m lexdrift.download    # télécharge les fiches
python -m pytest               # lance les tests
```

Les fiches sont rangées par date dans `data/raw/`, pour voir ce qui change
d'une version à l'autre.


## Données

[Fiches pratiques Particuliers](https://www.data.gouv.fr/datasets/fiches-pratiques-et-ressources-de-service-public-gouv-fr-particuliers),
Service-Public.gouv.fr / DILA, Licence Ouverte 2.0.
Le lien, le nom et la date du fichier utilisé sont dans `data/manifest.json`.
(les réponses sont celles en vigueur au 29 décembre 2026)

