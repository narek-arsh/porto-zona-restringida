"""Geração do PDF "Memória descritiva do serviço"."""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Paragraph

from .circuitos import CIRCUITOS
from .motor import encaixar, paragens
from .regras import NA_ZONA, f

PAGE = landscape(A4)
W, H = PAGE
CREAM = colors.HexColor("#FAF8F5")
INK = colors.HexColor("#2B2723")
BODY = colors.HexColor("#4A443C")
MUTED = colors.HexColor("#8A8378")
FAINT = colors.HexColor("#C4BCB0")
RULE = colors.HexColor("#E2DBD1")
PANEL = colors.HexColor("#F2EFE9")
GREEN = (colors.HexColor("#E6F0E8"), colors.HexColor("#4C8A63"), colors.HexColor("#26452F"))
BLUE = (colors.HexColor("#E4EDF4"), colors.HexColor("#3A6E96"), colors.HexColor("#183851"))
AMBER = (colors.HexColor("#F6EEDF"), colors.HexColor("#C08B3E"), colors.HexColor("#4E3714"))
PLUM = (colors.HexColor("#F2E9F0"), colors.HexColor("#9C5C88"), colors.HexColor("#4A2540"))
STEEL = (colors.HexColor("#E7EFF6"), colors.HexColor("#4A7FA8"), colors.HexColor("#1F4059"))


# color por tipo de actividad
def paleta(txt):
    t = txt.lower()
    if "cruzeiro" in t:
        return BLUE
    if "panorâmica" in t or "panoramica" in t:
        return GREEN
    if "pé" in t or "pe" in t and "livre" not in t:
        return STEEL
    if "almoço" in t or "almoco" in t:
        return PLUM
    if "livre" in t:
        return AMBER
    return None


def eventos_para_tl(ev):
    """Convierte eventos do motor -> filas de timeline (t, bloco|parada|transito)."""
    tl = []
    for e in ev:
        if e["tipo"] == "parada":
            saida = "Saída" in e["txt"]
            op = "Saída" if saida else ("Tomada" if "Tomada" in e["txt"] else "Largada")
            fora = saida and e["sub"] not in NA_ZONA
            tl.append(dict(kind="parada", ini=f(e["ini"]), local=e["sub"], op=op, fora=fora))
        elif e["tipo"] == "transito":
            tl.append(
                dict(kind="transito", ini=f(e["ini"]), txt=e["txt"] + (f" · {e['sub']}" if e["sub"] else ""))
            )
        else:
            tl.append(
                dict(
                    kind="bloco",
                    ini=f(e["ini"]),
                    fin=f(e["fim"]),
                    tit=e["txt"],
                    sub=e["sub"],
                    pal=paleta(e["txt"]) or AMBER,
                )
            )
    return tl


def resumo_texto(circuito):
    C = CIRCUITOS[circuito]
    return (
        f"Serviço ocasional com origem e destino em {C['origem']}. Os passageiros realizam uma "
        f"visita panorâmica de autocarro pela cidade, com paragens no <b>Campo dos Mártires da Pátria</b> "
        f"e na <b>Calçada da Vandoma</b>, um cruzeiro no Rio Douro e tempo livre no centro histórico. "
        f"O almoço decorre em {C['almoco_local']}, fora da zona de restrição. O autocarro "
        f"<b>não permanece estacionado</b> no interior da zona."
    )


def chip(c, x, y, txt, fill, fg, size=6.6):
    c.setFont("Helvetica-Bold", size)
    w = c.stringWidth(txt, "Helvetica-Bold", size) + 11
    c.setFillColor(fill)
    c.roundRect(x, y - 1.5, w, 11.5, 5.5, fill=1, stroke=0)
    c.setFillColor(fg)
    c.drawString(x + 5.5, y + 1.8, txt)
    return w


def gerar_pdf(circuito, cruzeiro, dora_manha, path, fim_semana=False):
    ev, avisos = encaixar(circuito, cruzeiro, dora_manha, fim_semana)
    TL = eventos_para_tl(ev)
    PARADAS = [(loc, op, fr) for loc, op, fr in paragens(ev, fim_semana)]
    C = CIRCUITOS[circuito]

    def hm(s):
        h, m = s.split(":")
        return h, m

    def mins(s):
        h, m = s.split(":")
        return int(h) * 60 + int(m)

    c = rl_canvas.Canvas(path, pagesize=PAGE)
    c.setFillColor(CREAM)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    ML, MR, MT = 26 * mm, 26 * mm, 18 * mm
    CW = W - ML - MR

    y = H - MT
    c.setFont("Helvetica", 7.2)
    c.setFillColor(MUTED)
    c.drawString(ML, y, "Z O N A   D E   R E S T R I Ç Ã O   ·   C I R C U I T O S   T U R Í S T I C O S")
    y -= 24
    c.setFont("Times-Bold", 21)
    c.setFillColor(INK)
    c.drawString(ML, y, "Memória descritiva do serviço")
    c.setFont("Helvetica", 9)
    c.setFillColor(MUTED)
    c.drawRightString(ML + CW, y, f"{C['nome']}  ·  cruzeiro {cruzeiro}")
    y -= 16
    c.setStrokeColor(RULE)
    c.setLineWidth(0.7)
    c.line(ML, y, ML + CW, y)

    y -= 14
    st = ParagraphStyle("r", fontName="Helvetica", fontSize=9.2, leading=14.4, textColor=BODY)
    p = Paragraph(resumo_texto(circuito), st)
    _, ph = p.wrap(CW * 0.72, 200)
    p.drawOn(c, ML, y - ph)
    y -= ph + 24

    COL_L = CW * 0.575
    COL_R_X = ML + CW - CW * 0.375
    COL_R = CW * 0.375
    top = y

    c.setFont("Helvetica-Bold", 6.8)
    c.setFillColor(MUTED)
    c.drawString(ML, top, "C R O N O G R A M A")
    ty = top - 16
    RAIL = ML + 34

    # escala dinámica para caber
    total = sum(
        (
            max(24, (mins(r["fin"]) - mins(r["ini"])) * 0.30)
            if r["kind"] == "bloco"
            else (17 if r["kind"] == "parada" else 12)
        )
        + 5
        for r in TL
    )
    disp = ty - (18 * mm)
    SCALE = 0.30 * min(1.0, disp / total) if total else 0.30

    rows = []
    for r in TL:
        if r["kind"] == "bloco":
            d = mins(r["fin"]) - mins(r["ini"])
            h = max(22, d * SCALE)
        else:
            h = 17 if r["kind"] == "parada" else 12
            d = 0
        rows.append((r, h, d))

    c.setStrokeColor(RULE)
    c.setLineWidth(0.6)
    c.line(RAIL, ty - sum(h + 5 for _, h, _ in rows) + 5 + 6, RAIL, ty - 4)

    for r, h, d in rows:
        ty -= h
        c.setFont("Helvetica", 7.2)
        c.setFillColor(MUTED)
        c.drawRightString(RAIL - 9, ty + h - 8, r["ini"] + "h")
        if r["kind"] == "parada":
            c.setFillColor(INK)
            c.circle(RAIL, ty + h - 6.5, 3.0, fill=1, stroke=0)
            x = RAIL + 11
            c.setFont("Helvetica-Bold", 8.8)
            c.setFillColor(INK)
            c.drawString(x, ty + h - 9.5, r["local"])
            x += c.stringWidth(r["local"], "Helvetica-Bold", 8.8) + 8
            if r.get("fora"):
                chip(c, x, ty + h - 12, r["op"].upper(), PANEL, MUTED)
            else:
                chip(c, x, ty + h - 12, r["op"].upper(), INK, CREAM)
        elif r["kind"] == "transito":
            c.setFillColor(FAINT)
            c.circle(RAIL, ty + h - 6, 1.9, fill=1, stroke=0)
            c.setFont("Helvetica", 7.4)
            c.setFillColor(MUTED)
            c.drawString(RAIL + 11, ty + h - 8.5, r["txt"])
        else:
            bg, ac, fg = r["pal"]
            x = RAIL + 11
            w = ML + COL_L - x
            c.setFillColor(bg)
            c.roundRect(x, ty, w, h, 4, fill=1, stroke=0)
            c.setFillColor(ac)
            c.roundRect(x, ty, 2.4, h, 1.2, fill=1, stroke=0)
            c.setFont("Helvetica-Bold", 8.6)
            c.setFillColor(fg)
            c.drawString(x + 11, ty + h - 12.5, r["tit"])
            if r["sub"]:
                c.setFont("Helvetica", 7.2)
                c.setFillColor(ac)
                c.drawString(x + 11, ty + h - 21.5, r["sub"])
            if d:
                c.setFont("Helvetica", 7.2)
                c.setFillColor(ac)
                c.drawRightString(x + w - 11, ty + 6.5, f"{d} min")
        ty -= 5

    c.setFont("Helvetica-Bold", 6.8)
    c.setFillColor(MUTED)
    c.drawString(COL_R_X, top, "P A R A G E N S   S O L I C I T A D A S")
    ph_box = 34 + len(PARADAS) * 44
    by = top - 16 - ph_box
    c.setFillColor(PANEL)
    c.roundRect(COL_R_X, by, COL_R, ph_box, 6, fill=1, stroke=0)
    iy = by + ph_box - 26
    for i, (local, op, franja) in enumerate(PARADAS, 1):
        c.setFillColor(INK)
        c.circle(COL_R_X + 22, iy + 4, 7.4, fill=1, stroke=0)
        c.setFillColor(CREAM)
        c.setFont("Helvetica-Bold", 7.2)
        c.drawCentredString(COL_R_X + 22, iy + 1.5, str(i))
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 9.4)
        c.drawString(COL_R_X + 38, iy + 6, local)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7.6)
        c.drawString(COL_R_X + 38, iy - 6, op)
        c.setFillColor(INK)
        c.setFont("Helvetica", 9.2)
        c.drawRightString(COL_R_X + COL_R - 16, iy + 6, franja)
        iy -= 44
        if i < len(PARADAS):
            c.setStrokeColor(RULE)
            c.setLineWidth(0.5)
            c.line(COL_R_X + 38, iy + 26, COL_R_X + COL_R - 16, iy + 26)

    ny = by - 14
    if avisos:
        c.setFont("Helvetica-Bold", 6.8)
        c.setFillColor(MUTED)
        c.drawString(COL_R_X, ny, "N O T A S")
        ny -= 12
        ns = ParagraphStyle("n", fontName="Helvetica", fontSize=7.4, leading=11, textColor=MUTED)
        for a in avisos:
            pa = Paragraph("· " + a, ns)
            _, ah = pa.wrap(COL_R, 60)
            pa.drawOn(c, COL_R_X, ny - ah)
            ny -= ah + 4

    c.showPage()
    c.save()
    return path, avisos
