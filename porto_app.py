"""Memórias Descritivas da Zona de Restrição do Porto.

python porto_app.py                    abre a aplicação
python porto_app.py --mapa [F.kml]     desenha só o mapa de um KML
"""

import os
import sys

sys.dont_write_bytecode = True  # no generar __pycache__


def gerar_so_o_mapa(kml=None):
    from porto.mapa import _buscar_kmls, desenhar, ler_kml

    if kml is None:
        achados = _buscar_kmls()
        kml = achados[0] if achados else None
    if not kml:
        print("Nenhum KML encontrado. Usa: python porto_app.py --mapa FICHEIRO.kml")
        sys.exit(1)
    dados = ler_kml(kml)
    out = os.path.splitext(os.path.basename(kml))[0] + "_mapa.png"
    print(f"{kml}: {len(dados['pontos'])} pontos, {len(dados['zona'])} vértices, {len(dados['rotas'])} rotas")
    desenhar(dados, out, titulo="Acessos à Zona de Restrição · Porto")
    print("gerado:", os.path.abspath(out))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--mapa":
        gerar_so_o_mapa(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        import flet as ft

        from porto.ui import main

        if hasattr(ft, "run"):
            ft.run(main)
        else:
            ft.app(target=main)
