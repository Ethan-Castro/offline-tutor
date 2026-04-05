from __future__ import annotations

import json

from offline_tutor.models import AttachmentInput, TutorGenerationInput
from offline_tutor.providers.ollama import OllamaTutorProvider


class _FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


def test_ollama_provider_uses_string_content_and_images(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_urlopen(req, timeout):  # type: ignore[no-untyped-def]
        captured["timeout"] = timeout
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _FakeResponse(
            {
                "message": {
                    "content": json.dumps(
                        {
                            "summary": "ok",
                            "answer_markdown": "answer",
                            "sources": [],
                            "follow_up_questions": [],
                            "practice_tasks": [],
                            "safety_flags": [],
                            "provider": "ollama",
                            "fallback_used": False,
                        }
                    )
                }
            }
        )

    monkeypatch.setattr("offline_tutor.providers.ollama.request.urlopen", fake_urlopen)

    provider = OllamaTutorProvider(
        endpoint="http://127.0.0.1:11434",
        model="gemma3:4b",
        timeout_seconds=12.0,
    )
    response = provider.generate(
        TutorGenerationInput(
            question="What is this?",
            note_text="A short note",
            attachments=[
                AttachmentInput(
                    name="worksheet.png",
                    media_type="image/png",
                    base64_content="ZmFrZQ==",
                    size_bytes=4,
                )
            ],
        )
    )

    assert response.provider == "ollama"
    body = captured["body"]
    assert body["messages"][1]["content"]
    assert isinstance(body["messages"][1]["content"], str)
    assert body["messages"][1]["images"] == ["ZmFrZQ=="]
