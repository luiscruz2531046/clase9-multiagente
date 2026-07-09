from pathlib import Path

from llm_studio import LMStudioChatResponse, LMStudioConfig, LMStudioError
from programador import Programador


class ClienteFalso:
    def __init__(self, contenido: str):
        self._contenido = contenido
        self.config = LMStudioConfig(
            base_url="http://127.0.0.1:1234/v1",
            model="modelo-falso",
            api_key="lm-studio",
            temperature=0.2,
            timeout=10,
        )

    def chat(self, messages):
        assert messages
        return LMStudioChatResponse(content=self._contenido, raw_payload={})


class ClienteFalla:
    config = LMStudioConfig(
        base_url="http://127.0.0.1:1234/v1",
        model="modelo-falso",
        api_key="lm-studio",
        temperature=0.2,
        timeout=10,
    )

    def chat(self, messages):
        raise LMStudioError("sin conexion")


def crear_pruebas(tmp_path: Path) -> Path:
    ruta_pruebas = tmp_path / "test_refactorizado.py"
    ruta_pruebas.write_text("def test_placeholder():\n    assert True\n", encoding="utf-8")
    return ruta_pruebas


def test_programador_escribe_codigo_desde_json(tmp_path):
    ruta_salida = tmp_path / "refactorizado.py"
    ruta_pruebas = crear_pruebas(tmp_path)
    cliente = ClienteFalso(
        '{"resumen":"Implementa la funcion.","codigo":"def calcular_promedio(valores):\\n    return round(sum(valores) / len(valores), 2)"}'
    )

    programador = Programador(
        ruta_salida=str(ruta_salida),
        ruta_pruebas=str(ruta_pruebas),
        cliente=cliente,
    )
    resultado = programador.refactorizar(iteracion=1)

    assert resultado.ok is True
    assert "modelo-falso" in resultado.reporte
    assert "def calcular_promedio" in ruta_salida.read_text(encoding="utf-8")


def test_programador_extrae_codigo_desde_bloque_python(tmp_path):
    ruta_salida = tmp_path / "refactorizado.py"
    ruta_pruebas = crear_pruebas(tmp_path)
    cliente = ClienteFalso(
        "Resumen rapido.\n```python\ndef calcular_promedio(valores):\n    return 1.67\n```"
    )

    programador = Programador(
        ruta_salida=str(ruta_salida),
        ruta_pruebas=str(ruta_pruebas),
        cliente=cliente,
    )
    resultado = programador.refactorizar(iteracion=2, reporte_tester="reporte previo")

    assert resultado.ok is True
    assert ruta_salida.read_text(encoding="utf-8").strip().endswith("return 1.67")


def test_programador_marca_error_bloqueante_si_lm_studio_no_responde(tmp_path):
    ruta_salida = tmp_path / "refactorizado.py"
    ruta_pruebas = crear_pruebas(tmp_path)

    programador = Programador(
        ruta_salida=str(ruta_salida),
        ruta_pruebas=str(ruta_pruebas),
        cliente=ClienteFalla(),
    )
    resultado = programador.refactorizar(iteracion=1)

    assert resultado.ok is False
    assert resultado.bloqueante is True
    assert "sin conexion" in resultado.reporte
