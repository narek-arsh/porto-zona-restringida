"""O que os botões fazem, sem nada de interface.

`r` é o resultado calculado: circ, hora, dm (visita antes do almoço), fds, ev, ps.
"""

import os

from .circuitos import CIRCUITOS
from .mapa import desenhar, ler_kml
from .memoria_pdf import gerar_pdf
from .trajetos import selecionar


def nome_base(prefixo, r):
    return f"{prefixo}_{r['circ']}_{r['hora'].replace(':', '')}_{'m' if r['dm'] else 't'}"


def gerar_memoria(r, caminho_saida):
    destino = caminho_saida(nome_base("memoria", r))
    return gerar_pdf(r["circ"], r["hora"], r["dm"], destino, r["fds"])[0]


def gerar_mapa_itinerario(r, kml, caminho_saida, com_fundo=True):
    """Desenha só os troços do itinerário. Devolve (png, troços_em_falta)."""
    png = caminho_saida(nome_base("mapa", r)).replace(".pdf", ".png")
    dados, faltam = selecionar(ler_kml(kml), r["ev"], r["circ"])
    lado = "antes do almoço" if r["dm"] else "depois do almoço"
    titulo = f"{CIRCUITOS[r['circ']]['nome']} · cruzeiro {r['hora']} · visita {lado}"
    desenhar(dados, png, titulo=titulo, com_fundo=com_fundo)
    return png, faltam


def gerar_mapa_pdf(r, kml, caminho_saida, com_fundo=True):
    """O mapa do itinerário em PDF, que é o que pede o formulário. Devolve (pdf, troços_em_falta)."""
    from PIL import Image

    png, faltam = gerar_mapa_itinerario(r, kml, caminho_saida, com_fundo)
    pdf = os.path.splitext(png)[0] + ".pdf"
    with Image.open(png) as imagem:
        imagem.convert("RGB").save(pdf, resolution=200)
    return pdf, faltam
