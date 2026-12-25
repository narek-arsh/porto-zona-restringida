"""Motor de encaixe: calcula o itinerário fora da janela de restrição."""

from datetime import timedelta

from .circuitos import CIRCUITOS
from .regras import (
    ALFANDEGA,
    APE,
    APE_CORTE_MAX,
    CAMPO,
    CORTE_PASSO,
    CRUZEIRO,
    DESEMB,
    DORA_BUS,
    DORA_CORTE_MAX,
    JANELA_FIN,
    JANELA_INI,
    LIMITE,
    LIVRE_MIN,
    NA_ZONA,
    PANORAMICA,
    PARAGEM,
    PARAGEM_TECNICA,
    REGRESSO,
    VANDOMA,
    T,
    f,
    hm,
    mn,
)


class Inviavel(Exception):
    pass


def valida_hora(txt):
    """'10:40' -> '10:40'. Aceita '1040', '10.40', '10h40'. Lança ValueError."""
    s = str(txt).strip().replace("h", ":").replace(".", ":").replace(",", ":")
    if ":" not in s and s.isdigit() and len(s) in (3, 4):
        s = s[:-2] + ":" + s[-2:]
    try:
        hh, mm = s.split(":")
        h, m = int(hh), int(mm)
    except Exception:
        raise ValueError("formato inválido — use HH:MM (ex.: 10:40)")
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError("hora fora do intervalo")
    return f"{h:02d}:{m:02d}"


def _valida_zona(eventos, fim_semana):
    """Toda actividad en zona acaba antes de 17:45 o empieza tras las 20:00."""
    if fim_semana:
        return []
    erros = []
    for ev in eventos:
        if not ev.get("zona"):
            continue
        ini, fim = ev["ini"], ev.get("fim", ev["ini"])
        if ini >= JANELA_FIN:
            continue
        if fim > LIMITE:
            erros.append(f"«{ev['txt']}» ({f(ini)}–{f(fim)}) invade a janela {f(JANELA_INI)}–{f(JANELA_FIN)}")
    return erros


def encaixar(circuito, cruzeiro, dora_manha, fim_semana=False):
    """Encaixa o itinerário. Tenta primeiro com a visita completa (90 min) e
    só depois vai encurtando a panorâmica, até ao máximo de DORA_CORTE_MAX."""
    ultimo = None
    # corta-se primeiro a panorâmica de autocarro, até ao máximo; só se ainda
    # assim não encaixar é que se toca na visita a pé (grupo grande: descer,
    # andar e voltar a subir já tem um custo fixo que não compensa encurtar)
    combos = sorted(
        (
            (cd, ca)
            for cd in range(0, DORA_CORTE_MAX + 1, CORTE_PASSO)
            for ca in range(0, APE_CORTE_MAX + 1, CORTE_PASSO)
        ),
        key=lambda x: (x[1], x[0]),
    )
    for cd, ca in combos:
        try:
            ev, avisos = _encaixar(circuito, cruzeiro, dora_manha, fim_semana, cd, ca)
            if cd:
                avisos.insert(0, f"panorâmica encurtada {cd} min (fica em {PANORAMICA - cd} min)")
            if ca:
                avisos.insert(0, f"visita a pé encurtada {ca} min (fica em {APE - ca} min)")
            return ev, avisos
        except Inviavel as e:
            ultimo = e
    raise Inviavel(
        f"{ultimo} — nem encurtando a panorâmica {DORA_CORTE_MAX} min e a visita a pé {APE_CORTE_MAX} min"
    )


def _encaixar(circuito, cruzeiro, dora_manha, fim_semana=False, corte=0, corte_ape=0):
    """Devuelve (eventos, avisos). Lanza Inviavel si no hay encaje."""
    C = CIRCUITOS[circuito]
    dora_bus = DORA_BUS - corte
    panoramica = PANORAMICA - corte
    ape = APE - corte_ape
    cru = hm(cruzeiro)
    c_ini = cru - mn(DESEMB)  # bus llega a Alfândega
    c_fim = cru + mn(CRUZEIRO) + mn(REGRESSO)
    a_min, a_max = C["almoco_janela"]
    tA = C["t_almoco"]
    ev, avisos = [], []

    def bloco(txt, ini, fim, zona=False, tipo="bloco", sub="", longa=False):
        ev.append(dict(txt=txt, ini=ini, fim=fim, zona=zona, tipo=tipo, sub=sub, longa=longa))

    def tempo_livre(txt, ini, fim, sub=""):
        """Tempo livre só se declara se atingir LIVRE_MIN; senão absorve-se."""
        if int((fim - ini).total_seconds() // 60) >= LIVRE_MIN:
            ev.append(dict(txt=txt, ini=ini, fim=fim, zona=False, tipo="bloco", sub=sub))

    # ---------- medio día: cruzeiro y Dora siempre juntos ------------------
    if C.get("meio_dia"):
        # Só há meio dia em Porto: a visita e o cruzeiro caem forçosamente na
        # mesma metade. O período não se escolhe, decide-o a hora do cruzeiro.
        cruzeiro_manha = cru < a_min
        if dora_manha != cruzeiro_manha:
            periodo = "de manhã" if cruzeiro_manha else "à tarde"
            raise Inviavel(
                f"só há meio dia em Porto: com o cruzeiro às {cruzeiro} ({periodo}), "
                f"a visita tem de ser {periodo} também"
            )
        if cruzeiro_manha:  # cruzeiro primero, Dora detrás, almuerzo al salir
            if c_ini < C["chegada_min"]:
                raise Inviavel(f"o autocarro teria de chegar às {f(c_ini)}")
            d_ini = c_fim + mn(T)
            d_fim = d_ini + mn(dora_bus)
            # salida de Porto para almorzar a la hora fijada
            saida = a_max - mn(tA)
            livre = int((saida - d_fim).total_seconds() // 60)
            if livre < ape:
                raise Inviavel(f"a visita a pé só acabaria às {f(d_fim + mn(ape))} e a saída é às {f(saida)}")
            bloco("Chegada e desembarque · Alfândega", c_ini, cru, tipo="transito")
            bloco("Cruzeiro ao longo do Rio Douro", cru, cru + mn(CRUZEIRO), sub="hora fixa · fora da zona")
            bloco("Regresso ao autocarro · traslado", cru + mn(CRUZEIRO), d_ini, tipo="transito")
            bloco("Tomada de passageiros", d_ini, d_ini, zona=True, tipo="parada", sub=CAMPO, longa=True)
            bloco(
                "Visita panorâmica de autocarro",
                d_ini + mn(PARAGEM),
                d_fim,
                zona=True,
                sub=(f"encurtada · {panoramica} min" if corte else ""),
            )
            bloco("Largada de passageiros", d_fim, d_fim, zona=True, tipo="parada", sub=VANDOMA)
            bloco(
                "Visita a pé",
                d_fim,
                d_fim + mn(ape),
                sub=("Sé do Porto" if corte_ape else "Sé do Porto · São Bento"),
            )
            if livre > APE:
                tempo_livre("Tempo livre no Porto", d_fim + mn(ape), saida)
            bloco("Saída de Porto", saida, saida, zona=True, tipo="parada", sub=VANDOMA)
            bloco(
                f"Almoço no {C['almoco_local']}",
                saida + mn(tA),
                saida + mn(tA) + mn(C["almoco_dur"]),
                tipo="transito",
            )
            if livre < 30:
                avisos.append(f"apenas {livre} min de tempo livre antes de sair para almoçar")
        else:  # tarde: almoço no hotel, Dora, cruzeiro
            d_ini = c_ini - mn(T) - mn(ape) - mn(dora_bus)
            d_fim = d_ini + mn(dora_bus)
            saida_hotel = d_ini - mn(tA)
            bloco("Saída do hotel", saida_hotel, saida_hotel, tipo="transito")
            bloco("Tomada de passageiros", d_ini, d_ini, zona=True, tipo="parada", sub=CAMPO, longa=True)
            bloco(
                "Visita panorâmica de autocarro",
                d_ini + mn(PARAGEM),
                d_fim,
                zona=True,
                sub=(f"encurtada · {panoramica} min" if corte else ""),
            )
            bloco("Largada de passageiros", d_fim, d_fim, zona=True, tipo="parada", sub=VANDOMA)
            bloco(
                "Visita a pé",
                d_fim,
                d_fim + mn(ape),
                sub=("Sé do Porto" if corte_ape else "Sé do Porto · São Bento"),
            )
            bloco(
                "Tomada de passageiros", c_ini - mn(T), c_ini - mn(T), zona=True, tipo="parada", sub=VANDOMA
            )
            bloco("Chegada e desembarque · Alfândega", c_ini, cru, tipo="transito")
            bloco("Cruzeiro ao longo do Rio Douro", cru, cru + mn(CRUZEIRO), sub="fora da zona")
            bloco(f"Saída → {C['origem']}", c_fim, c_fim, tipo="transito")
            avisos.append("sem tempo livre no centro histórico")

    # ---------- día completo -----------------------------------------------
    # dora_manha == "a visita acontece ANTES do almoço"
    else:
        fora = C["almoco_fora_porto"]
        cruzeiro_manha = c_ini < a_min
        ja_a_pe = False  # True quando "chegam" já é a pé, não uma chegada de autocarro
        if c_ini < C["chegada_min"] and cruzeiro_manha:
            raise Inviavel(f"o autocarro teria de chegar às {f(c_ini)}")

        def dora(d_ini, tomada=True, paragem=PARAGEM):
            """tomada=False: o grupo já vem a bordo (ex.: saiu do restaurante) e a
            panorâmica arranca sem parada de embarque em Mártires. paragem: margem
            antes de começar a circular — maior logo a seguir ao cruzeiro (paragem
            técnica para casas de banho) do que numa mera tomada de passageiros."""
            d_fim = d_ini + mn(paragem) + mn(panoramica)
            if tomada:
                bloco("Tomada de passageiros", d_ini, d_ini, zona=True, tipo="parada", sub=CAMPO, longa=True)
            bloco(
                "Visita panorâmica de autocarro",
                d_ini + mn(paragem),
                d_fim,
                zona=True,
                sub=(f"encurtada · {panoramica} min" if corte else ""),
            )
            bloco("Largada de passageiros", d_fim, d_fim, zona=True, tipo="parada", sub=VANDOMA)
            bloco(
                "Visita a pé",
                d_fim,
                d_fim + mn(ape),
                sub=("Sé do Porto" if corte_ape else "Sé do Porto · São Bento"),
            )
            return d_fim

        def cruz():
            bloco("Chegada e desembarque · Alfândega", c_ini, cru, tipo="transito")
            bloco("Cruzeiro ao longo do Rio Douro", cru, cru + mn(CRUZEIRO), sub="hora fixa")
            bloco("Regresso ao autocarro", cru + mn(CRUZEIRO), c_fim, tipo="transito")

        def almoco(a_ini):
            a_fim = a_ini + mn(C["almoco_dur"])
            bloco(f"Almoço · {C['almoco_local']}", a_ini, a_fim, sub="fora da zona")
            return a_fim + mn(tA)

        if not dora_manha and not cruzeiro_manha:
            raise Inviavel(
                f"com a visita depois do almoço, o cruzeiro tem de ser de manhã; "
                f"às {cruzeiro} a visita cairia dentro da janela"
            )

        if cruzeiro_manha:
            cruz()
            if dora_manha:
                d_fim = dora(max(C["chegada_min"], c_fim + mn(T)), paragem=PARAGEM_TECNICA)
                a_ini = max(a_min, a_max)  # intencional: a última hora da janela do almoço
                recolha = a_ini - mn(tA)
                if recolha < d_fim + mn(ape):
                    raise Inviavel(f"a visita acaba às {f(d_fim)} e a recolha seria às {f(recolha)}")
                if recolha > d_fim + mn(ape):
                    tempo_livre("Tempo livre no Porto", d_fim + mn(ape), recolha)
                bloco("Tomada de passageiros", recolha, recolha, zona=True, tipo="parada", sub=VANDOMA)
                volta = almoco(a_ini)
            else:
                a_ini = max(a_min, c_fim + mn(tA))
                if a_ini > a_max:
                    raise Inviavel(f"o almoço cairia às {f(a_ini)} (janela {f(a_min)}–{f(a_max)})")
                if a_ini > c_fim + mn(tA):
                    gap = int(((a_ini - mn(tA)) - c_fim).total_seconds() // 60)
                    # sem guia disponível de manhã não há visita guiada, mas se sobrar
                    # tempo para ir e voltar do centro o grupo passa lá o tempo livre —
                    # em Mártires da Pátria, já que a Vandoma fica reservada para a
                    # largada/recolha da visita guiada a pé; só fica à beira-rio se
                    # não der tempo a ir e voltar
                    if gap >= 2 * T + LIVRE_MIN:
                        chegada_centro = c_fim + mn(T)
                        saida_centro = a_ini - mn(tA) - mn(T)
                        bloco(
                            "Largada de passageiros",
                            chegada_centro,
                            chegada_centro,
                            zona=True,
                            tipo="parada",
                            sub=CAMPO,
                        )
                        tempo_livre("Tempo livre no Porto", chegada_centro, saida_centro)
                        bloco(
                            "Tomada de passageiros",
                            saida_centro,
                            saida_centro,
                            zona=True,
                            tipo="parada",
                            sub=CAMPO,
                            longa=True,
                        )
                    else:
                        tempo_livre("Tempo livre à beira-rio", c_fim, a_ini - mn(tA), sub="fora da zona")
                volta = almoco(a_ini)
                # saem do restaurante já a bordo — a panorâmica arranca direto,
                # sem parada de tomada em Mártires
                d_fim = dora(volta, tomada=False) + mn(ape)
                volta = d_fim
                ja_a_pe = True  # saem da visita a pé, não descem agora de autocarro
            ponto, chegam = VANDOMA, volta
        else:
            d_fim = dora(C["chegada_min"])
            tope = c_ini - mn(tA) - mn(C["almoco_dur"]) - (mn(tA) if fora else timedelta())
            a_ini = max(a_min, min(a_max, tope))
            recolha = a_ini - mn(tA)
            if recolha < d_fim + mn(ape):
                raise Inviavel(f"a visita acaba às {f(d_fim)} e a recolha seria às {f(recolha)}")
            if recolha > d_fim + mn(ape):
                tempo_livre("Tempo livre no Porto", d_fim + mn(ape), recolha)
            bloco("Tomada de passageiros", recolha, recolha, zona=True, tipo="parada", sub=VANDOMA)
            volta = almoco(a_ini)
            if volta > c_ini:
                raise Inviavel(f"regressam às {f(volta)} e o embarque é às {f(c_ini)}")
            if volta < c_ini:
                tempo_livre("Tempo livre à beira-rio", volta, c_ini, sub="fora da zona")
            cruz()
            ponto, chegam = CAMPO, c_fim + mn(T)

        saida = C["saida_fixa"]
        if chegam <= LIMITE and saida > chegam:
            if not ja_a_pe:
                bloco("Largada de passageiros", chegam, chegam, zona=True, tipo="parada", sub=ponto)
            tempo_livre("Tempo livre no Porto", chegam, saida)
            bloco(f"Saída → {C['origem']}", saida, saida, zona=(saida < JANELA_FIN), tipo="parada", sub=ponto)
        else:
            if chegam < saida:
                tempo_livre("Tempo livre à beira-rio", chegam, saida, sub="fora da zona")
            bloco(f"Saída → {C['origem']}", saida, saida, tipo="transito", sub=ALFANDEGA)

    ev.sort(key=lambda e: e["ini"])
    erros = _valida_zona(ev, fim_semana)
    if erros:
        raise Inviavel("; ".join(erros))
    return ev, avisos


GRELHA_PASSO = 10  # de quanto em quanto minuto se procuram alternativas
GRELHA_INI = "08:30"  # primeiro cruzeiro concebível
GRELHA_FIM = "19:00"  # último


def grelha_horas(passo=None):
    """Todas as horas de cruzeiro candidatas, geradas (não hardcoded)."""
    passo = passo or GRELHA_PASSO
    t, fim = hm(GRELHA_INI), hm(GRELHA_FIM)
    out = []
    while t <= fim:
        out.append(f(t))
        t += mn(passo)
    return out


def horas_viaveis(circuito, dora_manha, fim_semana=False, passo=None):
    """Que horas de cruzeiro encaixam, procurando em toda a grelha."""
    ok = []
    for h in grelha_horas(passo):
        try:
            encaixar(circuito, h, dora_manha, fim_semana)
            ok.append(h)
        except Inviavel:
            pass
    return ok


def _resume_intervalos(horas):
    """['10:00','10:10','10:20','15:00'] -> ['10:00–10:20', '15:00']"""
    if not horas:
        return []
    grupos, atual = [], [horas[0]]
    for a, b in zip(horas, horas[1:]):
        if int((hm(b) - hm(a)).total_seconds() // 60) <= GRELHA_PASSO:
            atual.append(b)
        else:
            grupos.append(atual)
            atual = [b]
    grupos.append(atual)
    return [g[0] if len(g) == 1 else f"{g[0]}–{g[-1]}" for g in grupos]


def alternativas(circuito, cruzeiro, dora_manha, fim_semana=False):
    """Qué SÍ funcionaría, dado que la combinación pedida falla."""
    out = []
    if CIRCUITOS[circuito].get("meio_dia"):
        m = _resume_intervalos(horas_viaveis(circuito, True, fim_semana))
        t = _resume_intervalos(horas_viaveis(circuito, False, fim_semana))
        if m:
            out.append("Cruzeiros que encaixam de manhã: " + ", ".join(m))
        if t:
            out.append("Cruzeiros que encaixam à tarde: " + ", ".join(t))
        if not out:
            out.append("Nenhum horário encaixa neste circuito.")
        return out
    # 1. la misma hora, con Dora al otro lado
    try:
        encaixar(circuito, cruzeiro, not dora_manha, fim_semana)
        lado = "à tarde" if dora_manha else "de manhã"
        out.append(f"Mantendo o cruzeiro às {cruzeiro}, a Dora encaixa {lado}.")
    except Inviavel:
        pass
    # 2. mismo lado de Dora, otras horas de cruzeiro
    ok = [h for h in horas_viaveis(circuito, dora_manha, fim_semana) if h != cruzeiro]
    if ok:
        lado = "antes do almoço" if dora_manha else "depois do almoço"
        out.append(f"Com a visita {lado}, encaixam estes cruzeiros: " + ", ".join(_resume_intervalos(ok)))
    # 3. cualquier combinación
    if not out:
        m = _resume_intervalos(horas_viaveis(circuito, True, fim_semana))
        t = _resume_intervalos(horas_viaveis(circuito, False, fim_semana))
        if m:
            out.append("Com a visita antes do almoço: " + ", ".join(m))
        if t:
            out.append("Com a visita depois do almoço: " + ", ".join(t))
        if not out:
            out.append("Nenhuma combinação encaixa neste circuito.")
    return out


FRANJA_LONGA = 30  # paragem em que os passageiros descem e voltam a subir
FRANJA_CURTA = 10  # tomada/largada rápida: limite regulamentar da operação


def franja(hora, longa=False, fim_semana=False):
    """Período de chegada a declarar. O FAQ exige que esteja «inserido num
    intervalo de 30 minutos» — 30 é o teto, não uma obrigação. Numa paragem
    de carga/descarga declara-se 10 min, que é o limite da operação."""
    largura = FRANJA_LONGA if longa else FRANJA_CURTA
    ini, fim = hora, hora + mn(largura)
    if not fim_semana and ini < JANELA_FIN and fim > JANELA_INI:
        ini, fim = hora - mn(largura), hora  # recua para não invadir a janela
    return f"{f(ini)}h – {f(fim)}h"


def paragens(eventos, fim_semana=False):
    """Las paradas que hay que solicitar (dentro de zona, antes de las 20:00)."""
    r = []
    for e in eventos:
        if e["tipo"] == "parada" and e["sub"] in NA_ZONA and e["ini"] < JANELA_FIN:
            op = "Tomada" if ("Tomada" in e["txt"] or "Saída" in e["txt"]) else "Largada"
            r.append((e["sub"], f"{op} de passageiros", franja(e["ini"], e.get("longa", False), fim_semana)))
    return r


def horas_paragens(eventos, fim_semana=False):
    """Horas exactas (sin margen) de las mismas paradas que devuelve paragens(),
    en el mismo orden — para rellenar los campos de hora del formulario online."""
    return [
        f(e["ini"])
        for e in eventos
        if e["tipo"] == "parada" and e["sub"] in NA_ZONA and e["ini"] < JANELA_FIN
    ]
