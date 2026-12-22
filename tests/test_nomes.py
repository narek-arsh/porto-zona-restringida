"""Los nombres que ve quien mira el mapa o el KML."""

import unittest

from porto.nomes import lugar, ponto, troco


class Nombres(unittest.TestCase):
    def test_lugares(self):
        self.assertEqual(lugar("CAMPO"), "Campo dos Mártires da Pátria")
        self.assertEqual(lugar("ENTRADA_LM"), "Entrada no Porto")
        self.assertEqual(lugar("SALIDA_NORTE", "es"), "Salida de Oporto")
        self.assertEqual(lugar("OTRO"), "OTRO")

    def test_tramos_con_y_sin_sufijo(self):
        self.assertEqual(troco("ALFANDEGA>CAMPO"), "Parking Alfândegas → Campo dos Mártires da Pátria")
        self.assertEqual(
            troco("RESTAURANTE>VANDOMA:visita"), "Restaurante → Calçada de Vandoma (com visita panorâmica)"
        )
        self.assertEqual(
            troco("RESTAURANTE>VANDOMA:directo", "es"),
            "Restaurante → Calçada de Vandoma (directo, sin visita)",
        )
        self.assertEqual(
            troco("CAMPO>VANDOMA:reentrada"),
            "Campo dos Mártires da Pátria → Calçada de Vandoma (reentrada no Porto)",
        )

    def test_un_sufijo_desconocido_se_deja_tal_cual(self):
        self.assertTrue(troco("CAMPO>VANDOMA:ida").endswith("(ida)"))

    def test_un_nombre_que_no_es_un_tramo_no_se_toca(self):
        self.assertEqual(troco("Ruta de ida"), "Ruta de ida")

    def test_puntos(self):
        self.assertEqual(ponto("ENTRADA_A"), "Entrada no Porto")
        self.assertEqual(ponto("Salida para visita panroamica"), "Saída para a visita panorâmica")
        self.assertEqual(ponto("Reentrada a Oporto", "es"), "Reentrada en Oporto")
        self.assertEqual(ponto("Parking Alfândegas"), "Parking Alfândegas")


if __name__ == "__main__":
    unittest.main()
