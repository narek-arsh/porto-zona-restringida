"""La herramienta que ordena el KML no debe perder ni cambiar nada que use el programa."""

import os
import tempfile
import unittest

from porto.mapa import ler_kml
from tools.ordenar_kml import ordenar

KML = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>x</name>
<Folder><name>Porto</name>
<Placemark><name>Zona</name><Polygon><outerBoundaryIs><LinearRing><coordinates>
-8.62,41.14,0 -8.60,41.14,0 -8.60,41.15,0 -8.62,41.14,0</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
<Placemark><name>Parking Alf\u00e2ndegas</name><Point><coordinates>-8.618,41.141,0</coordinates></Point></Placemark>
<Placemark><name>Salida para visita panroamica</name><Point><coordinates>-8.604,41.154,0</coordinates></Point></Placemark>
<Placemark><name>ENTRADA_A</name><Point><coordinates>-8.632,41.147,0</coordinates></Point></Placemark>
</Folder>
<Folder><name>capa</name>
<Placemark><name>Parking Alf\u00e2ndegas</name><Point><coordinates>-8.6182,41.1411,0</coordinates></Point></Placemark>
<Placemark><name>ENTRADA_A&gt;ALFANDEGA</name><LineString><coordinates>-8.632,41.147,0 -8.618,41.141,0</coordinates></LineString></Placemark>
<Placemark><name>ALFANDEGA&gt;CAMPO</name><LineString><coordinates>-8.618,41.141,0 -8.616,41.145,0</coordinates></LineString></Placemark>
<Placemark><name>CAMPO&gt;VANDOMA:visita</name><LineString><coordinates>-8.616,41.145,0 -8.610,41.143,0</coordinates></LineString></Placemark>
<Placemark><name>VANDOMA&gt;SALIDA_B</name><LineString><coordinates>-8.610,41.143,0 -8.601,41.142,0</coordinates></LineString></Placemark>
</Folder></Document></kml>"""


class Ordenar(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.origen = os.path.join(self.dir.name, "origen.kml")
        self.salida = os.path.join(self.dir.name, "salida.kml")
        with open(self.origen, "w", encoding="utf-8") as f:
            f.write(KML)
        ordenar(self.origen, self.salida)

    def tearDown(self):
        self.dir.cleanup()

    def test_no_pierde_ni_cambia_ningun_tramo(self):
        antes, despues = ler_kml(self.origen), ler_kml(self.salida)
        self.assertEqual(sorted(antes["rotas"]), sorted(despues["rotas"]))
        self.assertEqual(antes["zona"], despues["zona"])

    def test_quita_repetidos_y_arregla_erratas(self):
        puntos = ler_kml(self.salida)["pontos"]
        self.assertEqual(
            sorted(puntos), ["ENTRADA_A", "Parking Alf\u00e2ndegas", "Salida para la visita panor\u00e1mica"]
        )

    def test_agrupa_en_capas_con_nombre_claro(self):
        with open(self.salida, encoding="utf-8") as f:
            texto = f.read()
        for capa in (
            "1. Lugares y zona restringida",
            "2. Tramos dentro de Oporto",
            "3. Circuito A \u00b7 entradas y salidas",
            "4. Circuito B \u00b7 entradas y salidas",
        ):
            self.assertIn(capa, texto)
        self.assertIn("Campo dos M\u00e1rtires da P\u00e1tria", texto)  # descripci\u00f3n legible del tramo

    def test_repetirlo_da_el_mismo_resultado(self):
        otra = os.path.join(self.dir.name, "otra.kml")
        ordenar(self.salida, otra)
        with open(self.salida, "rb") as a, open(otra, "rb") as b:
            self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
