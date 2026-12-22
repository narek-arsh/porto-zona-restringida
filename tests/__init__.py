"""Pruebas. Usan siempre los circuitos de ejemplo, aunque existan los propios."""

import sys

sys.dont_write_bytecode = True
sys.modules["porto.circuitos_local"] = None  # fuerza ImportError: datos de ejemplo
