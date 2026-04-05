from __future__ import annotations

import json
from urllib import error, request

from ..models import TutorGenerationInput, TutorResponse
from ..prompts import build_system_prompt, build_user_prompt
from .base import ProviderError, TutorProvider


class HttpJsonTutorProvider(TutorProvider):
    def __init__(self, endpoint: str, timeout_seconds: float, name: str = "http-json") -> None:
        self.endpoint = endpoint
        self.timeout_seconds = timeout_seconds
        self.name = name

    def generate(self, payload: TutorGenerationInput) -> TutorResponse:
        body = {
            "system_prompt": build_system_prompt(),
            "user_prompt": build_user_prompt(payload),
            "response_schema_name": "TutorResponse",
            "response_schema": json.loads(
                '{"type":"object","required":["summary","answer_markdown","sources","follow_up_questions","practice_tasks","safety_flags","provider","fallback_used"]}'
            ),
            "attachments": [attachment.model_dump() for attachment in payload.attachments],
        }
        data = json.dumps(body).encode("utf-8")
        req = request.Request(
            self.endpoint,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                parsed = json.loads(response.read().decode("utf-8"))
        except error.URLError as exc:
            raise ProviderError(f"Local provider request failed: {exc}") from exc

        try:
            return TutorResponse.model_validate(parsed)
        except Exception as exc:  # pragma: no cover - defensive validation path
            raise ProviderError(f"Local provider returned invalid payload: {exc}") from exc
