"""
Cliente y utilidades para consumir LM Studio mediante su API compatible con OpenAI.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib import error, request


class LMStudioError(RuntimeError):
    """Error de comunicacion o formato al consultar LM Studio."""


@dataclass(frozen=True)
class LMStudioConfig:
    """Configuracion del endpoint local de LM Studio."""

    base_url: str
    model: str
    api_key: str
    temperature: float
    timeout: int

    @classmethod
    def from_env(cls) -> "LMStudioConfig":
        base_url = os.getenv("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/")
        model = os.getenv("LM_STUDIO_MODEL", "qwen/qwen3-4b-2507")
        api_key = os.getenv("LM_STUDIO_API_KEY", "lm-studio")
        temperature = float(os.getenv("LM_STUDIO_TEMPERATURE", "0.2"))
        timeout = int(os.getenv("LM_STUDIO_TIMEOUT", "120"))
        return cls(
            base_url=base_url,
            model=model,
            api_key=api_key,
            temperature=temperature,
            timeout=timeout,
        )


@dataclass(frozen=True)
class LMStudioChatResponse:
    """Respuesta relevante de la generacion."""

    content: str
    raw_payload: dict[str, Any]


@dataclass(frozen=True)
class TrazaConversacionLLM:
    """Datos relevantes de una solicitud al modelo para la bitacora."""

    agente: str
    persona: str
    prompt_usuario: str
    respuesta_modelo: str


class LMStudioChatClient:
    """Cliente minimo para chat completions de LM Studio."""

    def __init__(self, config: LMStudioConfig | None = None):
        self.config = config or LMStudioConfig.from_env()

    def chat(self, messages: list[dict[str, str]]) -> LMStudioChatResponse:
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
        }
        url = f"{self.config.base_url}/chat/completions"
        req = request.Request(
            url=url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.api_key}",
            },
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=self.config.timeout) as response:
                body = response.read().decode("utf-8")
        except error.URLError as exc:
            raise LMStudioError(
                "No fue posible conectar con LM Studio. "
                "Verifica que el servidor local este activo y expuesto en "
                f"{self.config.base_url}."
            ) from exc

        try:
            data = json.loads(body)
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LMStudioError(
                "LM Studio devolvio una respuesta en un formato no esperado."
            ) from exc

        if not isinstance(content, str) or not content.strip():
            raise LMStudioError("LM Studio devolvio una respuesta vacia.")

        return LMStudioChatResponse(content=content, raw_payload=data)


class AgenteLLM:
    """Pequena envoltura para usar un mismo modelo base con distintas personas."""

    def __init__(
        self,
        *,
        nombre: str,
        persona: str,
        cliente: LMStudioChatClient | None = None,
    ):
        self.nombre = nombre
        self.persona = persona.strip()
        self.cliente = cliente or LMStudioChatClient()

    def responder(self, prompt_usuario: str) -> TrazaConversacionLLM:
        respuesta = self.cliente.chat(
            [
                {"role": "system", "content": self.persona},
                {"role": "user", "content": prompt_usuario},
            ]
        )
        return TrazaConversacionLLM(
            agente=self.nombre,
            persona=self.persona,
            prompt_usuario=prompt_usuario,
            respuesta_modelo=respuesta.content.strip(),
        )
