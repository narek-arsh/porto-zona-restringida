"""Circuitos disponíveis.

Os valores daqui são de EXEMPLO. Para usar os teus, cria `porto/circuitos_local.py`
(está no .gitignore) com a mesma variável CIRCUITOS; substitui estes.
"""

from .regras import hm

CIRCUITOS = {
    "circuito_a": dict(
        codigo="A",
        nome="Circuito A",
        origem="Cidade A",
        almoco_local="Restaurante de exemplo",
        almoco_dur=60,
        almoco_janela=(hm("13:30"), hm("14:00")),
        t_almoco=15,  # Porto <-> restaurante
        almoco_fora_porto=False,
        chegada_min=hm("09:30"),
        saida_fixa=hm("17:45"),
        sugestoes=["10:00", "10:20", "10:30", "11:00", "15:15", "15:30", "16:00", "16:30"],
    ),
    "circuito_b": dict(
        codigo="B",
        nome="Circuito B",
        origem="Cidade B",
        almoco_local="hotel · Cidade B",
        almoco_dur=75,
        almoco_janela=(hm("13:00"), hm("13:30")),
        t_almoco=30,
        almoco_fora_porto=True,
        chegada_min=hm("09:30"),
        saida_fixa=hm("20:00"),
        sugestoes=["10:00", "10:30", "11:00", "15:15", "15:30", "16:00", "16:30", "18:00"],
    ),
    "circuito_c": dict(
        codigo="C",
        nome="Circuito C (meio dia)",
        origem="Cidade C",
        almoco_local="hotel · Cidade C",
        almoco_dur=60,
        almoco_janela=(hm("13:30"), hm("14:00")),
        t_almoco=45,
        almoco_fora_porto=True,
        chegada_min=hm("09:00"),
        saida_fixa=None,  # meio dia: a saída é marcada pelo almoço
        meio_dia=True,
        sugestoes=["09:30", "10:00", "17:15", "17:30"],
    ),
}

try:  # dados próprios, fora do repositório: se existirem, substituem os de exemplo
    from . import circuitos_local

    CIRCUITOS = circuitos_local.CIRCUITOS
except ImportError:
    pass
