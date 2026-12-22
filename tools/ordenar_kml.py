"""Ordena un KML en capas que se entiendan al abrirlo (Google Earth, My Maps...).

    python tools/ordenar_kml.py KML/Mapa.kml             # reescribe el mismo archivo
    python tools/ordenar_kml.py KML/Mapa.kml salida.kml  # o lo guarda aparte

No cambia ninguna coordenada ni ningún nombre de línea (el programa lee esos
nombres: ORIGEN>DESTINO). Lo que hace:
  · agrupa en capas: lugares y zona, tramos comunes y, por circuito, entradas y salidas;
  · quita los puntos repetidos y arregla los nombres con erratas;
  · añade a cada tramo y punto una descripción en español;
  · da un color a cada capa. Se puede ejecutar varias veces: el resultado es el mismo.
"""

import copy
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from porto.circuitos import CIRCUITOS  # noqa: E402
from porto.nomes import ponto, troco  # noqa: E402

NS = "http://www.opengis.net/kml/2.2"
K = "{%s}" % NS
ET.register_namespace("", NS)

# color KML = aabbggrr
COLORES = ["ffa5621b", "ff2b39c0", "ff49841e", "ffad448e", "ff0e89d6", "ff9b8a16"]
CAPA_LUGARES = "1. Lugares y zona restringida"
CAPA_COMUNES = "2. Tramos dentro de Oporto (comunes a todos los circuitos)"


def _hijo(padre, etiqueta, texto=None):
    e = ET.SubElement(padre, K + etiqueta)
    if texto is not None:
        e.text = texto
    return e


def _codigo(nombre):
    """'ENTRADA_LM>CAMPO' -> 'LM'; 'CAMPO>VANDOMA:visita' -> None."""
    for parte in nombre.split(":")[0].split(">"):
        p = parte.strip().upper()
        if p.startswith(("ENTRADA_", "SALIDA_")):
            return p.split("_", 1)[1]
    return None


def _nombre_circuito(codigo):
    for c in CIRCUITOS.values():
        if c["codigo"].upper() == codigo.upper():
            return c["nome"]
    return f"Circuito {codigo}"


def _estilo(doc, ident, color, ancho=4):
    s = _hijo(doc, "Style")
    s.set("id", ident)
    ls = _hijo(s, "LineStyle")
    _hijo(ls, "color", color)
    _hijo(ls, "width", str(ancho))


def _lugar(carpeta, nombre, coords, descripcion):
    pm = _hijo(carpeta, "Placemark")
    _hijo(pm, "name", nombre)
    if descripcion:
        _hijo(pm, "description", descripcion)
    _hijo(_hijo(pm, "Point"), "coordinates", coords)


def leer(origen):
    raiz = ET.parse(origen).getroot()
    zona, puntos, lineas = None, {}, {}
    for pm in raiz.iter(K + "Placemark"):
        nombre = (pm.findtext(K + "name") or "").strip()
        if pm.find(".//" + K + "Polygon") is not None:
            zona = zona or pm
        elif pm.find(".//" + K + "LineString") is not None:
            lineas.setdefault(nombre, pm.find(".//" + K + "LineString").findtext(K + "coordinates"))
        elif pm.find(".//" + K + "Point") is not None:
            puntos.setdefault(nombre, pm.find(".//" + K + "Point").findtext(K + "coordinates").strip())
    return zona, puntos, lineas


def ordenar(origen, destino):
    zona, puntos, lineas = leer(origen)
    raiz = ET.Element(K + "kml")
    doc = _hijo(raiz, "Document")
    _hijo(doc, "name", "Oporto · accesos a la zona restringida")
    _hijo(
        doc,
        "description",
        "Cada línea se llama ORIGEN>DESTINO; el programa lee ese nombre. Los tramos que llegan a "
        "VANDOMA acaban en :directo (sin visita) o :visita (con salida y reentrada).",
    )

    grupos = {None: []}
    for nombre in sorted(lineas):
        grupos.setdefault(_codigo(nombre), []).append(nombre)
    codigos = [c for c in grupos if c]
    orden = [c["codigo"] for c in CIRCUITOS.values() if c["codigo"] in codigos]
    codigos = orden + sorted(set(codigos) - set(orden))

    _estilo(doc, "comun", COLORES[0])
    for i, c in enumerate(codigos, start=1):
        _estilo(doc, "circuito-" + c, COLORES[i % len(COLORES)])
    if zona is not None:
        s = _hijo(doc, "Style")
        s.set("id", "zona")
        _hijo(_hijo(s, "LineStyle"), "color", "ff1427a5")
        _hijo(_hijo(s, "PolyStyle"), "color", "551427a5")

    capa = _hijo(doc, "Folder")
    _hijo(capa, "name", CAPA_LUGARES)
    if zona is not None:
        z = copy.deepcopy(zona)
        for e in list(z):
            if e.tag in (K + "styleUrl", K + "description", K + "name"):
                z.remove(e)
        z.insert(0, ET.Element(K + "name"))
        z[0].text = "Zona restringida (bajas emisiones)"
        d = ET.Element(K + "description")
        d.text = "Zona donde los autocares solo pueden circular con autorización."
        z.insert(1, d)
        s = ET.Element(K + "styleUrl")
        s.text = "#zona"
        z.insert(2, s)
        capa.append(z)
    for nombre in sorted(puntos, key=lambda n: ponto(n, "es")):
        es_acceso = nombre.upper().startswith(("ENTRADA_", "SALIDA_"))
        desc = None
        if es_acceso:  # el nombre es la clave que lee el programa; se explica en la descripción
            sentido = (
                "por aquí entra el autobús viniendo del hotel"
                if nombre.upper().startswith("ENTRADA_")
                else "por aquí sale el autobús hacia el hotel"
            )
            desc = f"{ponto(nombre, 'es')} · {_nombre_circuito(_codigo(nombre))} ({sentido})"
        _lugar(capa, nombre if es_acceso else ponto(nombre, "es"), puntos[nombre], desc)

    def capa_lineas(titulo, nombres, estilo):
        c = _hijo(doc, "Folder")
        _hijo(c, "name", titulo)
        for nombre in nombres:
            pm = _hijo(c, "Placemark")
            _hijo(pm, "name", nombre)
            _hijo(pm, "description", troco(nombre, "es"))
            _hijo(pm, "styleUrl", "#" + estilo)
            ls = _hijo(pm, "LineString")
            _hijo(ls, "tessellate", "1")
            _hijo(ls, "coordinates", lineas[nombre])

    if grupos[None]:
        capa_lineas(CAPA_COMUNES, grupos[None], "comun")
    for n, c in enumerate(codigos, start=3):
        capa_lineas(f"{n}. {_nombre_circuito(c)} · entradas y salidas", grupos[c], "circuito-" + c)

    ET.indent(raiz)
    ET.ElementTree(raiz).write(destino, encoding="utf-8", xml_declaration=True)
    return len(lineas), len(puntos)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    entrada = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) == 3 else entrada
    lineas_, puntos_ = ordenar(entrada, salida)
    print(f"{salida}: {lineas_} tramos y {puntos_} puntos ordenados")
