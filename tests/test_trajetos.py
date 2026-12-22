"""El mapa debe dibujar solo los tramos del itinerario, en su orden."""

import itertools
import unittest

from porto import motor
from porto.circuitos import CIRCUITOS
from porto.trajetos import _percursos, cadeias, selecionar, trocos

HORAS = [f"{h:02d}:{m:02d}" for h in range(8, 20) for m in range(0, 60, 10)]


def encajes():
    for c, h, manha, finde in itertools.product(CIRCUITOS, HORAS, (True, False), (False, True)):
        try:
            eventos, _ = motor.encaixar(c, h, manha, finde)
        except motor.Inviavel:
            continue
        yield c, h, manha, finde, eventos


def mapa_falso(nombres, puntos=()):
    return dict(
        zona=[],
        pontos={p: (0.0, 0.0) for p in puntos},
        rotas=[(n, [(0.0, 0.0), (1.0, 1.0)]) for n in nombres],
    )


class Cadenas(unittest.TestCase):
    def test_cada_cadena_empieza_en_su_entrada_y_acaba_en_su_salida(self):
        for c, h, manha, finde, eventos in encajes():
            codigo = CIRCUITOS[c]["codigo"]
            for cadena in cadeias(eventos, c):
                with self.subTest(circuito=c, hora=h, manha=manha, finde=finde):
                    self.assertEqual(cadena[0], f"ENTRADA_{codigo}")
                    self.assertEqual(cadena[-1], f"SALIDA_{codigo}")
                    self.assertGreaterEqual(len(cadena), 3)

    def test_solo_pasa_por_lugares_conocidos(self):
        for c, h, manha, finde, eventos in encajes():
            codigo = CIRCUITOS[c]["codigo"]
            conocidos = {
                "CAMPO",
                "VANDOMA",
                "ALFANDEGA",
                "RESTAURANTE",
                f"ENTRADA_{codigo}",
                f"SALIDA_{codigo}",
            }
            for cadena in cadeias(eventos, c):
                with self.subTest(circuito=c, hora=h, manha=manha):
                    self.assertLessEqual(set(cadena), conocidos)
                    self.assertTrue(all(a != b for a, b in zip(cadena, cadena[1:])))

    def test_tras_cada_bajada_a_tiempo_libre_el_autocar_se_va_al_aparcamiento(self):
        """El autocar no espera en la zona: después de dejar al grupo, va al parking."""
        for c, h, manha, finde, eventos in encajes():
            bajadas = {e["sub"] for e in eventos if e["tipo"] == "parada" and e["txt"].startswith("Largada")}
            nombres = trocos(eventos, c)
            for lugar in bajadas:
                clave = {
                    "Campo dos Mártires da Pátria": "CAMPO",
                    "Calçada da Vandoma": "VANDOMA",
                }.get(lugar)
                if clave is None:
                    continue
                with self.subTest(circuito=c, hora=h, manha=manha, lugar=clave):
                    self.assertTrue(
                        any(
                            n.startswith(f"{clave}>ALFANDEGA") or f">{clave}>ALFANDEGA" in n for n in nombres
                        ),
                        nombres,
                    )

    def test_comer_fuera_de_la_ciudad_parte_el_recorrido_en_dos(self):
        eventos, _ = motor.encaixar("circuito_b", "15:30", True)
        self.assertEqual(len(cadeias(eventos, "circuito_b")), 2)


class Visita(unittest.TestCase):
    """Los tramos que llegan a Vandoma son «directo» o «visita» (con salida y reentrada)."""

    def test_toda_panoramica_marca_un_tramo_con_visita(self):
        for c, h, manha, finde, eventos in encajes():
            hay = any(e["txt"].startswith("Visita panorâmica") for e in eventos)
            marcados = [v for p in _percursos(eventos, c) for _, v in p if v]
            with self.subTest(circuito=c, hora=h, manha=manha, finde=finde):
                self.assertEqual(len(marcados), 1 if hay else 0)

    def test_solo_los_tramos_a_vandoma_llevan_sufijo(self):
        for c, h, manha, finde, eventos in encajes():
            for t in trocos(eventos, c):
                with self.subTest(tramo=t):
                    self.assertEqual(":" in t, t.split(":")[0].endswith(">VANDOMA"))

    def test_con_visita_y_sin_ella_dan_tramos_distintos(self):
        antes, _ = motor.encaixar("circuito_a", "10:00", True)
        despues, _ = motor.encaixar("circuito_a", "10:00", False)
        self.assertNotEqual(trocos(antes, "circuito_a"), trocos(despues, "circuito_a"))

    def test_elige_la_linea_que_corresponde(self):
        eventos, _ = motor.encaixar("circuito_a", "15:30", True)
        pedidos = trocos(eventos, "circuito_a")
        a_vandoma = next(p for p in pedidos if p.endswith(":visita") or p.endswith(":directo"))
        par = a_vandoma.split(":")[0]
        otra = ":directo" if a_vandoma.endswith(":visita") else ":visita"
        mapa = mapa_falso([par + ":directo", par + ":visita"])
        datos, _ = selecionar(mapa, eventos, "circuito_a")
        self.assertEqual([n for n, _ in datos["rotas"]], [a_vandoma])
        self.assertNotIn(otra, [n[n.index(":") :] for n, _ in datos["rotas"]])

    def test_panoramica_y_reentrada_son_dos_lineas_de_la_visita(self):
        eventos, _ = motor.encaixar("circuito_a", "15:30", True)
        par = next(p for p in trocos(eventos, "circuito_a") if p.endswith(":visita")).split(":")[0]
        mapa = mapa_falso([par + ":panoramica", par + ":reentrada", par + ":directo"])
        datos, _ = selecionar(mapa, eventos, "circuito_a")
        nombres = [n for n, _ in datos["rotas"] if n.startswith(par)]
        self.assertEqual(nombres, [par + ":panoramica", par + ":reentrada"])

    def test_una_linea_sin_sufijo_vale_para_las_dos_versiones(self):
        eventos, _ = motor.encaixar("circuito_a", "15:30", True)
        par = next(p for p in trocos(eventos, "circuito_a") if p.endswith(":visita")).split(":")[0]
        datos, faltan = selecionar(mapa_falso([par]), eventos, "circuito_a")
        self.assertNotIn(par + ":visita", faltan)


class Seleccion(unittest.TestCase):
    def setUp(self):
        self.eventos, _ = motor.encaixar("circuito_a", "15:30", True)
        self.pedidos = trocos(self.eventos, "circuito_a")

    def test_dibuja_solo_los_del_itinerario_y_en_orden(self):
        mapa = mapa_falso(["SOBRA>OTRA"] + list(reversed(self.pedidos)))
        datos, faltan = selecionar(mapa, self.eventos, "circuito_a")
        self.assertEqual([n for n, _ in datos["rotas"]], self.pedidos)
        self.assertEqual(faltan, [])

    def test_avisa_del_tramo_que_falta(self):
        datos, faltan = selecionar(mapa_falso(self.pedidos[1:]), self.eventos, "circuito_a")
        self.assertEqual(faltan, self.pedidos[:1])
        self.assertEqual(len(datos["rotas"]), len(self.pedidos) - 1)

    def test_admite_varias_lineas_para_el_mismo_tramo(self):
        primero = self.pedidos[0]
        mapa = mapa_falso([primero + ":ida", primero.lower() + " :vuelta"])
        datos, _ = selecionar(mapa, self.eventos, "circuito_a")
        self.assertEqual(len(datos["rotas"]), 2)

    def test_un_mapa_sin_nombres_reconocibles_se_dibuja_entero(self):
        mapa = mapa_falso(["Ruta de ida", "Ruta de vuelta"])
        datos, faltan = selecionar(mapa, self.eventos, "circuito_a")
        self.assertIs(datos, mapa)
        self.assertEqual(faltan, self.pedidos)

    def test_solo_marca_los_puntos_donde_empieza_o_acaba_un_tramo(self):
        base = (-8.61, 41.14)
        cerca = (base[0] + 0.0003, base[1])  # a unos 25 m
        lejos = (base[0] + 0.01, base[1])  # a casi 1 km
        mapa = dict(
            zona=[],
            pontos={"Campo": base, "Restaurante": lejos, "Entrada": cerca},
            rotas=[(n, [base, (base[0] + 0.001, base[1] + 0.001), base]) for n in self.pedidos],
        )
        datos, _ = selecionar(mapa, self.eventos, "circuito_a")
        self.assertEqual(set(datos["pontos"]), {"Campo", "Entrada"})

    def test_un_punto_en_mitad_de_un_tramo_no_cuenta(self):
        a, b = (-8.61, 41.14), (-8.60, 41.15)
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        mapa = dict(zona=[], pontos={"Medio": medio}, rotas=[(n, [a, medio, b]) for n in self.pedidos])
        datos, _ = selecionar(mapa, self.eventos, "circuito_a")
        self.assertEqual(datos["pontos"], {})

    def test_no_marca_las_entradas_de_otros_circuitos(self):
        puntos = ["ENTRADA_A", "SALIDA_A", "ENTRADA_B", "SALIDA_C", "Campo"]
        datos, _ = selecionar(mapa_falso(self.pedidos, puntos), self.eventos, "circuito_a")
        self.assertEqual(set(datos["pontos"]), {"Entrada no Porto", "Saída do Porto", "Campo"})

    def test_el_resultado_lleva_textos_legibles_para_la_leyenda(self):
        datos, _ = selecionar(mapa_falso(self.pedidos), self.eventos, "circuito_a")
        self.assertEqual(len(datos["legendas"]), len(datos["rotas"]))
        for texto in datos["legendas"]:
            self.assertIn("→", texto)
            self.assertNotIn("_", texto)
            self.assertNotIn(">", texto)


if __name__ == "__main__":
    unittest.main()


class ParadaAntesDelParking(unittest.TestCase):
    """Si el grupo baja en la ciudad antes de ir al parking, el bus para y luego se marcha.

    Con tiempo libre a la orilla del río no hay parada: el tramo es directo."""

    def _caso(self):
        for circ, hora, manha in itertools.product(CIRCUITOS, ("10:00", "11:30", "15:30"), (True, False)):
            try:
                ev, _ = motor.encaixar(circ, hora, manha)
            except Exception:
                continue
            if "RESTAURANTE>ALFANDEGA" in trocos(ev, circ):
                return ev, circ
        self.skipTest("ningún circuito disponible pasa por RESTAURANTE>ALFANDEGA")

    def _con_parada(self, ev, lugar):
        ev = list(ev)
        i = next(k for k, e in enumerate(ev) if e["txt"].startswith("Almoço"))
        ev.insert(i + 1, {"tipo": "parada", "sub": lugar, "txt": "Largada de passageiros"})
        return ev

    def _kml(self):
        def L(n):
            return n, [(-8.61, 41.14), (-8.60, 41.15)]

        return {
            "rotas": [
                L("RESTAURANTE>ALFANDEGA"),
                L("RESTAURANTE>CAMPO>ALFANDEGA"),
                L("RESTAURANTE>VANDOMA>ALFANDEGA"),
            ],
            "pontos": {},
        }

    def test_sin_parada_el_tramo_es_directo(self):
        ev, circ = self._caso()
        dados, _ = selecionar(self._kml(), ev, circ)
        nombres = [n for n, _ in dados["rotas"]]
        self.assertIn("RESTAURANTE>ALFANDEGA", nombres)
        self.assertFalse(any(n.count(">") == 2 for n in nombres))

    def test_con_parada_usa_la_linea_con_parada(self):
        from porto.trajetos import CAMPO

        ev, circ = self._caso()
        ev = self._con_parada(ev, CAMPO)
        self.assertIn("RESTAURANTE>CAMPO>ALFANDEGA", trocos(ev, circ))
        self.assertNotIn("RESTAURANTE>ALFANDEGA", trocos(ev, circ))
        dados, faltan = selecionar(self._kml(), ev, circ)
        self.assertIn("RESTAURANTE>CAMPO>ALFANDEGA", [n for n, _ in dados["rotas"]])
        self.assertTrue(any("(paragem)" in texto for texto in dados["legendas"]))
