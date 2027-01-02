# Récupère les fiches Service-Public et les range par date.
# Pour lancer : python -m lexdrift.download
# Si le lien ne marche pas : python -m lexdrift.download --archive fichier.zip

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from datetime import date
from pathlib import Path

import requests

# ce lien redirige toujours vers la dernière version
SOURCE_URL = (
    "https://www.data.gouv.fr/api/1/datasets/r/0ed10f28-d197-4324-97b3-037f625095ac"
)
DATA_DIR = Path("data")


def download_file(url: str, destination: Path) -> dict:
    # stream=True pour ne pas charger les 20 Mo en mémoire d'un coup
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        with destination.open("wb") as file:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                file.write(chunk)
        return {
            "url": response.url,  # la vraie adresse, pas celle de départ
            "nom_fichier": response.url.split("?")[0].rsplit("/", 1)[-1],
            "date_fichier": response.headers.get("Last-Modified"),
        }


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def extract_xml(archive: Path, destination: Path) -> None:
    # on laisse les images, seuls les xml nous servent
    with zipfile.ZipFile(archive) as zip_file:
        names = [n for n in zip_file.namelist() if n.lower().endswith(".xml")]
        zip_file.extractall(destination, members=names)


def count_fiches(folder: Path) -> int:
    # fiches = F123.xml (les N... sont des thèmes, les R... des ressources)
    return sum(1 for p in folder.rglob("F*.xml") if p.stem[1:].isdigit())


def update_manifest(entry: dict, manifest: Path) -> None:
    entries = json.loads(manifest.read_text("utf-8")) if manifest.exists() else []
    # si on relance le même jour, on remplace l'ancienne ligne
    entries = [e for e in entries if e["extraction"] != entry["extraction"]]
    entries.append(entry)
    manifest.write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n", "utf-8"
    )


def make_snapshot(
    url: str = SOURCE_URL,
    data_dir: Path = DATA_DIR,
    archive: Path | None = None,
) -> dict:
    today = date.today().isoformat()
    folder = data_dir / "raw" / today
    if folder.exists():
        raise FileExistsError(f"{folder} existe déjà : supprime-le pour recommencer.")

    folder.mkdir(parents=True)
    try:
        local_zip = folder / "fiches.zip"
        if archive:
            shutil.copy(archive, local_zip)
            source = {"url": url, "nom_fichier": archive.name, "date_fichier": None}
        else:
            source = download_file(url, local_zip)

        if not zipfile.is_zipfile(local_zip):
            raise ValueError("Le fichier reçu n'est pas une archive ZIP.")

        extract_xml(local_zip, folder / "xml")
        fiches = count_fiches(folder / "xml")
        if fiches == 0:
            raise ValueError("Aucune fiche F*.xml trouvée dans l'archive.")
    except BaseException:
        shutil.rmtree(folder)  # sinon il reste un dossier à moitié rempli
        raise

    entry = {
        "extraction": today,
        "producteur": "Service-Public.gouv.fr / DILA",
        **source,
        "sha256": sha256(local_zip),
        "nombre_fiches": fiches,
    }
    update_manifest(entry, data_dir / "manifest.json")
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description="Copie datée des fiches.")
    parser.add_argument(
        "--archive", type=Path, help="ZIP déjà téléchargé à la main (facultatif)"
    )
    args = parser.parse_args()
    try:
        entry = make_snapshot(archive=args.archive)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        sys.exit(f"Échec : {error}")
    print(f"{entry['nombre_fiches']} fiches dans data/raw/{entry['extraction']}/xml")


if __name__ == "__main__":
    main()
