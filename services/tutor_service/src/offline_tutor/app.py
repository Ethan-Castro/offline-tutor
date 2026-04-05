from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .config import Settings
from .models import AskRequest, IndexRequest, IndexResponse, SyncRequest, TutorResponse
from .providers.base import ProviderError
from .service import TutorEngine


def create_app() -> FastAPI:
    settings = Settings.from_env()
    engine = TutorEngine(settings)

    app = FastAPI(title="Offline Tutor Service", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, object]:
        return engine.health()

    @app.post("/index", response_model=IndexResponse)
    def index_vault(request: IndexRequest) -> IndexResponse:
        if not request.vault_path:
            raise HTTPException(status_code=400, detail="vault_path is required")
        return engine.index_vault(request.vault_path, include_seed=request.include_seed)

    @app.post("/sync", response_model=IndexResponse)
    def sync(request: SyncRequest) -> IndexResponse:
        return engine.sync_documents(request)

    @app.post("/ask", response_model=TutorResponse)
    def ask(request: AskRequest) -> TutorResponse:
        try:
            return engine.ask(request)
        except ProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.get("/graph")
    def graph() -> dict[str, object]:
        return engine.graph_snapshot().model_dump()

    return app
