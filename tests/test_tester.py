from pathlib import Path
from types import SimpleNamespace

from bitacora_llm import BitacoraLLM
from llm_studio import LMStudioChatResponse, LMStudioConfig, LMStudioError
from tester import Tester


class ClienteTesterFalso:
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


class ClienteTesterFalla:
    config = LMStudioConfig(
        base_url="http://127.0.0.1:1234/v1",
        model="modelo-falso",
        api_key="lm-studio",
        temperature=0.2,
        timeout=10,
    )

    def chat(self, messages):
        raise LMStudioError("sin conexion")


def test_tester_resume_salida_exitosa(monkeypatch, tmp_path: Path):
    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=0, stdout="7 passed in 0.11s\n", stderr="")

    monkeypatch.setattr("tester.subprocess.run", fake_run)
    bitacora = BitacoraLLM(ruta=str(tmp_path / "bitacora.jsonl"))
    tester = Tester(
        cliente=ClienteTesterFalso("Veredicto: OK\nObservaciones: sin fallos.\nRiesgos restantes: ninguno."),
        bitacora=bitacora,
    )

    resultado = tester.ejecutar_pruebas(iteracion=1)

    assert resultado.ok is True
    assert "Analisis del tester" in resultado.reporte
    assert "7 passed" in resultado.reporte
    assert "Tester" in (tmp_path / "bitacora.jsonl").read_text(encoding="utf-8")


def test_tester_conserva_salida_pytest_si_llm_falla(monkeypatch):
    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=1, stdout="1 failed\n", stderr="")

    monkeypatch.setattr("tester.subprocess.run", fake_run)
    tester = Tester(cliente=ClienteTesterFalla())

    resultado = tester.ejecutar_pruebas(iteracion=2)

    assert resultado.ok is False
    assert "FALLOS DETECTADOS" in resultado.reporte
    assert "sin conexion" in resultado.reporte
    assert "1 failed" in resultado.reporte
