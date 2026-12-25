"""
bridge_server.py - Puente local entre porto_app.py y la extensión de Chrome.

Expone en http://127.0.0.1:8765:
  POST /job             -> JSON con los campos a rellenar y qué ficheros adjuntar
  POST /file/<key>      -> bytes del PDF (mapa | memoria | certificado)
  POST /job/done        -> marca el trabajo actual como consumido (opcional)

Solo escucha en localhost y solo atiende a su extensión: no envía cabeceras CORS,
exige Host local y que el Origin sea el de la extensión de este repositorio. El
navegador pone esa cabecera en todo POST y ni una web ni otra extensión pueden
falsearla. Un programa instalado en el equipo sí podría, pero ese ya puede leer
los PDF directamente.
"""

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

PORT = 8765
# Sale del campo "key" de chrome_extension/manifest.json: así el identificador es el mismo en cualquier equipo
ORIGEN_EXTENSION = "chrome-extension://hebjkmejdhopigagimlkhiflmmkihfki"

_lock = threading.Lock()
_state: dict[str, Any] = {"job": None}
_server = None
_server_thread = None


def set_job(job: dict):
    """job = {
        "id": str,
        "fields": {
            "select": {"DDLQualidade": "Requerente", "DDLNaCondicaoDe": "Usufrutuario"},
            "text": {"campo20": "2026-09-23", "campo45": "12:00", ...},
            "radio": {"campo52": "4", "campo67": "2"},
            "checkbox": ["campo48", "campo49", "campo4"],
        },
        "files": {
            "mapa":        {"path": "C:/.../mapa.pdf", "filename": "mapa.pdf"},
            "memoria":     {"path": "C:/.../memoria.pdf", "filename": "memoria.pdf"},
            "certificado": {"path": "C:/.../certificado.pdf", "filename": "certificado.pdf"},
        },
    }"""
    with _lock:
        _state["job"] = job


def get_job():
    with _lock:
        return _state["job"]


class Handler(BaseHTTPRequestHandler):
    server: ThreadingHTTPServer

    def log_message(self, fmt, *args):
        pass  # silencioso

    def _permitido(self):
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        ok_host = host in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")
        ok_origin = origin == ORIGEN_EXTENSION
        if ok_host and ok_origin:
            return True
        self.send_response(403)
        self.end_headers()
        return False

    def do_POST(self):
        if not self._permitido():
            return
        if self.path == "/job/done":
            with _lock:
                _state["job"] = None
            self.send_response(200)
            self.end_headers()
            return

        if self.path == "/job":
            job = get_job()
            self.send_response(200 if job else 404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(job or {}).encode("utf-8"))
            return

        if self.path.startswith("/file/"):
            key = self.path.split("/file/", 1)[1]
            job = get_job()
            info = (job or {}).get("files", {}).get(key)
            if not info or not os.path.isfile(info["path"]):
                self.send_response(404)
                self.end_headers()
                return
            with open(info["path"], "rb") as fh:
                data = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", f'attachment; filename="{info["filename"]}"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_response(404)
        self.end_headers()


def start_server(port: int = PORT):
    """Idempotente: si ya está corriendo, no hace nada."""
    global _server, _server_thread
    if _server is not None:
        return
    _server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    _server_thread = threading.Thread(target=_server.serve_forever, daemon=True)
    _server_thread.start()


def stop_server():
    global _server, _server_thread
    if _server is not None:
        _server.shutdown()
        _server.server_close()
        _server = None
        _server_thread = None


if __name__ == "__main__":
    start_server()
    print(f"Bridge escuchando en http://127.0.0.1:{PORT}  (Ctrl+C para parar)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        stop_server()
