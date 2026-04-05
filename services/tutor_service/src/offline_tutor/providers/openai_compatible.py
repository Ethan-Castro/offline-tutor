from __future__ import annotations

import json
from urllib import error, request

from ..models import TutorGenerationInput, TutorResponse
from ..prompts import build_system_prompt, build_user_prompt
from .base import ProviderError, TutorProvider


class OpenAICompatibleTutorProvider(TutorProvider):
    name = "openai-compatible"

    def __init__(self, endpoint: str, api_key: str, model: str, timeout_seconds: float) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate(self, payload: TutorGenerationInput) -> TutorResponse:
        req_body = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": build_system_prompt()},
                {"role": "user", "content": build_user_prompt(payload)},
            ],
        }
        req = request.Request(
            f"{self.endpoint}/v1/chat/completions",
            data=json.dumps(req_body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                parsed = json.loads(response.read().decode("utf-8"))
        except error.URLError as exc:
            raise ProviderError(f"Cloud provider request failed: {exc}") from exc

        try:
            content = parsed["choices"][0]["message"]["content"]
            return TutorResponse.model_validate(json.loads(content))
        except Exception as exc:  # pragma: no cover - defensive validation path
            raise ProviderError(f"Cloud provider returned invalid payload: {exc}") from exc
