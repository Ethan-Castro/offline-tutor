from __future__ import annotations

import json
from urllib import error, request

from ..models import TutorGenerationInput, TutorResponse
from ..prompts import build_system_prompt, build_user_prompt
from .base import ProviderError, TutorProvider


class OllamaTutorProvider(TutorProvider):
    name = "ollama"

    def __init__(self, endpoint: str, model: str, timeout_seconds: float) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate(self, payload: TutorGenerationInput) -> TutorResponse:
        images = [
            attachment.base64_content
            for attachment in payload.attachments
            if attachment.media_type.startswith("image/") and attachment.base64_content
        ]

        req_body = {
            "model": self.model,
            "stream": False,
            "format": TutorResponse.model_json_schema(),
            "messages": [
                {"role": "system", "content": build_system_prompt()},
                {
                    "role": "user",
                    "content": build_user_prompt(payload),
                    "images": images,
                },
            ],
            "options": {
                "temperature": 0,
            },
        }

        req = request.Request(
            f"{self.endpoint}/api/chat",
            data=json.dumps(req_body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                parsed = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            detail = _extract_ollama_error(exc)
            raise ProviderError(f"Ollama request failed: {detail}") from exc
        except error.URLError as exc:
            raise ProviderError(f"Ollama request failed: {exc}") from exc

        try:
            content = parsed["message"]["content"]
            return TutorResponse.model_validate(json.loads(content))
        except Exception as exc:  # pragma: no cover
            raise ProviderError(f"Ollama returned invalid payload: {exc}") from exc


def _extract_ollama_error(exc: error.HTTPError) -> str:
    try:
        payload = json.loads(exc.read().decode("utf-8"))
        if isinstance(payload, dict) and payload.get("error"):
            return str(payload["error"])
    except Exception:
        pass
    return f"HTTP {exc.code}"
