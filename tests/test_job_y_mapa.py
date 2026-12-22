"""Lo que se envía al formulario y la lectura del KML."""

import os
import tempfile
import unittest

from porto import motor
from porto.config import KML_DIR
from porto.ficheiros import guardar_certificado
from porto.job import construir_job
from porto.mapa import ler_kml


def resultado(circuito="circuito_a", hora="15:30", manha=True):
    eventos, _ = motor.encaixar(circuito, hora, manha)
    return dict(ev=eventos, ps=motor.paragens(eventos), fds=False)


class Trabajo(unittest.TestCase):
    def setUp(self):
        self.r = resultado()
        self.job, self.horas = construir_job(
            self.r, "2027-03-10", " 48 ", "mapa.pdf", "cert.pdf", "memoria_x.pdf"
        )

    def test_una_fecha_y_hora_por_parada(self):
        textos = self.job["fields"]["text"]
        parejas = [
            ("campo20", "campo45"),
            ("campo59", "campo63"),
            ("campo60", "campo64"),
            ("campo61", "campo65"),
            ("campo62", "campo66"),
        ]
        rellenas = [(textos[d], textos[h]) for d, h in parejas if d in textos]
        self.assertEqual(rellenas, [("2027-03-10", h) for h in self.horas])

    def test_plazas_y_vehiculos(self):
        self.assertEqual(self.job["fields"]["text"]["campo42"], "48")
        self.assertEqual(self.job["fields"]["text"]["campo41"], "1")

    def test_plazas_vacias_usan_55(self):
        job, _ = construir_job(self.r, "2027-03-10", "", "m.pdf", "c.pdf", "x.pdf")
        self.assertEqual(job["fields"]["text"]["campo42"], "55")

    def test_el_mapa_va_con_su_ruta_completa(self):
        self.assertEqual(self.job["files"]["mapa"]["filename"], "mapa.pdf")
        self.assertTrue(os.path.isabs(self.job["files"]["mapa"]["path"]))

    def test_adjunta_los_tres_documentos(self):
        self.assertEqual(set(self.job["files"]), {"mapa", "memoria", "certificado"})


class Kml(unittest.TestCase):
    def test_lee_el_ejemplo(self):
        datos = ler_kml(os.path.join(KML_DIR, "Mapa_ejemplo.kml"))
        self.assertGreaterEqual(len(datos["zona"]), 3)
        self.assertTrue(datos["rotas"])
        self.assertTrue(datos["pontos"])

    def test_lee_kmz(self):
        import zipfile

        with tempfile.TemporaryDirectory() as carpeta:
            kmz = os.path.join(carpeta, "m.kmz")
            with zipfile.ZipFile(kmz, "w") as z:
                z.write(os.path.join(KML_DIR, "Mapa_ejemplo.kml"), "doc.kml")
            self.assertTrue(ler_kml(kmz)["rotas"])


if __name__ == "__main__":
    unittest.main()


class MapaEnPdf(unittest.TestCase):
    def test_genera_un_pdf_con_el_mapa_del_itinerario(self):
        from porto.acoes import gerar_mapa_pdf
        from porto.circuitos import CIRCUITOS

        circ = next(iter(CIRCUITOS))
        eventos, _ = motor.encaixar(circ, "15:30", True)
        r = dict(circ=circ, hora="15:30", dm=True, ev=eventos)
        kml = os.path.join(KML_DIR, "Mapa_ejemplo.kml")
        with tempfile.TemporaryDirectory() as pasta:
            pdf, _ = gerar_mapa_pdf(r, kml, lambda base: os.path.join(pasta, base + ".pdf"), com_fundo=False)
            self.assertTrue(pdf.endswith(".pdf"))
            with open(pdf, "rb") as fh:
                self.assertEqual(fh.read(5), b"%PDF-")


class GuardarCertificado(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.origem = os.path.join(self.tmp.name, "scan.pdf")
        with open(self.origem, "wb") as fh:
            fh.write(b"%PDF-1.4 prueba")
        self.pasta = os.path.join(self.tmp.name, "certs")

    def test_copia_con_el_nombre_dado(self):
        nombre = guardar_certificado(self.origem, "Autocares Sol", self.pasta)
        self.assertEqual(nombre, "Autocares Sol.pdf")
        self.assertTrue(os.path.exists(os.path.join(self.pasta, nombre)))

    def test_limpia_caracteres_no_validos_y_la_extension(self):
        self.assertEqual(
            guardar_certificado(self.origem, " Sol/Norte: S.L..pdf ", self.pasta), "SolNorte S.L.pdf"
        )

    def test_no_pisa_uno_existente(self):
        guardar_certificado(self.origem, "Sol", self.pasta)
        with self.assertRaises(FileExistsError):
            guardar_certificado(self.origem, "Sol", self.pasta)

    def test_nombre_vacio_es_error(self):
        with self.assertRaises(ValueError):
            guardar_certificado(self.origem, "  ", self.pasta)
