"""Mapa de acessos: lê KML/KMZ e desenha as rotas sobre o mapa da cidade."""

import io
import math
import os
import xml.etree.ElementTree as ET

from .config import KML_DIR

NS = {"k": "http://www.opengis.net/kml/2.2"}
K = "{http://www.opengis.net/kml/2.2}"

# Fundo: OpenStreetMap (sem chave; uso moderado, com User-Agent identificado).
# Antes usava-se o CARTO Positron, que passou a exigir chave.
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
TILE_ATTR = "© OpenStreetMap contributors"
TILE_SIZE = 256
USER_AGENT = "MemoriasPorto/1.0 (uso interno)"


# ---------------------------------------------------------------- KML
def _coords(el):
    txt = el.find(".//k:coordinates", NS).text.strip()
    out = []
    for tok in txt.split():
        p = tok.split(",")
        out.append((float(p[0]), float(p[1])))  # (lon, lat)
    return out


def ler_kml(path):
    """Aceita .kml ou .kmz (que é um zip com doc.kml dentro)."""
    if str(path).lower().endswith(".kmz"):
        import zipfile

        with zipfile.ZipFile(path) as z:
            nome = next(n for n in z.namelist() if n.lower().endswith(".kml"))
            with z.open(nome) as fh:
                root = ET.parse(fh).getroot()
    else:
        root = ET.parse(path).getroot()
    pontos: dict = {}
    zona, rotas = [], []
    for pm in root.iter(K + "Placemark"):
        nm = pm.find("k:name", NS)
        nome = (nm.text if nm is not None else None) or "?"
        if pm.find(".//k:Polygon", NS) is not None:
            zona = _coords(pm.find(".//k:Polygon", NS))
        elif pm.find(".//k:LineString", NS) is not None:
            rotas.append((nome, _coords(pm.find(".//k:LineString", NS))))
        elif pm.find(".//k:Point", NS) is not None:
            pontos.setdefault(nome, _coords(pm.find(".//k:Point", NS))[0])
    return dict(pontos=pontos, zona=zona, rotas=rotas)


# ---------------------------------------------------------------- Web Mercator
def _deg2num(lon, lat, z):
    n = 2.0**z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def _merc_y(lat):
    """Latitude -> coordenada y de Mercator, na mesma escala (graus) que a longitude,
    para que um grau em x e um em y ocupem o mesmo espaço no desenho."""
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def _zoom_para(bbox, largura_px=1800):
    lon_min, lat_min, lon_max, lat_max = bbox
    for z in range(18, 8, -1):
        x0, _ = _deg2num(lon_min, lat_max, z)
        x1, _ = _deg2num(lon_max, lat_min, z)
        if (x1 - x0) * TILE_SIZE <= largura_px * 1.5:
            return z
    return 13


def _mosaico(bbox, z):
    import requests
    from PIL import Image

    lon_min, lat_min, lon_max, lat_max = bbox
    x0f, y0f = _deg2num(lon_min, lat_max, z)
    x1f, y1f = _deg2num(lon_max, lat_min, z)
    x0, y0, x1, y1 = int(x0f), int(y0f), int(x1f), int(y1f)

    img = Image.new("RGB", ((x1 - x0 + 1) * TILE_SIZE, (y1 - y0 + 1) * TILE_SIZE), "#f5f3f0")
    ses = requests.Session()
    ses.headers.update({"User-Agent": USER_AGENT})
    falhas = 0
    for xt in range(x0, x1 + 1):
        for yt in range(y0, y1 + 1):
            try:
                r = ses.get(TILE_URL.format(z=z, x=xt, y=yt), timeout=15)
                r.raise_for_status()
                img.paste(
                    Image.open(io.BytesIO(r.content)).convert("RGB"),
                    ((xt - x0) * TILE_SIZE, (yt - y0) * TILE_SIZE),
                )
            except Exception:
                falhas += 1
    if falhas:
        print(f"   aviso: {falhas} tiles falharam")
    n = 2.0**z
    lon_a = x0 / n * 360.0 - 180.0
    lon_b = (x1 + 1) / n * 360.0 - 180.0

    def lat_de_y(yt):
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yt / n))))

    return img, (lon_a, lon_b, _merc_y(lat_de_y(y1 + 1)), _merc_y(lat_de_y(y0)))


# ---------------------------------------------------------------- geometria
# Só interessam à Câmara: onde se entra/sai da zona e onde se carrega/descarrega.
# O resto (waypoints usados no My Maps para forçar o traçado) não se desenha.
PONTOS_RELEVANTES: tuple[str, ...] = (
    "campo dos mártires",
    "calçada de vandoma",
    "calçada da vandoma",
    "entrada",
    "saída",
    "salida",
    "alfândega",
    "alfandega",
    "restaurante",
    "hotel",
)

try:  # nombres propios (p. ej. un restaurante), definidos fuera del repositorio
    from .circuitos_local import PONTOS_EXTRA

    PONTOS_RELEVANTES += tuple(PONTOS_EXTRA)
except ImportError:
    pass


def _relevante(nome):
    n = nome.lower()
    return any(chave in n for chave in PONTOS_RELEVANTES)


PALETA = [
    "#1B62A5",
    "#C0392B",
    "#1E8449",
    "#8E44AD",
    "#D68910",
    "#16A085",
    "#CB4335",
    "#2E4053",
    "#AF7AC5",
    "#117864",
]


def _desloca(pts, metros, lat0):
    """Desloca a polilinha 'metros' perpendicularmente à sua direção.

    Truque de mapa de metro: cada rota inteira sai uns metros para o lado, por
    isso onde coincidem veem-se paralelas. Onde não coincidem, a linha fica a
    poucos metros da rua real — à escala do mapa não se nota.
    """
    if metros == 0 or len(pts) < 2:
        return pts
    # graus por metro nesta latitude
    dlat = 1.0 / 111320.0
    dlon = 1.0 / (111320.0 * math.cos(math.radians(lat0)))
    out = []
    for i, (x, y) in enumerate(pts):
        # direção local (média entre o segmento anterior e o seguinte)
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == len(pts) - 1:
            dx, dy = x - pts[-2][0], y - pts[-2][1]
        else:
            dx = pts[i + 1][0] - pts[i - 1][0]
            dy = pts[i + 1][1] - pts[i - 1][1]
        # normalizar em metros
        mx, my = dx / dlon, dy / dlat
        n = math.hypot(mx, my)
        if n == 0:
            out.append((x, y))
            continue
        # perpendicular (roda 90°)
        px, py = -my / n, mx / n
        out.append((x + px * metros * dlon, y + py * metros * dlat))
    return out


def _retidao(pts, i, janela=6):
    """0 = curva fechada, 1 = reta. Mede quanto muda a direção à volta de i."""
    a = max(0, i - janela)
    b = min(len(pts) - 1, i + janela)
    if b - a < 2:
        return 0.0
    vx, vy = pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]
    reta = math.hypot(vx, vy)
    andado = sum(math.hypot(pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]) for j in range(a, b))
    return reta / andado if andado else 0.0


def _setas(ax, pts, cor, Y, n=3, size=15):
    """Setas de direção em troços retos, com contorno branco."""
    import matplotlib.patheffects as pe

    if len(pts) < 8:
        return
    margem = max(3, len(pts) // 12)
    # candidatos repartidos, mas empurrados para onde a rota é reta
    for k in range(1, n + 1):
        alvo = int(len(pts) * k / (n + 1))
        melhor, melhor_r = None, -1
        for i in range(max(margem, alvo - len(pts) // 8), min(len(pts) - margem, alvo + len(pts) // 8)):
            r = _retidao(pts, i)
            if r > melhor_r:
                melhor_r, melhor = r, i
        if melhor is None or melhor_r < 0.9:  # não há troço reto: não desenha
            continue
        i = melhor
        d = max(2, len(pts) // 40)
        x0, y0 = pts[max(0, i - d)]
        x1, y1 = pts[min(len(pts) - 1, i + d)]
        ax.annotate(
            "",
            xy=(x1, Y(y1)),
            xytext=(x0, Y(y0)),
            zorder=8,
            arrowprops=dict(
                arrowstyle="-|>,head_width=.3,head_length=.6",
                color=cor,
                lw=1.6,
                shrinkA=0,
                shrinkB=0,
                mutation_scale=size,
                path_effects=[pe.withStroke(linewidth=3.4, foreground="white")],
            ),
        )


def _mais_perto(pt, pontos, limite_m=90, so_relevantes=True):
    """Nome do ponto conhecido mais próximo de pt (ou None).
    Ignora waypoints (moradas usadas no My Maps para forçar o traçado)."""
    melhor, dmin = None, 1e9
    for nome, (lon, lat) in pontos.items():
        if so_relevantes and not _relevante(nome):
            continue
        dx = (pt[0] - lon) * 111320 * math.cos(math.radians(lat))
        dy = (pt[1] - lat) * 111320
        d = math.hypot(dx, dy)
        if d < dmin:
            dmin, melhor = d, nome
    return melhor if dmin <= limite_m else None


def rotula_rota(pts, pontos):
    """'Campo dos Mártires da Pátria → Calçada da Vandoma', a partir dos extremos."""
    a = _mais_perto(pts[0], pontos)
    b = _mais_perto(pts[-1], pontos)
    if a and b:
        return f"{a} → {b}"
    return None


def _coloca_rotulos(ax, pontos_desenhar, rotas_pts, Y, raio=34):
    """Escolhe onde pôr cada etiqueta: testa direções à volta do ponto e fica
    com a que menos pisa traçados e outras etiquetas. Liga com uma linha fina."""

    # tudo em coordenadas de ecrã (pontos), para medir distâncias reais
    def tela(x, y):
        return ax.transData.transform((x, Y(y)))

    # amostra dos traçados, para medir quanto uma etiqueta os pisa
    amostra: list = []
    for pts in rotas_pts:
        salto = max(1, len(pts) // 60)
        amostra.extend(tela(p[0], p[1]) for p in pts[::salto])

    colocados: list = []  # caixas já postas, em coordenadas de ecrã
    DIRS = [
        (1, 0.55),
        (1, -0.55),
        (-1, 0.55),
        (-1, -0.55),
        (1, 0),
        (-1, 0),
        (0, 1),
        (0, -1),
        (0.6, 1),
        (-0.6, 1),
        (0.6, -1),
        (-0.6, -1),
    ]

    for nome, (lon, lat) in pontos_desenhar:
        px, py = tela(lon, lat)
        larg = 7.0 * len(nome) + 12  # largura aproximada da caixa
        alt = 15.0
        melhor, melhor_custo = DIRS[0], 1e18
        for dx, dy in DIRS:
            n = math.hypot(dx, dy)
            cx = px + dx / n * (raio + larg / 2)
            cy = py + dy / n * (raio + alt / 2)
            custo = 0.0
            # penaliza traçados por baixo da caixa
            for ax_, ay_ in amostra:
                if abs(ax_ - cx) < larg / 2 + 6 and abs(ay_ - cy) < alt / 2 + 6:
                    custo += 40
            # penaliza sobreposição com etiquetas já postas
            for ox, oy, ol, oa in colocados:
                if abs(ox - cx) < (ol + larg) / 2 + 4 and abs(oy - cy) < (oa + alt) / 2 + 4:
                    custo += 300
            custo += 0.5 * (dx < 0)  # ligeira preferência pela direita
            if custo < melhor_custo:
                melhor_custo, melhor = custo, (dx, dy)

        dx, dy = melhor
        n = math.hypot(dx, dy)
        cx = px + dx / n * (raio + larg / 2)
        cy = py + dy / n * (raio + alt / 2)
        colocados.append((cx, cy, larg, alt))

        # de volta a coordenadas de dados
        inv = ax.transData.inverted()
        tx, ty = inv.transform((cx, cy))
        ax.annotate(
            nome,
            xy=(lon, Y(lat)),
            xytext=(tx, ty),
            ha="center",
            va="center",
            fontsize=8,
            color="#2B2723",
            zorder=9,
            bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#C9C1B4", lw=0.8, alpha=0.97),
            arrowprops=dict(
                arrowstyle="-", color="#9A9284", lw=0.9, shrinkA=2, shrinkB=6, connectionstyle="arc3,rad=0"
            ),
        )


# ---------------------------------------------------------------- render
def desenhar(
    dados,
    path_png,
    titulo="",
    rotas_incluir=None,
    com_fundo=True,
    dpi=200,
    separacao=7,
    setas=3,
    legenda=True,
    so_relevantes=True,
):
    """separacao: metros entre linhas paralelas (efeito metro). 0 = desligado.
    setas: nº de setas de direção por rota.  legenda: caixa com as rotas.
    so_relevantes: desenha apenas entradas/saídas e paragens (esconde waypoints)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly

    CREAM, INK = "#FAF8F5", "#2B2723"
    ZONA_FILL, ZONA_EDGE = "#C0392B", "#A5321F"
    HALO = "#FFFFFF"

    zona = dados["zona"]
    rotas = dados["rotas"]
    if rotas_incluir is not None:
        rotas = [r for r in rotas if any(s in r[0] for s in rotas_incluir)]

    todos = list(zona) + [p for _, pts in rotas for p in pts] + list(dados["pontos"].values())
    lons = [p[0] for p in todos]
    lats = [p[1] for p in todos]
    mlon = (max(lons) - min(lons)) * 0.08
    mlat = (max(lats) - min(lats)) * 0.08
    bbox = (min(lons) - mlon, min(lats) - mlat, max(lons) + mlon, max(lats) + mlat)

    # a figura tem a proporção do próprio mapa (nada de esticar): a altura sai da largura
    proporcao = (_merc_y(bbox[3]) - _merc_y(bbox[1])) / (bbox[2] - bbox[0])
    largura = 12
    altura = min(max(largura * proporcao, 5), 14) + 1.2  # + título e margens
    fig, ax = plt.subplots(figsize=(largura, altura))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)

    if com_fundo:
        try:
            z = _zoom_para(bbox)
            print(f"   a descarregar mosaico (zoom {z})…")
            img, ext = _mosaico(bbox, z)
            ax.imshow(img, extent=ext, aspect="equal", zorder=0, interpolation="bilinear")
            ax.text(
                0.995,
                0.008,
                TILE_ATTR,
                transform=ax.transAxes,
                ha="right",
                fontsize=6.5,
                color="#555",
                zorder=9,
                bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.75),
            )
        except Exception as e:
            print(f"   sem fundo ({e}) — só geometria")
            com_fundo = False

    Y = _merc_y

    if zona:
        ax.add_patch(
            MPoly(
                [(p[0], Y(p[1])) for p in zona],
                closed=True,
                facecolor=ZONA_FILL,
                edgecolor=ZONA_EDGE,
                lw=2.0,
                alpha=0.25,
                zorder=2,
            )
        )

    # -------- rotas: cor própria, deslocamento tipo metro, setas
    lat0 = sum(lats) / len(lats)
    n = len(rotas)
    for i, (nome, pts) in enumerate(rotas):
        cor = PALETA[i % len(PALETA)]
        # cada rota sai para o lado: ...-6, -3, 0, +3, +6 metros
        desvio = (i - (n - 1) / 2.0) * separacao
        p = _desloca(pts, desvio, lat0)
        xs = [q[0] for q in p]
        ys = [Y(q[1]) for q in p]
        ax.plot(xs, ys, color=HALO, lw=5.2, solid_capstyle="round", zorder=3, alpha=0.9)
        legendas = dados.get("legendas")
        rot = legendas[i] if legendas else (rotula_rota(pts, dados["pontos"]) or nome)
        ax.plot(xs, ys, color=cor, lw=2.8, solid_capstyle="round", zorder=4, label=f"{i + 1}.  {rot}")
        _setas(ax, p, cor, Y, n=setas)

    a_desenhar = [(n, c) for n, c in dados["pontos"].items() if not (so_relevantes and not _relevante(n))]
    for nome, (lon, lat) in a_desenhar:
        dentro = _dentro(lon, lat, zona)
        ax.plot(lon, Y(lat), "o", ms=10, mfc=(INK if dentro else "white"), mec=INK, mew=1.8, zorder=6)

    ax.set_xlim(bbox[0], bbox[2])
    ax.set_ylim(Y(bbox[1]), Y(bbox[3]))
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # etiquetas: já com os limites fixados, para o cálculo em ecrã ser válido
    fig.canvas.draw()
    _coloca_rotulos(
        ax,
        a_desenhar,
        [_desloca(p, (i - (n - 1) / 2.0) * separacao, lat0) for i, (_, p) in enumerate(rotas)],
        Y,
    )
    if titulo:
        ax.set_title(titulo, fontsize=15, color=INK, loc="left", pad=12, fontweight="bold")

    if legenda and rotas:
        leg = ax.legend(
            loc="upper left",
            fontsize=7.5,
            framealpha=0.94,
            facecolor="white",
            edgecolor="#D8D0C4",
            borderpad=0.8,
            labelspacing=0.7,
            handlelength=2.4,
        )
        leg.set_zorder(10)
        for t in leg.get_texts():
            t.set_color(INK)

    fig.tight_layout()
    fig.savefig(path_png, dpi=dpi, facecolor=CREAM, bbox_inches="tight")
    plt.close(fig)
    return path_png


def _dentro(lon, lat, poly):
    if not poly:
        return False
    d = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > lat) != (y2 > lat):
            if lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                d = not d
    return d


def _buscar_kmls():
    """Busca KML/KMZ en la carpeta KML, junto al script (no en el cwd,
    que con Flet puede ser otra)."""
    import glob as _gl

    base = list(_gl.glob(os.path.join(KML_DIR, "*.kml")) + _gl.glob(os.path.join(KML_DIR, "*.kmz")))
    return sorted(os.path.abspath(p) for p in base)


# ===========================================================================
# MAPA: integração com o motor
