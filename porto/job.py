"""Traduz um itinerário calculado nos campos do formulário da Câmara."""

import os
import time

from .config import CERT_DIR
from .motor import horas_paragens
from .regras import CAMPO, VANDOMA, f, hm, mn


def construir_job(r, data, lotacao, mapa_path, certificado_pdf, memoria_path):
    """Devolve (job, horas). `r` é o resultado calculado pela interface."""
    horas = horas_paragens(r["ev"], r["fds"])
    campo_pairs = [
        ("campo20", "campo45"),
        ("campo59", "campo63"),
        ("campo60", "campo64"),
        ("campo61", "campo65"),
        ("campo62", "campo66"),
    ]
    text_fields = {}
    for (dia_f, hora_f), h in zip(campo_pairs, horas):
        text_fields[dia_f] = data
        text_fields[hora_f] = h
    # Alternativas: la hora de la primera parada, -5 min / +5 min.
    if horas:
        hora0 = hm(horas[0])
        text_fields["campo57"] = f(hora0 - mn(5))
        text_fields["campo58"] = f(hora0 + mn(5))
    text_fields["campo41"] = "1"
    text_fields["campo42"] = (lotacao or "55").strip()

    # "Locais de tomada e largada": el que aparezca primero en el
    # itinerario, Campo dos Mártires (4) o Vandoma (6).
    LOCAL_RADIO = {CAMPO: "4", VANDOMA: "6"}
    primeiro_local = r["ps"][0][0] if r["ps"] else CAMPO
    campo52_valor = LOCAL_RADIO.get(primeiro_local, "4")

    job = {
        "id": f"job_{int(time.time())}",
        "fields": {
            "select": {"DDLQualidade": "Requerente", "DDLNaCondicaoDe": "Usufrutuario"},
            "text": text_fields,
            "radio": {"campo52": campo52_valor, "campo67": "2"},
            "checkbox": ["campo48", "campo49", "campo4"],
        },
        "files": {
            "mapa": {"path": os.path.abspath(mapa_path), "filename": os.path.basename(mapa_path)},
            "memoria": {"path": os.path.abspath(memoria_path), "filename": os.path.basename(memoria_path)},
            "certificado": {"path": os.path.join(CERT_DIR, certificado_pdf), "filename": certificado_pdf},
        },
    }
    return job, horas
