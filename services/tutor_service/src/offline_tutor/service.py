from __future__ import annotations

import json
from pathlib import Path

from .config import Settings
from .graph import build_knowledge_graph, describe_graph_context
from .models import (
    AskRequest,
    IndexResponse,
    IndexedDocument,
    KnowledgeGraph,
    SourceExcerpt,
    SyncRequest,
    TutorGenerationInput,
    TutorResponse,
)
from .providers.base import ProviderError, TutorProvider
from .providers.heuristic import HeuristicTutorProvider
from .providers.http_json import HttpJsonTutorProvider
from .providers.ollama import OllamaTutorProvider
from .providers.openai_compatible import OpenAICompatibleTutorProvider
from .retrieval import RetrievalIndex
from .vault import documents_from_sync, load_vault_documents


class TutorEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.documents: dict[str, IndexedDocument] = {}
        self.graph = KnowledgeGraph()
        self.retrieval = RetrievalIndex([])
        self.local_provider = self._build_local_provider()
        self.cloud_provider = self._build_cloud_provider()
        self._load_state()
        if not self.documents and self.settings.curriculum_seed_dir.exists():
            self.index_vault(self.settings.curriculum_seed_dir, include_seed=False)

    def health(self) -> dict[str, object]:
        return {
            "ok": True,
            "documents": len(self.documents),
            "chunks": len(self.retrieval.chunk_records),
            "provider": self.local_provider.name,
            "cloud_fallback_available": self.cloud_provider is not None,
        }

    def index_vault(self, vault_path: str | Path, include_seed: bool = True) -> IndexResponse:
        documents = load_vault_documents(Path(vault_path))
        if include_seed and self.settings.curriculum_seed_dir.exists():
            documents.extend(load_vault_documents(self.settings.curriculum_seed_dir))
        self.documents = {document.path: document for document in documents}
        self._rebuild_state()
        return self._stats()

    def sync_documents(self, request: SyncRequest) -> IndexResponse:
        incoming = documents_from_sync(request.documents)
        for document in incoming:
            self.documents[document.path] = document
        self._rebuild_state()
        return self._stats()

    def ask(self, request: AskRequest) -> TutorResponse:
        max_chunks = request.max_chunks or self.settings.default_max_chunks
        retrieved_sources = self.retrieval.query(
            request.question,
            limit=max_chunks,
            note_path=request.note_path,
        )

        if request.selection_text.strip():
            retrieved_sources.insert(
                0,
                SourceExcerpt(
                    path=request.note_path or "current-selection",
                    title="Current Selection",
                    excerpt=request.selection_text.strip()[:700],
                    score=10.0,
                ),
            )

        payload = TutorGenerationInput(
            question=request.question,
            mode=request.mode,
            note_path=request.note_path,
            selection_text=request.selection_text,
            note_text=request.note_text,
            attachments=[
                attachment
                for attachment in request.attachments
                if attachment.size_bytes <= self.settings.max_attachment_bytes
            ],
            sources=retrieved_sources[:max_chunks],
            graph_context=describe_graph_context(self.graph, request.note_path),
        )

        try:
            return self.local_provider.generate(payload)
        except ProviderError:
            if not (request.allow_cloud_fallback and self.settings.allow_cloud_fallback and self.cloud_provider):
                raise

        response = self.cloud_provider.generate(payload)
        response.provider = self.cloud_provider.name
        response.fallback_used = True
        return response

    def graph_snapshot(self) -> KnowledgeGraph:
        return self.graph

    def _stats(self) -> IndexResponse:
        return IndexResponse(
            document_count=len(self.documents),
            chunk_count=len(self.retrieval.chunk_records),
            graph_nodes=len(self.graph.nodes),
            graph_edges=len(self.graph.edges),
        )

    def _rebuild_state(self) -> None:
        documents = list(self.documents.values())
        self.graph = build_knowledge_graph(documents)
        self.retrieval = RetrievalIndex(documents)
        self._persist_state()

    def _persist_state(self) -> None:
        documents_path = self.settings.data_dir / "documents.json"
        graph_path = self.settings.data_dir / "graph.json"
        documents_path.write_text(
            json.dumps([document.model_dump() for document in self.documents.values()], indent=2),
            encoding="utf-8",
        )
        graph_path.write_text(
            self.graph.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def _load_state(self) -> None:
        documents_path = self.settings.data_dir / "documents.json"
        graph_path = self.settings.data_dir / "graph.json"
        if documents_path.exists():
            payload = json.loads(documents_path.read_text(encoding="utf-8"))
            self.documents = {
                document["path"]: IndexedDocument.model_validate(document) for document in payload
            }
        if graph_path.exists():
            self.graph = KnowledgeGraph.model_validate_json(graph_path.read_text(encoding="utf-8"))
        if self.documents:
            self.retrieval = RetrievalIndex(list(self.documents.values()))

    def _build_local_provider(self) -> TutorProvider:
        match self.settings.local_provider:
            case "heuristic":
                return HeuristicTutorProvider()
            case "http-json":
                if not self.settings.local_endpoint:
                    raise ValueError("OFFLINE_TUTOR_LOCAL_ENDPOINT is required for http-json provider")
                return HttpJsonTutorProvider(
                    endpoint=self.settings.local_endpoint,
                    timeout_seconds=self.settings.request_timeout_seconds,
                    name="gemma-http-bridge",
                )
            case "ollama":
                endpoint = self.settings.local_endpoint or "http://127.0.0.1:11434"
                return OllamaTutorProvider(
                    endpoint=endpoint,
                    model=self.settings.local_model,
                    timeout_seconds=self.settings.request_timeout_seconds,
                )
            case other:
                raise ValueError(f"Unsupported local provider: {other}")

    def _build_cloud_provider(self) -> TutorProvider | None:
        if not (
            self.settings.cloud_provider == "openai-compatible"
            and self.settings.cloud_endpoint
            and self.settings.cloud_api_key
        ):
            return None
        return OpenAICompatibleTutorProvider(
            endpoint=self.settings.cloud_endpoint,
            api_key=self.settings.cloud_api_key,
            model=self.settings.cloud_model,
            timeout_seconds=self.settings.request_timeout_seconds,
        )
