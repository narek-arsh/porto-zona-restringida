"""Cores da interface e compatibilidade entre versões do Flet."""

# --- paletas ---------------------------------------------------------------
TEMAS = {
    "light": dict(
        bg="#F4F1EC",
        surface="#FBFAF7",
        surface2="#FFFFFF",
        ink="#2B2723",
        dim="#8A8378",
        faint="#B8B0A4",
        rule="#E4DDD2",
        accent="#B5502F",
        accent_soft="#F3E5DE",
        ok_bg="#E9F1EA",
        ok_ac="#4C8A63",
        warn_bg="#F7EEDD",
        warn_ac="#C08B3E",
        err_bg="#F8E4E1",
        err_ac="#B5502F",
    ),
    "dark": dict(
        bg="#17150F",
        surface="#201D16",
        surface2="#272319",
        ink="#EFEAE0",
        dim="#A69D8D",
        faint="#6D6455",
        rule="#332E24",
        accent="#E0774E",
        accent_soft="#3A2A20",
        ok_bg="#1E2A1E",
        ok_ac="#6FAE82",
        warn_bg="#2E2614",
        warn_ac="#D6A44E",
        err_bg="#331E19",
        err_ac="#E0774E",
    ),
}

# color de bloque -> (claro, oscuro) por tipo de actividad
BLOCO_COR = {
    "cruzeiro": ("#DCE8F2", "#22303D"),
    "panor": ("#DFEDE2", "#1F2C22"),
    "pe": ("#E0EAF3", "#20303E"),
    "almo": ("#EEDFE9", "#2C1F28"),
    "livre": ("#F4E7D2", "#2E2415"),
}


def cor_bloco(txt, escuro):
    t = txt.lower()
    key = (
        "cruzeiro"
        if "cruzeiro" in t
        else "panor"
        if "panor" in t
        else "almo"
        if "almo" in t
        else "livre"
        if "livre" in t
        else "pe"
        if "pé" in t or "pe" in t
        else "livre"
    )
    return BLOCO_COR[key][1 if escuro else 0]


def _compat(ft):
    """Capa de compatibilidade: Flet 0.24 usa módulos (ft.padding.symmetric),
    Flet >=0.80 usa classes (ft.Padding.symmetric). Devolve helpers que
    funcionam nas duas."""
    novo = hasattr(ft, "Padding") and hasattr(ft.Padding, "symmetric")

    def pad_sym(vertical=0, horizontal=0):
        if novo:
            return ft.Padding.symmetric(vertical=vertical, horizontal=horizontal)
        return ft.padding.symmetric(vertical, horizontal)

    def pad_only(**k):
        return (ft.Padding if novo else ft.padding).only(**k)

    def bor_all(w, c):
        if hasattr(ft, "Border") and hasattr(ft.Border, "all"):
            return ft.Border.all(w, c)
        return ft.border.all(w, c)

    # alignment center
    if hasattr(ft, "Alignment") and hasattr(ft.Alignment, "CENTER"):
        align_center = ft.Alignment.CENTER
    else:
        align_center = ft.alignment.center
    # shape do botão
    shape = getattr(ft, "RoundedRectangleBorder", None)
    return pad_sym, pad_only, bor_all, align_center, shape
