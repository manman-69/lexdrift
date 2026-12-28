# On lance un mini serveur local pour tester sans internet

import io
import json
import threading
import zipfile
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from lexdrift.download import make_snapshot


def fake_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("F1.xml", "<Publication/>")
        archive.writestr("F22.xml", "<Publication/>")
        archive.writestr("N3.xml", "<Publication/>")  # thème, ne doit pas être compté
        archive.writestr("logo.png", "image")
    return buffer.getvalue()


@pytest.fixture
def server():
    # /fichier redirige vers /fiches.zip, comme sur data.gouv
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/fichier":
                self.send_response(302)
                self.send_header("Location", "/fiches.zip")
                self.end_headers()
            elif self.path == "/fiches.zip":
                self.send_response(200)
                self.send_header("Last-Modified", "Mon, 28 Dec 2026 03:00:00 GMT")
                self.end_headers()
                self.wfile.write(fake_zip())
            elif self.path == "/page":
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"<html>maintenance</html>")
            else:
                self.send_error(404)

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def test_snapshot_complet(server, tmp_path):
    entry = make_snapshot(f"{server}/fichier", tmp_path)

    assert entry["nombre_fiches"] == 2
    assert entry["nom_fichier"] == "fiches.zip"
    assert entry["date_fichier"] == "Mon, 28 Dec 2026 03:00:00 GMT"
    xml = tmp_path / "raw" / date.today().isoformat() / "xml"
    assert sorted(p.name for p in xml.iterdir()) == ["F1.xml", "F22.xml", "N3.xml"]
    assert json.loads((tmp_path / "manifest.json").read_text("utf-8")) == [entry]


def test_refuse_d_ecraser_la_copie_du_jour(server, tmp_path):
    make_snapshot(f"{server}/fichier", tmp_path)
    with pytest.raises(FileExistsError):
        make_snapshot(f"{server}/fichier", tmp_path)


@pytest.mark.parametrize("path", ["/page", "/absent"])
def test_echec_ne_laisse_rien(server, tmp_path, path):
    with pytest.raises((ValueError, OSError)):
        make_snapshot(server + path, tmp_path)
    assert list((tmp_path / "raw").iterdir()) == []
    assert not (tmp_path / "manifest.json").exists()


def test_archive_locale(tmp_path):
    archive = tmp_path / "telecharge.zip"
    archive.write_bytes(fake_zip())
    entry = make_snapshot(data_dir=tmp_path / "data", archive=archive)
    assert entry["nombre_fiches"] == 2
    assert entry["nom_fichier"] == "telecharge.zip"
