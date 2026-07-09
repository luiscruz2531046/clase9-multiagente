"""
Pruebas ejecutables con pytest para validar la función refactorizada.
"""

import importlib.util
from pathlib import Path

import pytest


RUTA_MODULO = Path(__file__).resolve().parents[1] / "resultado" / "refactorizado.py"


def cargar_modulo_refactorizado():
    """Carga dinámicamente el archivo generado por el programador."""
    spec = importlib.util.spec_from_file_location("refactorizado", RUTA_MODULO)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_promedio_redondeado():
    modulo = cargar_modulo_refactorizado()
    assert modulo.calcular_promedio([1, 2, 2]) == 1.67


def test_promedio_con_enteros_y_decimales():
    modulo = cargar_modulo_refactorizado()
    assert modulo.calcular_promedio([10, 8.5, 9.5]) == 9.33


def test_lista_vacia_lanza_value_error():
    modulo = cargar_modulo_refactorizado()
    with pytest.raises(ValueError):
        modulo.calcular_promedio([])


def test_valor_no_numerico_lanza_type_error():
    modulo = cargar_modulo_refactorizado()
    with pytest.raises(TypeError):
        modulo.calcular_promedio([10, "ocho", 9])
