"""
Agente tester encargado de ejecutar pytest e interpretar el resultado con LM Studio.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass

from bitacora_llm import BitacoraLLM
from llm_studio import AgenteLLM, LMStudioChatClient, LMStudioError


@dataclass
class ResultadoPruebas:
    """Estructura simple para comunicar el resultado del tester al controlador."""

    ok: bool
    reporte: str


class Tester:
    """Agente que valida el codigo generado por el programador."""

    __test__ = False
    _ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

    PERSONA = """
Eres el agente Tester de un sistema multiagente en Python.
Tu responsabilidad es interpretar la salida de pytest y actuar como critico del codigo.
No reescribas el codigo fuente ni tomes la decision final de entrega.
Debes responder con un veredicto breve y observaciones accionables para el programador.
Responde en espanol claro, sin emojis y en texto plano.
No inventes fallos que no aparezcan en pytest. Distingue con claridad entre fallos bloqueantes y mejoras opcionales.
""".strip()

    def __init__(
        self,
        cliente: LMStudioChatClient | None = None,
        bitacora: BitacoraLLM | None = None,
    ):
        self.agente_llm = AgenteLLM(
            nombre="Tester",
            persona=self.PERSONA,
            cliente=cliente,
        )
        self.bitacora = bitacora

    def ejecutar_pruebas(self, iteracion: int) -> ResultadoPruebas:
        """Ejecuta pytest y transforma la salida en un reporte critico."""
        comando = [sys.executable, "-m", "pytest", "tests", "-q"]
        proceso = subprocess.run(
            comando,
            text=True,
            capture_output=True,
            check=False,
        )

        salida_pytest = self._limpiar_ansi((proceso.stdout + proceso.stderr).strip())
        estado = "OK" if proceso.returncode == 0 else "FALLOS DETECTADOS"
        prompt_usuario = self._construir_prompt_usuario(iteracion, estado, salida_pytest)

        try:
            traza = self.agente_llm.responder(prompt_usuario)
            analisis = traza.respuesta_modelo
        except LMStudioError as exc:
            analisis = (
                "No fue posible consultar la persona Tester en LM Studio. "
                f"Se conserva la salida cruda de pytest. Detalle: {exc}"
            )
            traza = None

        if traza:
            self._registrar_bitacora(
                iteracion=iteracion,
                prompt_usuario=traza.prompt_usuario,
                respuesta_modelo=traza.respuesta_modelo,
                decision=(
                    "Se acepta el resultado del programador."
                    if proceso.returncode == 0
                    else "Se solicita una nueva correccion al programador."
                ),
            )

        reporte = self._formatear_reporte(estado, analisis, salida_pytest)
        return ResultadoPruebas(ok=proceso.returncode == 0, reporte=reporte)

    @staticmethod
    def _construir_prompt_usuario(iteracion: int, estado: str, salida_pytest: str) -> str:
        return f"""
Numero de iteracion: {iteracion}
Veredicto objetivo de pytest: {estado}

Analiza la salida de pytest y responde en texto plano con:
1. Veredicto del tester.
2. Observaciones concretas para el programador.
3. Indica "Sin fallos bloqueantes" cuando pytest devuelve OK.
4. Sugiere mejoras opcionales solo si no contradicen la salida de pytest.

Salida de pytest:
{salida_pytest or "Pytest no produjo salida visible."}
""".strip()

    @staticmethod
    def _formatear_reporte(estado: str, analisis: str, salida_pytest: str) -> str:
        return (
            f"{estado}\n"
            f"Analisis del tester:\n{analisis.strip()}\n"
            f"Salida de pytest:\n{salida_pytest or 'Pytest no produjo salida visible.'}"
        )

    def _registrar_bitacora(
        self,
        *,
        iteracion: int,
        prompt_usuario: str,
        respuesta_modelo: str,
        decision: str,
    ) -> None:
        if not self.bitacora:
            return

        config = self.agente_llm.cliente.config
        self.bitacora.registrar(
            agente="Tester",
            iteracion=iteracion,
            persona=self.agente_llm.persona,
            prompt_usuario=prompt_usuario,
            respuesta_modelo=respuesta_modelo,
            decision_aplicada=decision,
            modelo=config.model,
            endpoint=config.base_url,
        )

    @classmethod
    def _limpiar_ansi(cls, texto: str) -> str:
        return cls._ANSI_RE.sub("", texto)
