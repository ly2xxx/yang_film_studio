"""A small Ollama chat client for Bounce Back (the same service and key as the VDLC engine).

Environment: OLLAMA_API_KEY (required), OLLAMA_HOST (default https://ollama.com) and
BOUNCE_BACK_MODEL (default deepseek-v4.1-flash:cloud, the VDLC engine's text model).
"""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_MODEL = "deepseek-v4.1-flash:cloud"


class LlmError(RuntimeError):
    pass


def available() -> bool:
    return bool(os.environ.get("OLLAMA_API_KEY"))


def chat_json(prompt: str, timeout: int = 300) -> dict:
    """Send one prompt and return the model's JSON answer (one retry on unreadable JSON)."""
    key = os.environ.get("OLLAMA_API_KEY")
    if not key:
        raise LlmError("OLLAMA_API_KEY is not set")
    host = os.environ.get("OLLAMA_HOST") or "https://ollama.com"
    model = os.environ.get("BOUNCE_BACK_MODEL") or DEFAULT_MODEL
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "format": "json"}
    request = urllib.request.Request(f"{host.rstrip('/')}/api/chat", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    last = None
    for _ in range(2):
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content = json.loads(response.read().decode())["message"]["content"]
        try:
            return json.loads(content)
        except json.JSONDecodeError as error:
            last = error
    raise LlmError(f"the model did not return JSON: {last}")
