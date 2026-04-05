from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class SourceExcerpt(BaseModel):
    path: str
    title: str
    excerpt: str
    score: float


class AttachmentInput(BaseModel):
    name: str
    media_type: str
    base64_content: str = ""
    size_bytes: int = 0


class SyncedDocument(BaseModel):
    path: str
    title: str | None = None
    content: str
    frontmatter: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    attachments: list[str] = Field(default_factory=list)
    source_type: Literal["note", "canvas"] = "note"


class IndexedDocument(BaseModel):
    id: str
    path: str
    title: str
    text: str
    raw_content: str = ""
    subject: str | None = None
    grade_band: str | None = None
    concepts: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    attachments: list[str] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    frontmatter: dict[str, Any] = Field(default_factory=dict)
    source_type: Literal["note", "canvas"] = "note"


class GraphNode(BaseModel):
    id: str
    type: str
    label: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: str


class KnowledgeGraph(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class IndexRequest(BaseModel):
    vault_path: str | None = None
    include_seed: bool = True


class IndexResponse(BaseModel):
    document_count: int
    chunk_count: int
    graph_nodes: int
    graph_edges: int


class SyncRequest(BaseModel):
    documents: list[SyncedDocument]


class TutorGenerationInput(BaseModel):
    question: str
    mode: Literal["tutor", "quiz", "study-plan"] = "tutor"
    note_path: str | None = None
    selection_text: str = ""
    note_text: str = ""
    attachments: list[AttachmentInput] = Field(default_factory=list)
    sources: list[SourceExcerpt] = Field(default_factory=list)
    graph_context: list[str] = Field(default_factory=list)


class AskRequest(BaseModel):
    question: str
    mode: Literal["tutor", "quiz", "study-plan"] = "tutor"
    note_path: str | None = None
    selection_text: str = ""
    note_text: str = ""
    attachments: list[AttachmentInput] = Field(default_factory=list)
    max_chunks: int | None = None
    allow_cloud_fallback: bool = False


class TutorResponse(BaseModel):
    summary: str
    answer_markdown: str
    sources: list[SourceExcerpt] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    practice_tasks: list[str] = Field(default_factory=list)
    safety_flags: list[str] = Field(default_factory=list)
    provider: str
    fallback_used: bool = False
