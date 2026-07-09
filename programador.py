"""
Agente programador que genera codigo con un modelo local servido por LM Studio.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from bitacora_llm import BitacoraLLM
from llm_studio import AgenteLLM, LMStudioChatClient, LMStudioError


@dataclass
class ResultadoProgramador:
    """Resultado de la generacion del agente programador."""

    ok: bool
    reporte: str
    bloqueante: bool = False


class Programador:
    """Agente que genera o corrige el codigo de la funcion seleccionada."""

    PERSONA = """
Eres el agente Programador de un sistema multiagente en Python.
Tu unica responsabilidad es proponer o corregir el contenido completo del archivo objetivo.
Debes atender el reporte del tester y hacer pasar las pruebas disponibles.
No ejecutes pruebas, no decidas la entrega final y no agregues explicaciones fuera del formato pedido.
Responde solo con JSON valido usando las claves "resumen" y "codigo".
En "codigo" devuelve el modulo Python completo.
""".strip()

    def __init__(
        self,
        ruta_salida: str = "resultado/refactorizado.py",
        ruta_pruebas: str = "tests/test_refactorizado.py",
        cliente: LMStudioChatClient | None = None,
        bitacora: BitacoraLLM | None = None,
    ):
        self.ruta_salida = Path(ruta_salida)
        self.ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        self.ruta_pruebas = Path(ruta_pruebas)
        self.agente_llm = AgenteLLM(
            nombre="Programador",
            persona=self.PERSONA,
            cliente=cliente,
        )
        self.bitacora = bitacora

    def refactorizar(self, iteracion: int, reporte_tester: str = "") -> ResultadoProgramador:
        """
        Genera una version de calcular_promedio a partir de las pruebas y del
        ultimo reporte del tester.
        """
        try:
            pruebas = self.ruta_pruebas.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ResultadoProgramador(
                ok=False,
                reporte=(
                    "No se encontro el archivo de pruebas esperado en "
                    f"{self.ruta_pruebas}."
                ),
                bloqueante=True,
            )

        prompt_usuario = self._construir_prompt_usuario(iteracion, reporte_tester, pruebas)

        try:
            traza = self.agente_llm.responder(prompt_usuario)
        except LMStudioError as exc:
            return ResultadoProgramador(
                ok=False,
                reporte=(
                    "No fue posible obtener una respuesta util del modelo local.\n"
                    f"Detalle: {exc}"
                ),
                bloqueante=True,
            )

        resumen, codigo = self._extraer_respuesta(traza.respuesta_modelo)
        if not codigo:
            self._registrar_bitacora(
                iteracion=iteracion,
                prompt_usuario=traza.prompt_usuario,
                respuesta_modelo=traza.respuesta_modelo,
                decision=(
                    "Se descarta la respuesta del programador porque no devolvio "
                    "codigo utilizable."
                ),
            )
            return ResultadoProgramador(
                ok=False,
                reporte=(
                    "LM Studio respondio, pero no devolvio codigo utilizable para "
                    f"{self.ruta_salida}.\n"
                    "Se intentara de nuevo en la siguiente iteracion."
                ),
            )

        codigo = self._normalizar_codigo(codigo)

        try:
            compile(codigo, str(self.ruta_salida), "exec")
        except SyntaxError as exc:
            self._registrar_bitacora(
                iteracion=iteracion,
                prompt_usuario=traza.prompt_usuario,
                respuesta_modelo=traza.respuesta_modelo,
                decision=(
                    "Se descarta la respuesta del programador porque el codigo "
                    "devuelto tiene error de sintaxis."
                ),
            )
            return ResultadoProgramador(
                ok=False,
                reporte=(
                    "LM Studio devolvio codigo con error de sintaxis.\n"
                    f"Detalle: {exc.msg} en linea {exc.lineno}."
                ),
            )

        self.ruta_salida.write_text(codigo, encoding="utf-8")
        self._registrar_bitacora(
            iteracion=iteracion,
            prompt_usuario=traza.prompt_usuario,
            respuesta_modelo=traza.respuesta_modelo,
            decision=(
                "Se conserva la propuesta del programador y se escribe "
                f"{self.ruta_salida.as_posix()} para validarla con pytest."
            ),
        )
        return ResultadoProgramador(
            ok=True,
            reporte=self._formatear_reporte(iteracion, resumen, codigo),
        )

    def _construir_prompt_usuario(
        self,
        iteracion: int,
        reporte_tester: str,
        pruebas: str,
    ) -> str:
        codigo_actual = ""
        if self.ruta_salida.exists():
            codigo_actual = self.ruta_salida.read_text(encoding="utf-8")

        contexto_reporte = reporte_tester.strip() or "Sin reporte previo del tester."
        codigo_previo = codigo_actual.strip() or "No existe una version previa."

        return f"""
Objetivo de la iteracion: refactorizar la funcion calcular_promedio.
Numero de iteracion: {iteracion}
Archivo destino: {self.ruta_salida.as_posix()}

Reglas:
- Implementa la funcion calcular_promedio(valores).
- La solucion debe pasar exactamente las pruebas incluidas abajo.
- Si recibes un reporte del tester, corrige solo lo necesario.
- Devuelve un modulo autocontenido, sin texto fuera del JSON.

Reporte del tester:
{contexto_reporte}

Codigo previo:
{codigo_previo}

Pruebas vigentes:
{pruebas}
""".strip()

    def _extraer_respuesta(self, contenido: str) -> tuple[str, str]:
        texto = contenido.strip()

        resumen, codigo = self._extraer_desde_json(texto)
        if codigo:
            return resumen, codigo

        resumen = self._extraer_tag(texto, "resumen")
        codigo = self._extraer_tag(texto, "codigo")
        if codigo:
            return resumen, codigo

        codigo = self._extraer_bloque_python(texto)
        if codigo:
            if not resumen:
                resumen = self._primer_parrafo(texto)
            return resumen, codigo

        return self._primer_parrafo(texto), ""

    def _extraer_desde_json(self, texto: str) -> tuple[str, str]:
        candidatos = [texto, self._limpiar_bloques(texto)]
        match = re.search(r"\{.*\}", texto, re.DOTALL)
        if match:
            candidatos.append(match.group(0))

        for candidato in candidatos:
            try:
                data = json.loads(candidato)
            except json.JSONDecodeError:
                continue

            if not isinstance(data, dict):
                continue

            resumen = str(data.get("resumen") or data.get("summary") or "").strip()
            codigo = data.get("codigo") or data.get("code") or ""
            if isinstance(codigo, list):
                codigo = "\n".join(str(linea) for linea in codigo)
            if isinstance(codigo, str) and codigo.strip():
                return resumen, codigo.strip()

        return "", ""

    @staticmethod
    def _extraer_tag(texto: str, nombre: str) -> str:
        match = re.search(
            rf"<{nombre}>(.*?)</{nombre}>",
            texto,
            re.DOTALL | re.IGNORECASE,
        )
        if not match:
            return ""
        return match.group(1).strip()

    @staticmethod
    def _extraer_bloque_python(texto: str) -> str:
        match = re.search(r"```(?:python)?\s*(.*?)```", texto, re.DOTALL | re.IGNORECASE)
        if not match:
            return ""
        return match.group(1).strip()

    @staticmethod
    def _limpiar_bloques(texto: str) -> str:
        if texto.startswith("```") and texto.endswith("```"):
            return re.sub(r"^```[a-zA-Z0-9_-]*\s*|\s*```$", "", texto, flags=re.DOTALL).strip()
        return texto

    @staticmethod
    def _primer_parrafo(texto: str) -> str:
        parrafo = texto.split("\n\n", maxsplit=1)[0].strip()
        return parrafo[:300]

    @staticmethod
    def _normalizar_codigo(codigo: str) -> str:
        limpio = codigo.strip()
        if limpio.startswith("```"):
            limpio = Programador._limpiar_bloques(limpio)
        return limpio.rstrip() + "\n"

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
            agente="Programador",
            iteracion=iteracion,
            persona=self.agente_llm.persona,
            prompt_usuario=prompt_usuario,
            respuesta_modelo=respuesta_modelo,
            decision_aplicada=decision,
            modelo=config.model,
            endpoint=config.base_url,
        )

    def _formatear_reporte(self, iteracion: int, resumen: str, codigo: str) -> str:
        preview = "\n".join(codigo.splitlines()[:12]).strip()
        config = self.agente_llm.cliente.config
        resumen_publico = resumen or "El modelo no devolvio un resumen; se usara el codigo generado."
        return (
            f"Iteracion {iteracion} completada con LM Studio.\n"
            f"Modelo base compartido: {config.model}\n"
            f"Persona aplicada: Programador\n"
            f"Endpoint: {config.base_url}\n"
            f"Archivo generado: {self.ruta_salida.as_posix()}\n"
            f"Resumen del agente:\n{resumen_publico}\n"
            f"Vista previa del codigo:\n{preview}"
        )
