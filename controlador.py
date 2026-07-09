"""
Agente controlador que coordina al programador y al tester.

Patron utilizado:
- Manager: el controlador asigna tareas y decide cuando entregar.
- Actor-critico: el programador propone codigo y el tester lo valida.
"""

from __future__ import annotations

import os
import re
import sys
from datetime import datetime
from pathlib import Path

from bitacora_llm import BitacoraLLM
from llm_studio import AgenteLLM, LMStudioChatClient, LMStudioError
from programador import Programador
from tester import Tester

try:
    from colorama import just_fix_windows_console
except ImportError:  # pragma: no cover - dependencia opcional
    just_fix_windows_console = None


class Controlador:
    """Coordina el flujo de trabajo entre programador y tester."""

    PERSONA = """
Eres el agente Controlador de un sistema multiagente en Python.
Coordina a un Programador y a un Tester para refactorizar una funcion.
Tu responsabilidad es asignar la tarea, resumir el contexto y comunicar la decision.
No debes escribir el codigo final ni ejecutar las pruebas por tu cuenta.
El criterio formal de entrega lo determina pytest y el limite maximo de iteraciones.
Responde en espanol claro, sin emojis, sin markdown decorativo y en texto plano.
""".strip()

    _ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
    _RESET = "\033[0m"
    _DIM = "\033[2m"
    _BOLD = "\033[1m"
    _COLORES = {
        "Controlador": "\033[36m",
        "Programador": "\033[32m",
        "Tester": "\033[33m",
    }
    _OK = "\033[92m"
    _ERROR = "\033[91m"

    def __init__(
        self,
        max_iteraciones: int = 3,
        ruta_log: str = "registros/ejecucion.log",
    ):
        if just_fix_windows_console:
            just_fix_windows_console()

        self.max_iteraciones = max_iteraciones
        self.ruta_log = Path(ruta_log)
        self.ruta_log.parent.mkdir(parents=True, exist_ok=True)
        self.ruta_log.write_text("", encoding="utf-8")
        self.colores_activos = sys.stdout.isatty() or os.getenv("FORCE_COLOR") == "1"

        self.bitacora_llm = BitacoraLLM()
        self.cliente_llm = LMStudioChatClient()
        self.agente_llm = AgenteLLM(
            nombre="Controlador",
            persona=self.PERSONA,
            cliente=self.cliente_llm,
        )
        self.programador = Programador(
            cliente=self.cliente_llm,
            bitacora=self.bitacora_llm,
        )
        self.tester = Tester(
            cliente=self.cliente_llm,
            bitacora=self.bitacora_llm,
        )

    def registrar(self, agente: str, mensaje: str, destinatario: str | None = None) -> None:
        """Guarda y muestra los mensajes intercambiados entre agentes."""
        marca_tiempo = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        encabezado = f"[{marca_tiempo}] {agente}"
        if destinatario:
            encabezado += f" -> {destinatario}"

        cuerpo = self._indentar(mensaje)
        entrada_log = self.limpiar_ansi(f"{encabezado}\n{cuerpo}\n\n")
        entrada_terminal = self._texto_seguro_terminal(
            self._formatear_para_terminal(encabezado, cuerpo, agente, mensaje)
        )
        print(entrada_terminal, end="")
        with self.ruta_log.open("a", encoding="utf-8") as archivo:
            archivo.write(entrada_log)

    def ejecutar(self) -> bool:
        """
        Ejecuta el ciclo de coordinacion con un maximo de iteraciones.

        Criterio de entrega:
        - Si pytest devuelve OK, se entrega el resultado.
        - Si se alcanza el limite sin OK, se detiene el proceso.
        """
        mensaje_inicial = self._redactar_mensaje(
            prompt_usuario=(
                "Redacta un mensaje breve de inicio para un sistema multiagente que "
                "debe refactorizar calcular_promedio usando LM Studio y validar con pytest."
            ),
            iteracion=None,
            decision_aplicada="Se comunica el inicio del flujo multiagente.",
            fallback=(
                "Inicio de tarea.\n"
                "Objetivo: refactorizar calcular_promedio usando el modelo local "
                "de LM Studio y validar el resultado con pytest."
            ),
        )
        self.registrar("Controlador", mensaje_inicial)

        reporte_tester = ""

        for iteracion in range(1, self.max_iteraciones + 1):
            mensaje_programador = self._redactar_mensaje(
                prompt_usuario=self._prompt_para_programador(iteracion, reporte_tester),
                iteracion=iteracion,
                decision_aplicada=(
                    "Se envia al Programador un resumen de coordinacion y el contexto "
                    "necesario para la siguiente propuesta."
                ),
                fallback=self._fallback_para_programador(iteracion, reporte_tester),
            )
            self.registrar("Controlador", mensaje_programador, destinatario="Programador")

            resultado_programador = self.programador.refactorizar(iteracion, reporte_tester)
            self.registrar("Programador", resultado_programador.reporte, destinatario="Controlador")

            if not resultado_programador.ok:
                if resultado_programador.bloqueante:
                    mensaje_bloqueo = self._redactar_mensaje(
                        prompt_usuario=(
                            "Redacta una notificacion de bloqueo porque el Programador no "
                            "pudo consultar el modelo local o falta un archivo esencial."
                        ),
                        iteracion=iteracion,
                        decision_aplicada=(
                            "Se corta la ejecucion por bloqueo tecnico del Programador."
                        ),
                        fallback=(
                            "La ejecucion se detiene porque el programador no pudo "
                            "consultar el modelo local o falta contexto esencial."
                        ),
                    )
                    self.registrar("Controlador", mensaje_bloqueo)
                    return False

                reporte_tester = resultado_programador.reporte
                mensaje_reintento = self._redactar_mensaje(
                    prompt_usuario=(
                        "Redacta una nota breve indicando que la propuesta del Programador "
                        "no fue utilizable y se reenviara el reporte en la siguiente iteracion."
                    ),
                    iteracion=iteracion,
                    decision_aplicada=(
                        "Se programa una nueva iteracion porque la propuesta del "
                        "Programador no fue ejecutable."
                    ),
                    fallback=(
                        "El codigo recibido no fue utilizable. Se reenviara el "
                        "reporte al programador en la siguiente iteracion."
                    ),
                )
                self.registrar("Controlador", mensaje_reintento)
                continue

            mensaje_tester = self._redactar_mensaje(
                prompt_usuario=(
                    "Redacta una instruccion breve para el Tester. Debe ejecutar pytest, "
                    "devolver el reporte completo y actuar como critico del codigo."
                ),
                iteracion=iteracion,
                decision_aplicada=(
                    "Se solicita al Tester la validacion objetiva y critica con pytest."
                ),
                fallback=(
                    "Ejecuta pytest sobre el archivo generado y devuelve el reporte "
                    "completo para decidir si se entrega."
                ),
            )
            self.registrar("Controlador", mensaje_tester, destinatario="Tester")

            resultado_tester = self.tester.ejecutar_pruebas(iteracion)
            self.registrar("Tester", resultado_tester.reporte, destinatario="Controlador")

            if resultado_tester.ok:
                mensaje_entrega = self._redactar_mensaje(
                    prompt_usuario=(
                        "Redacta un mensaje de cierre para indicar que el criterio de "
                        "entrega se cumplio porque pytest devolvio OK."
                    ),
                    iteracion=iteracion,
                    decision_aplicada=(
                        "Se entrega el resultado porque pytest devolvio OK."
                    ),
                    fallback=(
                        "Criterio de entrega cumplido: pytest devolvio OK. "
                        "Se entrega el resultado."
                    ),
                )
                self.registrar("Controlador", mensaje_entrega)
                return True

            reporte_tester = resultado_tester.reporte
            mensaje_correccion = self._redactar_mensaje(
                prompt_usuario=self._prompt_para_rechazo(iteracion, reporte_tester),
                iteracion=iteracion,
                decision_aplicada=(
                    "Se solicita una nueva correccion al Programador con base en el "
                    "reporte del Tester."
                ),
                fallback=(
                    "Todavia no se entrega. El reporte del tester se manda de vuelta "
                    "al programador para la siguiente correccion."
                ),
            )
            self.registrar("Controlador", mensaje_correccion)

        mensaje_limite = self._redactar_mensaje(
            prompt_usuario=(
                "Redacta un cierre breve para indicar que se alcanzo el limite de "
                "iteraciones y el proceso se detiene para evitar ciclos indefinidos."
            ),
            iteracion=self.max_iteraciones,
            decision_aplicada=(
                "Se cierra el proceso por haber alcanzado el maximo de iteraciones."
            ),
            fallback=(
                "Se alcanzo el limite de iteraciones. El proceso se detiene para "
                "evitar ciclos indefinidos."
            ),
        )
        self.registrar("Controlador", mensaje_limite)
        return False

    def _redactar_mensaje(
        self,
        *,
        prompt_usuario: str,
        iteracion: int | None,
        decision_aplicada: str,
        fallback: str,
    ) -> str:
        try:
            traza = self.agente_llm.responder(prompt_usuario)
        except LMStudioError:
            return fallback

        config = self.agente_llm.cliente.config
        self.bitacora_llm.registrar(
            agente="Controlador",
            iteracion=iteracion,
            persona=self.agente_llm.persona,
            prompt_usuario=traza.prompt_usuario,
            respuesta_modelo=traza.respuesta_modelo,
            decision_aplicada=decision_aplicada,
            modelo=config.model,
            endpoint=config.base_url,
        )
        return traza.respuesta_modelo

    @staticmethod
    def _prompt_para_programador(iteracion: int, reporte_tester: str) -> str:
        if not reporte_tester.strip():
            return (
                f"Iteracion {iteracion}. Redacta una instruccion breve para el Programador. "
                "Debe generar una primera version de resultado/refactorizado.py a partir "
                "de las pruebas automatizadas."
            )

        resumen = "\n".join(reporte_tester.strip().splitlines()[:12])
        return (
            f"Iteracion {iteracion}. Redacta una instruccion breve para el Programador "
            "para corregir el archivo segun el ultimo reporte del Tester.\n"
            "Resumen del reporte recibido:\n"
            f"{resumen}"
        )

    @staticmethod
    def _fallback_para_programador(iteracion: int, reporte_tester: str) -> str:
        if not reporte_tester.strip():
            return (
                f"Iteracion {iteracion}.\n"
                "Genera una primera version de resultado/refactorizado.py a partir "
                "de las pruebas automatizadas."
            )

        resumen = "\n".join(reporte_tester.strip().splitlines()[:12])
        return (
            f"Iteracion {iteracion}.\n"
            "Corrige el archivo segun el ultimo reporte del tester.\n"
            "Resumen del reporte recibido:\n"
            f"{resumen}"
        )

    @staticmethod
    def _prompt_para_rechazo(iteracion: int, reporte_tester: str) -> str:
        resumen = "\n".join(reporte_tester.strip().splitlines()[:12])
        return (
            f"Iteracion {iteracion}. Redacta un mensaje breve de rechazo y nueva "
            "coordinacion para el Programador. Debe quedar claro que pytest no aprobo "
            "la propuesta y que hay que corregir segun este reporte:\n"
            f"{resumen}"
        )

    @staticmethod
    def _indentar(texto: str) -> str:
        lineas = texto.rstrip().splitlines() or [""]
        return "\n".join(f"  {linea}" for linea in lineas)

    def _formatear_para_terminal(
        self,
        encabezado: str,
        cuerpo: str,
        agente: str,
        mensaje: str,
    ) -> str:
        if not self.colores_activos:
            return f"{encabezado}\n{cuerpo}\n\n"

        color_agente = self._COLORES.get(agente, "")
        color_cuerpo = self._color_cuerpo(agente, mensaje)
        encabezado_coloreado = f"{self._DIM}[{encabezado[1:20]}]{self._RESET} "
        resto_encabezado = encabezado[22:]
        encabezado_coloreado += f"{self._BOLD}{color_agente}{resto_encabezado}{self._RESET}"

        if color_cuerpo:
            cuerpo_coloreado = "\n".join(
                f"{color_cuerpo}{linea}{self._RESET}" if linea.strip() else linea
                for linea in cuerpo.splitlines()
            )
        else:
            cuerpo_coloreado = cuerpo

        return f"{encabezado_coloreado}\n{cuerpo_coloreado}\n\n"

    @staticmethod
    def _texto_seguro_terminal(texto: str) -> str:
        encoding = sys.stdout.encoding or "utf-8"
        return texto.encode(encoding, errors="replace").decode(encoding)

    def _color_cuerpo(self, agente: str, mensaje: str) -> str:
        if agente == "Programador":
            return "\033[92m"

        if agente == "Tester":
            return self._OK if mensaje.startswith("OK") else self._ERROR

        mensaje_normalizado = mensaje.lower()
        if "cumpl" in mensaje_normalizado or "entrega" in mensaje_normalizado:
            return self._OK
        if "detiene" in mensaje_normalizado or "bloque" in mensaje_normalizado:
            return self._ERROR
        return "\033[96m"

    @classmethod
    def limpiar_ansi(cls, texto: str) -> str:
        return cls._ANSI_RE.sub("", texto)
