"""El motor nunca debe proponer algo que incumpla la franja restringida."""

import itertools
import unittest

from porto import motor
from porto.circuitos import CIRCUITOS
from porto.regras import CRUZEIRO, JANELA_FIN, JANELA_INI, LIMITE, NA_ZONA, f, hm, mn

HORAS = [f"{h:02d}:{m:02d}" for h in range(8, 20) for m in range(0, 60, 10)]


def encajes(fim_semana=False):
    """Todas las combinaciones que encajan."""
    for c, h, manha in itertools.product(CIRCUITOS, HORAS, (True, False)):
        try:
            eventos, avisos = motor.encaixar(c, h, manha, fim_semana)
        except motor.Inviavel:
            continue
        yield c, h, manha, eventos


class FranjaRestringida(unittest.TestCase):
    def test_hay_combinaciones_que_probar(self):
        for circuito in CIRCUITOS:
            self.assertTrue(any(c == circuito for c, *_ in encajes()), circuito)

    def test_en_laborable_nada_en_zona_invade_la_franja(self):
        for c, h, manha, eventos in encajes():
            for e in eventos:
                if e["zona"] and e["ini"] < JANELA_FIN:
                    with self.subTest(circuito=c, hora=h, manha=manha, paso=e["txt"]):
                        self.assertLessEqual(e.get("fim", e["ini"]), LIMITE)

    def test_fin_de_semana_admite_al_menos_lo_mismo(self):
        laborable = {(c, h, m) for c, h, m, _ in encajes()}
        finde = {(c, h, m) for c, h, m, _ in encajes(fim_semana=True)}
        self.assertLessEqual(laborable, finde)

    def test_los_intervalos_declarados_no_pisan_la_franja(self):
        for c, h, manha, eventos in encajes():
            for _, _, intervalo in motor.paragens(eventos):
                ini, fim = (hm(x.strip().rstrip("h")) for x in intervalo.split("–"))
                with self.subTest(circuito=c, hora=h, intervalo=intervalo):
                    self.assertFalse(ini < JANELA_FIN and fim > JANELA_INI)


class Itinerario(unittest.TestCase):
    def test_respeta_la_hora_del_crucero_y_su_duracion(self):
        for c, h, manha, eventos in encajes():
            crucero = [e for e in eventos if e["txt"].startswith("Cruzeiro")]
            with self.subTest(circuito=c, hora=h, manha=manha):
                self.assertEqual(len(crucero), 1)
                self.assertEqual(crucero[0]["ini"], hm(h))
                self.assertEqual(crucero[0]["fim"], hm(h) + mn(CRUZEIRO))

    def test_eventos_en_orden(self):
        for c, h, manha, eventos in encajes():
            inicios = [e["ini"] for e in eventos]
            with self.subTest(circuito=c, hora=h, manha=manha):
                self.assertEqual(inicios, sorted(inicios))

    def test_el_formulario_admite_todas_las_paradas(self):
        # el formulario del ayuntamiento tiene 5 parejas de día y hora
        for c, h, manha, eventos in encajes():
            with self.subTest(circuito=c, hora=h, manha=manha):
                n = len(motor.horas_paragens(eventos))
                self.assertTrue(1 <= n <= 5, n)
                self.assertEqual(n, len(motor.paragens(eventos)))
                self.assertTrue(all(sitio in NA_ZONA for sitio, _, _ in motor.paragens(eventos)))


class CuandoNoEncaja(unittest.TestCase):
    def test_explica_el_motivo_en_todo_lo_que_no_encaja(self):
        rechazos = 0
        for c, h, manha, finde in itertools.product(CIRCUITOS, HORAS, (True, False), (False, True)):
            try:
                motor.encaixar(c, h, manha, finde)
            except motor.Inviavel as error:
                rechazos += 1
                with self.subTest(circuito=c, hora=h, manha=manha, fin_de_semana=finde):
                    self.assertTrue(str(error).strip())
        self.assertGreater(rechazos, 0)

    def test_las_horas_sugeridas_encajan_de_verdad(self):
        for c, manha in itertools.product(CIRCUITOS, (True, False)):
            for h in motor.horas_viaveis(c, manha):
                motor.encaixar(c, h, manha)  # no debe lanzar

    def test_siempre_propone_algo(self):
        for c in CIRCUITOS:
            self.assertTrue(motor.alternativas(c, "08:00", True))

    def test_medio_dia_no_admite_visita_y_crucero_en_mitades_distintas(self):
        with self.assertRaises(motor.Inviavel):
            motor.encaixar("circuito_c", "10:00", False)


class Horas(unittest.TestCase):
    def test_formatos_admitidos(self):
        for texto in ("10:40", "1040", "10.40", "10h40", " 10:40 "):
            with self.subTest(texto=texto):
                self.assertEqual(motor.valida_hora(texto), "10:40")

    def test_formatos_rechazados(self):
        for texto in ("", "diez", "25:00", "10:75", "10"):
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                motor.valida_hora(texto)

    def test_formato_de_salida(self):
        self.assertEqual(f(hm("09:05")), "09:05")


if __name__ == "__main__":
    unittest.main()
