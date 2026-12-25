"""Que troços do mapa correspondem a um itinerário.

Cada linha do KML chama-se ORIGEM>DESTINO (p. ex. ALFANDEGA>CAMPO). Pode haver
várias para o mesmo par, com um sufixo depois de dois pontos (CAMPO>VANDOMA:ida,
CAMPO>VANDOMA:regresso). As entradas e saídas da zona são próprias de cada
circuito: ENTRADA_<codigo> e SALIDA_<codigo>.

Os troços que chegam a Vandoma têm duas versões: ``:directo`` e ``:visita`` (esta
inclui a panorâmica, com saída e reentrada na cidade). Uma linha sem esses
sufixos vale para as duas.
Só se marcam os pontos onde começa ou acaba algum dos troços desenhados.
O resultado leva textos legíveis (``legendas`` e nomes dos pontos), ver nomes.py.
"""

import math

from .circuitos import CIRCUITOS
from .nomes import ponto, troco
from .regras import ALFANDEGA, CAMPO, VANDOMA

LUGARES = {CAMPO: "CAMPO", VANDOMA: "VANDOMA", ALFANDEGA: "ALFANDEGA"}


def _percursos(eventos, circuito):
    """Como `cadeias`, mas cada lugar leva um aviso: True se o troço que chega
    até ele inclui a visita panorâmica (sai da cidade e volta a entrar)."""
    C = CIRCUITOS[circuito]
    entrada, saida = f"ENTRADA_{C['codigo']}", f"SALIDA_{C['codigo']}"
    partes, atual, panoramica = [], [(entrada, False)], False

    def passa(lugar):
        nonlocal panoramica
        com_visita = panoramica and lugar == "VANDOMA"
        if atual[-1][0] != lugar:
            atual.append((lugar, com_visita))
            panoramica = panoramica and not com_visita

    for e in eventos:
        texto = e["txt"]
        if e["tipo"] == "parada":
            passa(LUGARES.get(e["sub"], e["sub"]))
            if texto.startswith("Largada"):
                # o grupo fica em tempo livre: o autocarro não espera na zona, vai para o parque
                passa("ALFANDEGA")
        elif texto.startswith("Visita panorâmica"):
            panoramica = True
        elif texto.startswith(("Chegada e desembarque", "Regresso ao autocarro")):
            passa("ALFANDEGA")
        elif texto.startswith("Almoço"):
            if C["almoco_fora_porto"]:
                passa(saida)
                partes.append(atual)
                atual = [(entrada, False)]
            else:
                passa("RESTAURANTE")
    passa(saida)
    partes.append(atual)
    # um dia que começa ou acaba no almoço não tem entrada nem saída vazias
    return [p for p in partes if [lugar for lugar, _ in p] != [entrada, saida]]


def cadeias(eventos, circuito):
    """Listas de lugares percorridos pelo autocarro, por ordem.

    Há mais de uma quando o grupo sai do Porto para almoçar e volta a entrar.
    """
    return [[lugar for lugar, _ in p] for p in _percursos(eventos, circuito)]


def trocos(eventos, circuito):
    """Nomes dos troços do itinerário, por ordem e sem repetir.

    Os que chegam a Vandoma levam sufixo: ``:visita`` se incluem a panorâmica
    (saída e reentrada) e ``:directo`` se vão direitos.
    """
    nomes = []
    for p in _percursos(eventos, circuito):
        i = 0
        while i < len(p) - 1:
            a, (b, visita) = p[i][0], p[i + 1]
            # com paragem pelo meio (o grupo desce na cidade e o autocarro segue para o parque);
            # se o troço até à paragem leva a visita panorâmica, vai à parte (RESTAURANTE>VANDOMA:visita)
            if (
                a == "RESTAURANTE"
                and b in PARAGENS
                and not visita
                and i + 2 < len(p)
                and p[i + 2][0] == "ALFANDEGA"
            ):
                nomes.append(f"RESTAURANTE>{b}>ALFANDEGA")
                i += 2
                continue
            sufixo = (":visita" if visita else ":directo") if b == "VANDOMA" else ""
            nomes.append(f"{a}>{b}{sufixo}")
            i += 1
    return list(dict.fromkeys(nomes))


PARAGENS = ("CAMPO", "VANDOMA")


def _usado(ponto, rotas, limite_m=90):
    """True se o ponto está a menos de `limite_m` do início ou do fim de alguma rota."""
    lon, lat = ponto
    for _, pts in rotas:
        for x, y in (pts[0], pts[-1]):
            dx = (x - lon) * 111320 * math.cos(math.radians(lat))
            dy = (y - lat) * 111320
            if math.hypot(dx, dy) <= limite_m:
                return True
    return False


def _par(nome):
    """'campo > vandoma :ida' -> 'CAMPO>VANDOMA'"""
    return nome.split(":")[0].replace(" ", "").upper()


def _familia(nome):
    """'visita' / 'directo' segundo o sufixo; None se não diz nada (vale para os dois)."""
    sufixo = nome.partition(":")[2].strip().lower()
    if sufixo.startswith(("direct", "direto")):
        return "directo"
    if sufixo.startswith(("visita", "panor", "reentr")):
        return "visita"
    return None


def _serve(linha, pedido):
    quer = _familia(pedido)
    return quer is None or _familia(linha) in (None, quer)


def _de_outro_circuito(ponto, codigo):
    nome = ponto.strip().upper()
    return nome.startswith(("ENTRADA_", "SALIDA_")) and not nome.endswith("_" + codigo.upper())


def selecionar(dados, eventos, circuito):
    """Devolve (dados_do_itinerario, troços_em_falta).

    Se o KML não tiver nenhuma linha com nomes ORIGEM>DESTINO que sirva, devolve
    os dados tal como estão (desenha tudo, como antes) e a lista completa em falta.
    """
    pedidos = trocos(eventos, circuito)
    rotas, faltam = [], []
    for pedido in pedidos:
        achadas: list = []
        if not achadas:
            achadas = [r for r in dados["rotas"] if _par(r[0]) == _par(pedido) and _serve(r[0], pedido)]
        if achadas:
            rotas.extend(achadas)
        else:
            faltam.append(pedido)
    if not rotas:
        return dados, faltam
    codigo = CIRCUITOS[circuito]["codigo"]
    pontos = {
        n: p for n, p in dados["pontos"].items() if not _de_outro_circuito(n, codigo) and _usado(p, rotas)
    }
    # lo que ve quien mira el mapa: textos legibles en vez de las claves del KML
    return dict(
        dados,
        rotas=rotas,
        legendas=[troco(n, "pt") for n, _ in rotas],
        pontos={ponto(n, "pt"): c for n, c in pontos.items()},
    ), faltam
