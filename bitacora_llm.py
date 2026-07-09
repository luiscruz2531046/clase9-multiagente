"""
Utilidades para registrar las interacciones LLM del sistema multiagente.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class EntradaBitacoraLLM:
    """Representa una entrada trazable de una interaccion con el modelo."""

    timestamp: str
    agente: str
    iteracion: int | None
    persona: str
    prompt_usuario: str
    respuesta_modelo: str
    decision_aplicada: str
    modelo: str
    endpoint: str


class BitacoraLLM:
    """Escribe una bitacora JSONL con la ultima ejecucion del sistema."""

    def __init__(self, ruta: str = "registros/bitacora_llm.jsonl"):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text("", encoding="utf-8")

    def registrar(
        self,
        *,
        agente: str,
        iteracion: int | None,
        persona: str,
        prompt_usuario: str,
        respuesta_modelo: str,
        decision_aplicada: str,
        modelo: str,
        endpoint: str,
    ) -> None:
        entrada = EntradaBitacoraLLM(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            agente=agente,
            iteracion=iteracion,
            persona=persona,
            prompt_usuario=prompt_usuario,
            respuesta_modelo=respuesta_modelo,
            decision_aplicada=decision_aplicada,
            modelo=modelo,
            endpoint=endpoint,
        )
        with self.ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(asdict(entrada), ensure_ascii=False) + "\n")
