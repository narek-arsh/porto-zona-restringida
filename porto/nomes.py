"""Nombres legibles de lugares y tramos.

Las claves del KML (CAMPO, ENTRADA_LM, CAMPO>VANDOMA:visita...) son lo que lee el
programa. Aquí se traducen a texto para quien mira el mapa (portugués, es el idioma
del ayuntamiento) o el KML (español).
"""

import re
import unicodedata

LUGARES = {
    "CAMPO": {"pt": "Campo dos Mártires da Pátria", "es": "Campo dos Mártires da Pátria"},
    "VANDOMA": {"pt": "Calçada de Vandoma", "es": "Calçada de Vandoma"},
    "ALFANDEGA": {"pt": "Parking Alfândegas", "es": "Parking Alfândegas"},
    "RESTAURANTE": {"pt": "Restaurante", "es": "Restaurante"},
}
ENTRADA = {"pt": "Entrada no Porto", "es": "Entrada a Oporto"}
SALIDA = {"pt": "Saída do Porto", "es": "Salida de Oporto"}
SALIDA_PANORAMICA = {"pt": "Saída para a visita panorâmica", "es": "Salida para la visita panorámica"}
REENTRADA = {"pt": "Reentrada no Porto", "es": "Reentrada en Oporto"}

SUFIJOS = {
    "visita": {"pt": "com visita panorâmica", "es": "con visita panorámica: sale de Oporto y reentra"},
    "directo": {"pt": "direto", "es": "directo, sin visita"},
    "panoramica": {"pt": "saída para a visita panorâmica", "es": "salida para la visita panorámica"},
    "reentrada": {"pt": "reentrada no Porto", "es": "reentrada en Oporto"},
}


def _sem_acentos(texto):
    return unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower()


def lugar(clave, idioma="pt"):
    """'ENTRADA_LM' -> 'Entrada no Porto'; 'CAMPO' -> 'Campo dos Mártires da Pátria'."""
    c = clave.strip().upper()
    if c.startswith("ENTRADA_"):
        return ENTRADA[idioma]
    if c.startswith("SALIDA_"):
        return SALIDA[idioma]
    return LUGARES.get(c, {}).get(idioma, clave)


def troco(clave, idioma="pt"):
    """'RESTAURANTE>VANDOMA:visita' -> 'Restaurante → Calçada de Vandoma (com visita panorâmica)'."""
    par, _, sufixo = clave.partition(":")
    if ">" not in par:
        return clave
    lugares = [lugar(x, idioma) for x in par.split(">")]
    meio = {"pt": " (paragem)", "es": " (parada)"}[idioma]
    lugares[1:-1] = [x + meio for x in lugares[1:-1]]
    texto = " → ".join(lugares)
    sufixo = sufixo.strip().lower()
    if sufixo:
        for chave, textos in SUFIJOS.items():
            if sufixo.startswith(chave[:5]):
                return f"{texto} ({textos[idioma]})"
        return f"{texto} ({sufixo})"
    return texto


def ponto(nome, idioma="pt"):
    """Nombre para mostrar de un punto del KML; los que no conoce los deja como están."""
    n = nome.strip().upper()
    if n.startswith(("ENTRADA_", "SALIDA_")):
        return lugar(nome, idioma)
    limpio = _sem_acentos(nome)
    if re.search(r"pan\w*amica", limpio):
        return SALIDA_PANORAMICA[idioma]
    if re.search(r"reentrada", limpio):
        return REENTRADA[idioma]
    return nome
