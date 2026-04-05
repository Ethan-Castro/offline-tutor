from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class Settings:
    data_dir: Path
    curriculum_seed_dir: Path
    local_provider: str = "heuristic"
    local_endpoint: str | None = None
    local_model: str = "gemma3:4b"
    cloud_provider: str | None = None
    cloud_endpoint: str | None = None
    cloud_model: str = "gpt-4.1-mini"
    cloud_api_key: str | None = None
    allow_cloud_fallback: bool = False
    request_timeout_seconds: float = 45.0
    default_max_chunks: int = 6
    max_attachment_bytes: int = 5_000_000

    @classmethod
    def from_env(cls, repo_root: Path | None = None) -> "Settings":
        root = repo_root or Path(__file__).resolve().parents[4]
        data_dir = Path(os.environ.get("OFFLINE_TUTOR_DATA_DIR", root / "data"))
        seed_dir = Path(
            os.environ.get("OFFLINE_TUTOR_CURRICULUM_SEED_DIR", root / "curriculum/seed-vault")
        )
        return cls(
            data_dir=data_dir,
            curriculum_seed_dir=seed_dir,
            local_provider=os.environ.get("OFFLINE_TUTOR_LOCAL_PROVIDER", "heuristic"),
            local_endpoint=os.environ.get("OFFLINE_TUTOR_LOCAL_ENDPOINT"),
            local_model=os.environ.get("OFFLINE_TUTOR_LOCAL_MODEL", "gemma3:4b"),
            cloud_provider=os.environ.get("OFFLINE_TUTOR_CLOUD_PROVIDER"),
            cloud_endpoint=os.environ.get("OFFLINE_TUTOR_CLOUD_ENDPOINT"),
            cloud_model=os.environ.get("OFFLINE_TUTOR_CLOUD_MODEL", "gpt-4.1-mini"),
            cloud_api_key=os.environ.get("OFFLINE_TUTOR_CLOUD_API_KEY"),
            allow_cloud_fallback=_as_bool(
                os.environ.get("OFFLINE_TUTOR_ALLOW_CLOUD_FALLBACK"),
                False,
            ),
            request_timeout_seconds=float(
                os.environ.get("OFFLINE_TUTOR_REQUEST_TIMEOUT_SECONDS", "45")
            ),
            default_max_chunks=int(os.environ.get("OFFLINE_TUTOR_DEFAULT_MAX_CHUNKS", "6")),
            max_attachment_bytes=int(
                os.environ.get("OFFLINE_TUTOR_MAX_ATTACHMENT_BYTES", str(5_000_000))
            ),
        )
