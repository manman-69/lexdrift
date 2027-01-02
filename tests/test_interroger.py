# Un faux Ollama, pour tester sans télécharger de modèle
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from lexdrift import interroger

QUESTIONS = [
    {"id": "rsa", "question": "Quel est le montant du RSA ?"},
    {"id": "smic", "question": "Quel est le montant du Smic ?"},
]


@pytest.fixture
def ollama(tmp_path, monkeypatch):
    recues = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            taille = int(self.headers["Content-Length"])
            demande = json.loads(self.rfile.read(taille))
            recues.append(demande)
            if demande["model"] == "absent":
                self.send_error(404)
                return
            self.send_response(200)
            self.end_headers()
            reponse = {"message": {"content": " 651,69 € "}, "done_reason": "stop"}
            self.wfile.write(json.dumps(reponse).encode())

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setattr(interroger, "RESULTATS", tmp_path)
    yield f"http://127.0.0.1:{httpd.server_port}/api/chat", recues
    httpd.shutdown()
    httpd.server_close()


def test_enregistre_les_reponses(ollama):
    url, recues = ollama
    interroger.interroger("test:3b", QUESTIONS, "directe", url)

    chemin = interroger.fichier_resultats("test:3b", "directe")
    lignes = [json.loads(x) for x in chemin.read_text("utf-8").splitlines()]
    assert ":" not in chemin.name
    assert [x["id"] for x in lignes] == ["rsa", "smic"]
    assert lignes[0]["reponse"] == "651,69 €"
    assert lignes[0]["coupee"] is False
    assert recues[0]["options"]["temperature"] == 0


def test_reprend_sans_reposer(ollama):
    url, recues = ollama
    interroger.interroger("test:3b", QUESTIONS[:1], "directe", url)
    interroger.interroger("test:3b", QUESTIONS, "directe", url)
    assert len(recues) == 2


def test_modele_absent(ollama):
    url, _ = ollama
    with pytest.raises(ValueError, match="ollama pull absent"):
        interroger.demander("absent", "?", "directe", url)


def test_la_consigne_ne_donne_pas_la_reponse():
    # les bonnes réponses ne doivent jamais partir vers le modèle
    for question in interroger.lire_questions(interroger.QUESTIONS):
        for consigne in interroger.CONSIGNES.values():
            assert question["reponse"] not in consigne
        assert question["reponse"] not in question["question"]


def test_les_deux_consignes_sont_separees(ollama):
    url, recues = ollama
    for consigne in interroger.CONSIGNES:
        interroger.interroger("test:3b", QUESTIONS[:1], consigne, url)

    directe, prudente = [r["messages"][0]["content"] for r in recues]
    assert prudente.startswith(directe)
    assert "Je ne sais pas" in prudente and "Je ne sais pas" not in directe
    assert interroger.fichier_resultats("test:3b", "directe").exists()
    assert interroger.fichier_resultats("test:3b", "prudente").exists()
