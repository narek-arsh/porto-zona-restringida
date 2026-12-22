"""Regras: horários, janela de restrição, durações e pontos de paragem."""

from datetime import timedelta


def hm(s):
    h, m = s.split(":")
    return timedelta(hours=int(h), minutes=int(m))


def f(t):
    x = int(t.total_seconds() // 60)
    return f"{x // 60:02d}:{x % 60:02d}"


def mn(m):
    return timedelta(minutes=m)


# --- ventana legal ---------------------------------------------------------
JANELA_INI = hm("18:00")  # inicio de la restricción (lun-vie)
JANELA_FIN = hm("20:00")  # reapertura
MARGEM = 15  # colchón antes de la ventana -> 17:45
LIMITE = JANELA_INI - mn(MARGEM)

# --- duraciones comunes ----------------------------------------------------
DESEMB = 15  # bajar del bus en Alfândega y llegar al barco
CRUZEIRO = 60
REGRESSO = 15  # desembarcar y volver al bus
PARAGEM = 15  # tomada de passageiros en Campo dos Mártires
PARAGEM_TECNICA = 30  # idem, logo a seguir ao cruzeiro: dá tempo para casas de banho
PANORAMICA = 75  # bus circulando DENTRO de la zona
APE = 20  # Sé + São Bento a pie
T = 15  # traslado corto dentro de Porto

DORA_BUS = PARAGEM + PANORAMICA  # 90 min ocupando la zona
DORA_CORTE_MAX = 15  # a panorâmica pode encurtar-se até 15 min, se faltar tempo
APE_CORTE_MAX = 5  # a visita a pé pode encurtar-se até 5 min (Sé sem São Bento)
CORTE_PASSO = 5
LIVRE_MIN = 15  # abaixo disto o tempo livre nao se declara: absorve-se

# --- puntos ----------------------------------------------------------------
CAMPO = "Campo dos Mártires da Pátria"
VANDOMA = "Calçada da Vandoma"
ALFANDEGA = "Estacionamento da Alfândega"
NA_ZONA = {CAMPO, VANDOMA}
