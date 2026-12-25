"""Interface gráfica (Flet)."""

import os
from datetime import date
from typing import Any

from . import bridge_server
from .acoes import gerar_mapa_itinerario, gerar_mapa_pdf, gerar_memoria
from .calendario import criar_calendario, data_escolhida
from .circuitos import CIRCUITOS
from .config import CERT_DIR
from .ficheiros import abrir_en_chrome, caminho_saida, guardar_certificado
from .job import construir_job
from .mapa import _buscar_kmls
from .motor import Inviavel, alternativas, encaixar, paragens, valida_hora
from .regras import hm
from .resultados import cartoes
from .temas import TEMAS, _compat


def main(page):
    import flet as ft

    ICO = getattr(ft, "Icons", None) or ft.icons
    FW = ft.FontWeight
    PAD_SYM, PAD_ONLY, BOR_ALL, ALIGN_CENTER, SHAPE = _compat(ft)

    estado: dict[str, Any] = {
        "escuro": str(getattr(page, "platform_brightness", "")).lower().endswith("dark"),
        "resultado": None,
        "mapa_anexado": None,  # caminho de um mapa escolhido à mão; se não há, usa-se o gerado
    }

    def T():
        return TEMAS["dark" if estado["escuro"] else "light"]

    page.title = "Memórias Descritivas · Porto"
    page.padding = 0
    page.scroll = ft.ScrollMode.AUTO
    page.fonts = {}
    try:
        if hasattr(page, "window") and hasattr(page.window, "width"):
            page.window.width = 1180  # Flet >= 0.80
            page.window.height = 900
        else:
            page.window_width = 1180  # Flet 0.24
            page.window_height = 900
    except Exception:
        pass

    # ---- controles --------------------------------------------------------
    dd_circ = ft.Dropdown(
        label="Circuito",
        value=next(iter(CIRCUITOS)),
        border_radius=10,
        content_padding=14,
        width=230,
        options=[ft.dropdown.Option(k, v["nome"]) for k, v in CIRCUITOS.items()],
    )
    dd_hora = ft.TextField(
        label="Hora do cruzeiro",
        border_radius=10,
        content_padding=14,
        width=130,
        hint_text="HH:MM",
        value="15:30",
    )
    row_sug = ft.Row(spacing=6, wrap=True, expand=True)
    dd_dora = ft.Dropdown(
        label="Visita (Dora)",
        value="manha",
        border_radius=10,
        content_padding=14,
        width=200,
        options=[
            ft.dropdown.Option("manha", "Antes do almoço"),
            ft.dropdown.Option("tarde", "Depois do almoço"),
        ],
    )
    ch_fds = ft.Switch(label="Fim de semana", value=False)

    btn_calc = ft.FilledButton("Encaixar itinerário", icon=ICO.TUNE, height=46)
    btn_pdf = ft.FilledButton("Gerar PDF e abrir", icon=ICO.PICTURE_AS_PDF, height=46, visible=False)
    btn_mapa = ft.FilledButton("Gerar Mapa", icon=ICO.MAP_OUTLINED, height=46, visible=False)
    btn_tema = ft.IconButton()
    txt_estado = ft.Text("", size=12, visible=False)

    # ---- extensión Chrome: transportista, mapa, lotação, fecha -----------
    def _listar_pdfs(pasta):
        try:
            return sorted(f for f in os.listdir(pasta) if f.lower().endswith(".pdf"))
        except FileNotFoundError:
            return []

    dd_transportista = ft.Dropdown(
        label="Transportista (alvará)",
        border_radius=10,
        content_padding=14,
        width=260,
        options=[ft.dropdown.Option(key=f, text=os.path.splitext(f)[0]) for f in _listar_pdfs(CERT_DIR)],
    )
    # o mapa do trajeto vai gerado a partir do KML; este botão serve para anexar outro
    btn_anexar = ft.OutlinedButton("Anexar outro mapa", icon=ICO.ATTACH_FILE, height=40)
    btn_quitar_mapa = ft.IconButton(icon=ICO.CLOSE, tooltip="Usar o mapa gerado", visible=False)
    txt_mapa = ft.Text("Mapa: o do itinerário, gerado automaticamente", size=11)
    seletor = ft.FilePicker()
    seletor_cert = ft.FilePicker()
    btn_subir_cert = ft.OutlinedButton("Subir alvará", icon=ICO.UPLOAD_FILE, height=40)
    campo_nome_cert = ft.TextField(label="Nome do transportista", autofocus=True, border_radius=10)
    tf_lotacao = ft.TextField(
        label="Lotação do veículo", border_radius=10, content_padding=14, width=160, value="55"
    )
    tf_fecha = ft.TextField(
        label="Dia pretendido",
        border_radius=10,
        content_padding=14,
        width=160,
        hint_text="AAAA-MM-DD",
        read_only=True,
        value=date.today().isoformat(),
    )

    _mostra_dia, _abrir_calendario = criar_calendario(ft, page, T, tf_fecha, ICO, FW, BOR_ALL, ALIGN_CENTER)
    _mostra_dia(data_escolhida(tf_fecha))

    btn_calendario = ft.IconButton(
        icon=ICO.CALENDAR_MONTH, on_click=_abrir_calendario, tooltip="Escolher dia"
    )
    btn_prep = ft.FilledButton("Preparar para extensão", icon=ICO.EXTENSION, height=46, visible=False)

    saida = ft.Column(spacing=14)
    header_kicker = ft.Text("ZONA DE RESTRIÇÃO DO PORTO", size=11, weight=FW.W_600)
    header_title = ft.Text("Memórias Descritivas", size=30, weight=FW.W_700)
    header_sub = ft.Text("Janela de restrição 18:00–20:00 · segunda a sexta-feira", size=13)

    # ---- helpers de estilo ------------------------------------------------
    def _chip_sug(h):
        t = T()

        def usar(e, hora=h):
            dd_hora.value = hora
            dd_hora.error_text = None
            sincroniza_dora()
            limpa_resultado()

        return ft.Container(
            on_click=usar,
            border_radius=16,
            ink=True,
            padding=PAD_SYM(vertical=5, horizontal=11),
            bgcolor=t["accent_soft"],
            border=BOR_ALL(1, t["rule"]),
            content=ft.Text(h, size=11, color=t["ink"]),
        )

    def refresca_horas(e=None):
        sug = CIRCUITOS[dd_circ.value]["sugestoes"]
        if dd_hora.value not in sug:
            dd_hora.value = sug[0]
        row_sug.controls = [_chip_sug(h) for h in sug]
        sincroniza_dora()
        limpa_resultado()

    def sincroniza_dora(e=None):
        if CIRCUITOS[dd_circ.value].get("meio_dia"):
            a_min = CIRCUITOS[dd_circ.value]["almoco_janela"][0]
            try:
                dd_dora.value = "manha" if hm(valida_hora(dd_hora.value)) < a_min else "tarde"
            except ValueError:
                pass
            dd_dora.disabled = True
            dd_dora.hint_text = "segue o cruzeiro"
        else:
            dd_dora.disabled = False
        limpa_resultado()
        page.update()

    # ---- resultado ---------------------------------------------------------
    def pinta_resultado():
        saida.controls.clear()
        r = estado["resultado"]
        btn_pdf.visible = bool(r and r["tipo"] == "ok")
        btn_prep.visible = bool(r and r["tipo"] == "ok")
        kmls = _buscar_kmls()
        btn_mapa.visible = bool(r and r["tipo"] == "ok" and kmls)
        btn_mapa.tooltip = kmls[0] if kmls else ""
        if not r:
            page.update()
            return

        saida.controls.extend(cartoes(ft, T(), estado["escuro"], r))
        page.update()

    # ---- acciones ---------------------------------------------------------
    def calcular(e):
        circ = dd_circ.value
        try:
            hora = valida_hora(dd_hora.value)
            dd_hora.value = hora
            dd_hora.error_text = None
        except ValueError as ve:
            dd_hora.error_text = str(ve)
            estado["resultado"] = None
            pinta_resultado()
            return
        dm = dd_dora.value == "manha"
        try:
            ev, avisos = encaixar(circ, hora, dm, ch_fds.value)
            estado["resultado"] = dict(
                tipo="ok",
                ev=ev,
                avisos=avisos,
                ps=paragens(ev, ch_fds.value),
                circ=circ,
                hora=hora,
                dm=dm,
                fds=ch_fds.value,
            )
        except Inviavel as err:
            estado["resultado"] = dict(
                tipo="erro", erro=str(err), alts=alternativas(circ, hora, dm, ch_fds.value)
            )
        pinta_resultado()

    def gerar_pdf_click(e):
        r = estado["resultado"]
        if not r or r["tipo"] != "ok":
            return
        btn_pdf.text = "A gerar…"
        btn_pdf.disabled = True
        txt_estado.visible = False
        page.update()
        try:
            path = gerar_memoria(r, caminho_saida)
            onde = abrir_en_chrome(path)
            txt_estado.value = f"PDF gerado e aberto no {onde}:  {os.path.abspath(path)}"
            txt_estado.color = T()["dim"]
        except Exception as ex:
            txt_estado.value = f"Erro ao gerar PDF: {ex}"
            txt_estado.color = T()["err_ac"]
        txt_estado.visible = True
        btn_pdf.text = "Gerar PDF e abrir"
        btn_pdf.disabled = False
        page.update()

    def mostra_mapa():
        anexado = estado["mapa_anexado"]
        txt_mapa.value = (
            f"Mapa anexado: {os.path.basename(anexado)}"
            if anexado
            else "Mapa: o do itinerário, gerado automaticamente"
        )
        btn_quitar_mapa.visible = bool(anexado)
        page.update()

    def escolhido(ficheiros):
        if ficheiros:
            estado["mapa_anexado"] = ficheiros[0].path
            mostra_mapa()

    def escolher_ficheiro(sel, ao_escolher, **pedido):
        if hasattr(ft.FilePicker, "on_result"):  # Flet 0.24: devolve por callback
            sel.on_result = lambda e: ao_escolher(e.files)
            sel.pick_files(**pedido)
        else:  # Flet >= 0.80: o seletor é assíncrono

            async def pede():
                ao_escolher(await sel.pick_files(**pedido))

            page.run_task(pede)

    def anexar_click(e):
        escolher_ficheiro(
            seletor,
            escolhido,
            dialog_title="Mapa do trajeto",
            allowed_extensions=["pdf", "png", "jpg", "jpeg"],
        )

    # ---- subir o PDF de um transportista para a pasta de alvarás -------------
    cert_origem = {"path": None}

    def fecha_dialogo_cert(e=None):
        dlg_cert.open = False
        page.update()

    def guarda_cert(e):
        try:
            ficheiro = guardar_certificado(cert_origem["path"], campo_nome_cert.value or "", CERT_DIR)
        except (ValueError, FileExistsError, OSError) as ex:
            campo_nome_cert.error_text = str(ex)
            page.update()
            return
        dd_transportista.options = [
            ft.dropdown.Option(key=f, text=os.path.splitext(f)[0]) for f in _listar_pdfs(CERT_DIR)
        ]
        dd_transportista.value = ficheiro
        fecha_dialogo_cert()

    dlg_cert = ft.AlertDialog(
        modal=True,
        title=ft.Text("Novo transportista"),
        content=campo_nome_cert,
        actions=[
            ft.TextButton("Cancelar", on_click=fecha_dialogo_cert),
            ft.FilledButton("Guardar", on_click=guarda_cert),
        ],
    )

    def pergunta_nome_cert(ficheiros):
        if not ficheiros:
            return
        cert_origem["path"] = ficheiros[0].path
        campo_nome_cert.value = os.path.splitext(os.path.basename(ficheiros[0].path))[0]
        campo_nome_cert.error_text = None
        page.dialog = dlg_cert
        dlg_cert.open = True
        page.update()

    def subir_cert_click(e):
        escolher_ficheiro(
            seletor_cert,
            pergunta_nome_cert,
            dialog_title="Alvará do transportista",
            allowed_extensions=["pdf"],
        )

    def quitar_mapa_click(e):
        estado["mapa_anexado"] = None
        mostra_mapa()

    def gerar_mapa_click(e):
        r = estado["resultado"]
        if not r or r["tipo"] != "ok":
            return
        kmls = _buscar_kmls()
        if not kmls:
            txt_estado.value = "Nenhum KML encontrado na pasta KML."
            txt_estado.color = T()["err_ac"]
            txt_estado.visible = True
            page.update()
            return
        kml = kmls[0]
        btn_mapa.text = "A gerar mapa…"
        btn_mapa.disabled = True
        txt_estado.visible = False
        page.update()
        try:
            png, faltam = gerar_mapa_itinerario(r, kml, caminho_saida)
            onde = abrir_en_chrome(png)
            txt_estado.value = f"Mapa gerado e aberto ({onde}): {os.path.abspath(png)}"
            txt_estado.color = T()["dim"]
            if faltam:
                txt_estado.value += "\nFaltam troços no KML: " + ", ".join(faltam)
                txt_estado.color = T()["warn_ac"]
        except Exception as ex:
            txt_estado.value = f"Erro ao gerar mapa: {ex}"
            txt_estado.color = T()["err_ac"]
        txt_estado.visible = True
        btn_mapa.text = "Gerar Mapa"
        btn_mapa.disabled = False
        page.update()

    def preparar_extensao_click(e):
        r = estado["resultado"]
        if not r or r["tipo"] != "ok":
            return
        if not dd_transportista.value:
            txt_estado.value = "Escolhe o transportista antes de preparar."
            txt_estado.color = T()["err_ac"]
            txt_estado.visible = True
            page.update()
            return
        fecha_val = (tf_fecha.value or "").strip()
        if not fecha_val:
            txt_estado.value = "Indica o dia pretendido (AAAA-MM-DD)."
            txt_estado.color = T()["err_ac"]
            txt_estado.visible = True
            page.update()
            return

        btn_prep.text = "A preparar…"
        btn_prep.disabled = True
        txt_estado.visible = False
        page.update()
        try:
            memoria_path = gerar_memoria(r, caminho_saida)
            mapa_path, faltam = estado["mapa_anexado"], []
            if not mapa_path:
                kmls = _buscar_kmls()
                if not kmls:
                    raise RuntimeError("não há KML para gerar o mapa; anexa um mapa")
                mapa_path, faltam = gerar_mapa_pdf(r, kmls[0], caminho_saida)

            job, horas = construir_job(
                r, fecha_val, tf_lotacao.value, mapa_path, dd_transportista.value, memoria_path
            )
            bridge_server.set_job(job)
            txt_estado.value = (
                f"Listo — {len(horas)} paradas, transportista {dd_transportista.value}. "
                f"Abre o link e clica Start na extensão."
            )
            txt_estado.color = T()["dim"]
            if faltam:
                txt_estado.value += "\nO mapa gerado não tem os troços: " + ", ".join(faltam)
                txt_estado.color = T()["warn_ac"]
        except Exception as ex:
            txt_estado.value = f"Erro ao preparar: {ex}"
            txt_estado.color = T()["err_ac"]
        txt_estado.visible = True
        btn_prep.text = "Preparar para extensão"
        btn_prep.disabled = False
        page.update()

    def alterna_tema(e):
        estado["escuro"] = not estado["escuro"]
        aplica_tema()

    # ---- tema -------------------------------------------------------------
    painel_controles = ft.Container()

    def aplica_tema():
        t = T()
        page.bgcolor = t["bg"]
        page.theme_mode = ft.ThemeMode.DARK if estado["escuro"] else ft.ThemeMode.LIGHT
        header_kicker.color = t["accent"]
        header_title.color = t["ink"]
        header_sub.color = t["dim"]
        txt_mapa.color = t["dim"]
        btn_tema.icon = ICO.LIGHT_MODE if estado["escuro"] else ICO.DARK_MODE
        btn_tema.icon_color = t["ink"]
        for b in (btn_calc, btn_pdf, btn_mapa, btn_prep):
            b.style = ft.ButtonStyle(
                bgcolor=t["accent"], color="#FFFFFF", shape=SHAPE(radius=10) if SHAPE else None
            )
        painel_controles.bgcolor = t["surface"]
        painel_controles.border = BOR_ALL(1, t["rule"])
        for dd in (dd_circ, dd_hora, dd_dora, dd_transportista, tf_lotacao, tf_fecha):
            dd.border_color = t["rule"]
            dd.focused_border_color = t["accent"]
            dd.color = t["ink"]
            dd.bgcolor = t["surface2"]
        pinta_resultado()
        page.update()

    def limpa_resultado(e=None):
        """Ao mudar qualquer variável, o itinerário anterior deixa de ser válido."""
        estado["resultado"] = None
        txt_estado.visible = False
        pinta_resultado()

    dd_circ.on_change = refresca_horas
    dd_hora.on_change = sincroniza_dora
    dd_hora.on_submit = calcular
    ch_fds.on_change = limpa_resultado
    btn_calc.on_click = calcular
    btn_pdf.on_click = gerar_pdf_click
    btn_mapa.on_click = gerar_mapa_click
    btn_anexar.on_click = anexar_click
    btn_subir_cert.on_click = subir_cert_click
    btn_quitar_mapa.on_click = quitar_mapa_click
    for sel in (seletor, seletor_cert):
        if hasattr(ft.FilePicker, "on_result"):  # Flet 0.24
            page.overlay.append(sel)
        else:  # Flet >= 0.80
            page.services.append(sel)
    btn_prep.on_click = preparar_extensao_click
    btn_tema.on_click = alterna_tema
    refresca_horas()
    bridge_server.start_server()

    painel_controles.padding = 20
    painel_controles.border_radius = 16
    # as filas com salto de linha só o fazem bem se lhes dermos a largura disponível
    linhas_com_salto = []

    def fila_com_salto(controles, **extra):
        fila = ft.Row(
            controles,
            spacing=14,
            run_spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            wrap=True,
            **extra,
        )
        linhas_com_salto.append(fila)
        return fila

    def ajusta_largura(e=None):
        largura = max((page.width or 1100) - 2 * 40 - 2 * 20, 320)  # margens da página e do painel
        for fila in linhas_com_salto:
            fila.width = largura
        page.update()

    page.on_resize = ajusta_largura

    painel_controles.content = ft.Column(
        [
            fila_com_salto([dd_circ, dd_hora, dd_dora, ft.Container(ch_fds, width=170), btn_calc]),
            ft.Row(
                [ft.Text("Sugestões:", size=11), row_sug],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            fila_com_salto(
                [
                    ft.Column([dd_transportista, btn_subir_cert], spacing=6, tight=True, width=260),
                    ft.Column(
                        [ft.Row([btn_anexar, btn_quitar_mapa], spacing=0), txt_mapa],
                        spacing=2,
                        tight=True,
                        width=300,
                    ),
                    tf_lotacao,
                    tf_fecha,
                    btn_calendario,
                ]
            ),
        ],
        spacing=12,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    page.add(
        ft.Container(
            padding=PAD_SYM(vertical=28, horizontal=40),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column([header_kicker, header_title, header_sub], spacing=3, expand=True),
                            btn_tema,
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(height=22),
                    painel_controles,
                    ft.Container(height=10),
                    fila_com_salto([txt_estado, btn_mapa, btn_pdf, btn_prep]),
                    ft.Container(height=6),
                    saida,
                ],
                spacing=0,
            ),
        )
    )
    aplica_tema()
    ajusta_largura()
