"""Calendário próprio com a semana a começar à segunda-feira."""

import calendar
from datetime import date


def data_escolhida(campo):
    try:
        return date.fromisoformat((campo.value or "").strip())
    except ValueError:
        return date.today()


def criar_calendario(ft, page, T, tf_fecha, ICO, FW, BOR_ALL, ALIGN_CENTER):
    """Devolve (mostra_dia, abrir_calendario) ligados ao campo de data."""
    # ---- calendário próprio: semana sempre a começar à SEGUNDA-FEIRA --------
    # (o DatePicker do Flet depende do locale e em pt-PT começa ao domingo)
    MESES = [
        "janeiro",
        "fevereiro",
        "março",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    ]
    DIAS_SEMANA = [
        "segunda-feira",
        "terça-feira",
        "quarta-feira",
        "quinta-feira",
        "sexta-feira",
        "sábado",
        "domingo",
    ]  # date.weekday(): 0 = segunda
    CABECALHO = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    cal = {"ano": date.today().year, "mes": date.today().month}

    def _mostra_dia(d):
        tf_fecha.value = d.isoformat()
        tf_fecha.helper_text = DIAS_SEMANA[d.weekday()]

    titulo_mes = ft.Text("", size=15, weight=FW.W_700)
    btn_mes_ant = ft.IconButton(icon=ICO.CHEVRON_LEFT)
    btn_mes_seg = ft.IconButton(icon=ICO.CHEVRON_RIGHT)
    grelha_cal = ft.Column(spacing=2)

    def _escolhe_dia(d):
        _mostra_dia(d)
        dlg_cal.open = False
        page.update()

    def _muda_mes(delta):
        m = cal["mes"] - 1 + delta
        cal["ano"] += m // 12
        cal["mes"] = m % 12 + 1
        _desenha_calendario()
        page.update()

    def _desenha_calendario():
        t = T()
        ano, mes = cal["ano"], cal["mes"]
        hoje = date.today()
        escolhido = data_escolhida(tf_fecha)
        titulo_mes.value = f"{MESES[mes - 1].capitalize()} {ano}"
        titulo_mes.color = t["ink"]
        btn_mes_ant.disabled = (ano, mes) <= (hoje.year, hoje.month)
        btn_mes_seg.disabled = (ano, mes) >= (hoje.year + 2, hoje.month)
        linhas = [
            ft.Row(
                [
                    ft.Container(
                        width=42,
                        alignment=ALIGN_CENTER,
                        content=ft.Text(
                            n, size=11, weight=FW.W_600, color=t["accent"] if i >= 5 else t["dim"]
                        ),
                    )
                    for i, n in enumerate(CABECALHO)
                ],
                spacing=2,
            )
        ]
        for semana in calendar.Calendar(firstweekday=0).monthdayscalendar(ano, mes):
            celulas = []
            for dia in semana:
                if dia == 0:
                    celulas.append(ft.Container(width=42, height=38))
                    continue
                d = date(ano, mes, dia)
                passado = d < hoje
                sel = d == escolhido
                cor = (
                    "#FFFFFF"
                    if sel
                    else t["faint"]
                    if passado
                    else t["accent"]
                    if d.weekday() >= 5
                    else t["ink"]
                )
                celulas.append(
                    ft.Container(
                        width=42,
                        height=38,
                        alignment=ALIGN_CENTER,
                        border_radius=8,
                        bgcolor=t["accent"] if sel else None,
                        border=BOR_ALL(1, t["accent"]) if (d == hoje and not sel) else None,
                        ink=not passado,
                        on_click=None if passado else (lambda e, dd=d: _escolhe_dia(dd)),
                        content=ft.Text(str(dia), size=13, color=cor, weight=FW.W_700 if sel else FW.W_400),
                    )
                )
            linhas.append(ft.Row(celulas, spacing=2))
        grelha_cal.controls = linhas

    btn_mes_ant.on_click = lambda e: _muda_mes(-1)
    btn_mes_seg.on_click = lambda e: _muda_mes(1)

    dlg_cal = ft.AlertDialog(
        modal=True,
        title=ft.Text("Dia pretendido"),
        content=ft.Container(
            width=320,
            content=ft.Column(
                [
                    ft.Row(
                        [btn_mes_ant, titulo_mes, btn_mes_seg], alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                    ),
                    grelha_cal,
                ],
                tight=True,
                spacing=6,
            ),
        ),
        actions=[ft.TextButton("Cancelar", on_click=lambda e: _fecha_dlg())],
    )

    def _fecha_dlg():
        dlg_cal.open = False
        page.update()

    def _abrir_calendario(e):
        escolhido = data_escolhida(tf_fecha)
        base = max(escolhido, date.today())
        cal["ano"], cal["mes"] = base.year, base.month
        _desenha_calendario()
        page.dialog = dlg_cal
        dlg_cal.open = True
        page.update()

    return _mostra_dia, _abrir_calendario
