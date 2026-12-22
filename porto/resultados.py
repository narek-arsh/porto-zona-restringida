"""Cartões com o resultado: cronograma, paragens, avisos ou motivo do erro."""

from .regras import JANELA_FIN, NA_ZONA, f
from .temas import _compat, cor_bloco


def cartoes(ft, t, escuro, r):
    """Lista de controlos Flet para o resultado `r` com o tema `t`."""
    ICO = getattr(ft, "Icons", None) or ft.icons
    FW = ft.FontWeight
    PAD_SYM, PAD_ONLY, BOR_ALL, ALIGN_CENTER, _ = _compat(ft)
    controlos = []

    def chip_zona(texto, dentro):
        return ft.Container(
            bgcolor=(t["ink"] if dentro else t["surface2"]),
            border=None if dentro else BOR_ALL(1, t["rule"]),
            border_radius=20,
            padding=PAD_SYM(vertical=3, horizontal=9),
            content=ft.Text(texto, size=9, weight=FW.W_700, color=(t["surface"] if dentro else t["dim"])),
        )

    def linha_timeline(ev, ultimo):
        dur = int((ev["fim"] - ev["ini"]).total_seconds() // 60)
        hora = ft.Container(
            width=42,
            content=ft.Text(f(ev["ini"]) + "h", size=11, color=t["dim"], text_align=ft.TextAlign.RIGHT),
        )

        # punto + carril
        if ev["tipo"] == "parada":
            dot = ft.Container(width=11, height=11, border_radius=6, bgcolor=t["ink"])
        elif ev["tipo"] == "transito":
            dot = ft.Container(width=6, height=6, border_radius=4, bgcolor=t["faint"])
        else:
            dot = ft.Container(width=6, height=6, border_radius=4, bgcolor=cor_bloco(ev["txt"], escuro))
        rail = ft.Container(width=18, alignment=ALIGN_CENTER, content=dot)

        # cuerpo
        if ev["tipo"] == "parada":
            op = "Tomada" if ("Tomada" in ev["txt"] or "Saída" in ev["txt"]) else "Largada"
            dentro = ev["sub"] in NA_ZONA and ev["ini"] < JANELA_FIN and "Saída" not in ev["txt"]
            corpo = ft.Row(
                [
                    ft.Text(ev["sub"] or ev["txt"], size=13, weight=FW.W_600, color=t["ink"]),
                    chip_zona(op.upper() if "Saída" not in ev["txt"] else "SAÍDA", dentro),
                ],
                spacing=8,
            )
        elif ev["tipo"] == "transito":
            corpo = ft.Text(ev["txt"] + (f" · {ev['sub']}" if ev["sub"] else ""), size=11.5, color=t["dim"])
        else:
            bg = cor_bloco(ev["txt"], escuro)
            inner = [ft.Text(ev["txt"], size=12.5, weight=FW.W_600, color=t["ink"])]
            if ev["sub"]:
                inner.append(ft.Text(ev["sub"], size=10.5, color=t["dim"]))
            corpo = ft.Container(
                bgcolor=bg,
                border_radius=8,
                padding=PAD_SYM(vertical=9, horizontal=13),
                content=ft.Row(
                    [
                        ft.Column(inner, spacing=1, expand=True),
                        ft.Text(f"{dur} min", size=10.5, color=t["dim"]) if dur else ft.Container(),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            )

        return ft.Row(
            [hora, rail, ft.Container(content=corpo, expand=True, padding=PAD_ONLY(bottom=4))],
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

    def bloco_card(titulo, icone, cor_ac, filho):
        return ft.Container(
            bgcolor=t["surface2"],
            border_radius=14,
            padding=18,
            border=BOR_ALL(1, t["rule"]),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(icone, size=17, color=cor_ac),
                            ft.Text(titulo, size=12, weight=FW.W_700, color=t["dim"]),
                        ],
                        spacing=8,
                    ),
                    ft.Container(height=10),
                    filho,
                ],
                spacing=0,
            ),
        )

    if r["tipo"] == "erro":
        controlos.append(
            ft.Container(
                bgcolor=t["err_bg"],
                border_radius=14,
                padding=18,
                border=BOR_ALL(1, t["err_ac"]),
                content=ft.Row(
                    [
                        ft.Icon(ICO.ERROR_OUTLINE, color=t["err_ac"], size=20),
                        ft.Column(
                            [
                                ft.Text("Não encaixa", weight=FW.W_700, color=t["ink"], size=14),
                                ft.Text(r["erro"], size=12, color=t["ink"]),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            )
        )
        for a in r["alts"]:
            controlos.append(
                ft.Container(
                    bgcolor=t["warn_bg"],
                    border_radius=12,
                    padding=14,
                    content=ft.Row(
                        [
                            ft.Icon(ICO.LIGHTBULB_OUTLINE, color=t["warn_ac"], size=17),
                            ft.Text(a, size=12, color=t["ink"], expand=True),
                        ],
                        spacing=10,
                    ),
                )
            )
        return controlos

    # itinerario
    linhas = [linha_timeline(e, i == len(r["ev"]) - 1) for i, e in enumerate(r["ev"])]
    col_esq = bloco_card("CRONOGRAMA", ICO.SCHEDULE, t["accent"], ft.Column(linhas, spacing=0))

    # paradas
    chips = []
    for i, (loc, op, fr) in enumerate(r["ps"], 1):
        chips.append(
            ft.Row(
                [
                    ft.Container(
                        width=24,
                        height=24,
                        border_radius=12,
                        bgcolor=t["ink"],
                        alignment=ALIGN_CENTER,
                        content=ft.Text(str(i), size=11, weight=FW.W_700, color=t["surface"]),
                    ),
                    ft.Column(
                        [
                            ft.Text(loc, size=12.5, weight=FW.W_600, color=t["ink"]),
                            ft.Text(op, size=10.5, color=t["dim"]),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                    ft.Text(fr, size=12, color=t["ink"]),
                ],
                spacing=11,
            )
        )
    col_dir_items = []
    for i, ch in enumerate(chips):
        col_dir_items.append(ch)
        if i < len(chips) - 1:
            col_dir_items.append(ft.Divider(height=14, color=t["rule"]))
    col_dir = [
        bloco_card(
            f"PARAGENS A SOLICITAR ({len(r['ps'])})",
            ICO.PLACE_OUTLINED,
            t["accent"],
            ft.Column(col_dir_items, spacing=0),
        )
    ]
    if r["avisos"]:
        avs = ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ICO.INFO_OUTLINE, size=14, color=t["warn_ac"]),
                        ft.Text(a, size=11, color=t["dim"], expand=True),
                    ],
                    spacing=8,
                )
                for a in r["avisos"]
            ],
            spacing=8,
        )
        col_dir.append(ft.Container(bgcolor=t["warn_bg"], border_radius=12, padding=14, content=avs))

    controlos.append(
        ft.Row(
            [
                ft.Container(content=col_esq, expand=3),
                ft.Container(content=ft.Column(col_dir, spacing=14), expand=2),
            ],
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=16,
        )
    )
    return controlos
