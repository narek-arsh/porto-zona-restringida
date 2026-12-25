"""El puente local solo debe atender a la extensión."""

import base64
import hashlib
import http.client
import json
import unittest
from pathlib import Path

from porto import bridge_server as puente

PUERTO = 8797
RAIZ = Path(__file__).resolve().parent.parent
PROPIA = {"Origin": puente.ORIGEN_EXTENSION}


def pedir(metodo, ruta, cabeceras=None):
    c = http.client.HTTPConnection("127.0.0.1", PUERTO, timeout=5)
    c.request(metodo, ruta, headers=cabeceras or {})
    r = c.getresponse()
    r.read()
    c.close()
    return r


class Puente(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        puente.start_server(PUERTO)

    @classmethod
    def tearDownClass(cls):
        puente.stop_server()

    def setUp(self):
        puente.set_job({"id": "prueba", "files": {}})

    def test_solo_escucha_en_el_propio_equipo(self):
        self.assertEqual(puente._server.server_address[0], "127.0.0.1")

    def test_la_extension_puede_leer(self):
        self.assertEqual(pedir("POST", "/job", PROPIA).status, 200)

    def test_otra_extension_no(self):
        self.assertEqual(pedir("POST", "/job", {"Origin": "chrome-extension://abc"}).status, 403)

    def test_sin_origen_no(self):
        self.assertEqual(pedir("POST", "/job").status, 403)

    def test_el_identificador_es_el_de_la_clave_del_manifiesto(self):
        manifiesto = json.loads((RAIZ / "chrome_extension" / "manifest.json").read_text(encoding="utf-8"))
        huella = hashlib.sha256(base64.b64decode(manifiesto["key"])).hexdigest()[:32]
        esperado = "".join(chr(ord("a") + int(c, 16)) for c in huella)
        self.assertEqual(puente.ORIGEN_EXTENSION, "chrome-extension://" + esperado)

    def test_una_web_ajena_no(self):
        r = pedir("POST", "/job", {"Origin": "https://otra.example"})
        self.assertEqual(r.status, 403)
        self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))

    def test_una_web_ajena_no_puede_borrar_el_trabajo(self):
        self.assertEqual(pedir("POST", "/job/done", {"Origin": "https://otra.example"}).status, 403)
        self.assertIsNotNone(puente.get_job())

    def test_rechaza_otro_host(self):
        self.assertEqual(pedir("POST", "/job", {**PROPIA, "Host": "otra.example"}).status, 403)

    def test_no_sirve_archivos_que_no_estan_en_el_trabajo(self):
        self.assertEqual(pedir("POST", "/file/../porto_app.py", PROPIA).status, 404)


if __name__ == "__main__":
    unittest.main()
