from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from offline_tutor.app import create_app
from offline_tutor.config import Settings
from offline_tutor.models import AskRequest, SyncRequest, SyncedDocument
from offline_tutor.service import TutorEngine


def test_seed_vault_indexing_builds_graph(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    settings = Settings(
        data_dir=tmp_path / "data",
        curriculum_seed_dir=repo_root / "curriculum/seed-vault",
    )
    engine = TutorEngine(settings)

    health = engine.health()
    assert health["documents"] >= 4
    assert health["chunks"] >= 4
    assert any(node.label == "fractions" for node in engine.graph.nodes)


def test_sync_and_ask_round_trip(tmp_path: Path, monkeypatch) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    monkeypatch.setenv("OFFLINE_TUTOR_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv(
        "OFFLINE_TUTOR_CURRICULUM_SEED_DIR",
        str(repo_root / "curriculum/seed-vault"),
    )
    app = create_app()
    client = TestClient(app)

    sync_response = client.post(
        "/sync",
        json=SyncRequest(
            documents=[
                SyncedDocument(
                    path="Custom/Fractions Practice.md",
                    title="Fractions Practice",
                    content=(
                        "---\n"
                        "title: Fractions Practice\n"
                        "subject: Math\n"
                        "concepts:\n"
                        "  - fractions\n"
                        "---\n\n"
                        "# Fractions Practice\n\n"
                        "Fractions show equal parts of a whole."
                    ),
                )
            ]
        ).model_dump(),
    )
    assert sync_response.status_code == 200
    assert sync_response.json()["document_count"] >= 1

    ask_response = client.post(
        "/ask",
        json=AskRequest(
            question="What does a fraction show?",
            note_path="Custom/Fractions Practice.md",
            note_text="Fractions show equal parts of a whole.",
        ).model_dump(),
    )
    assert ask_response.status_code == 200
    payload = ask_response.json()
    assert "fractions" in payload["answer_markdown"].lower()
    assert payload["provider"] == "heuristic-local"
