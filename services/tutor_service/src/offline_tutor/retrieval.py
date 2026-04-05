from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import re

from .models import IndexedDocument, SourceExcerpt

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def chunk_document(document: IndexedDocument, target_size: int = 700) -> list[tuple[str, str]]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", document.text) if part.strip()]
    chunks: list[tuple[str, str]] = []
    buffer = ""

    for paragraph in paragraphs:
        candidate = f"{buffer}\n\n{paragraph}".strip() if buffer else paragraph
        if len(candidate) <= target_size:
            buffer = candidate
            continue
        if buffer:
            chunks.append((document.path, buffer))
        buffer = paragraph

    if buffer:
        chunks.append((document.path, buffer))

    if not chunks and document.text:
        chunks.append((document.path, document.text))
    return chunks


@dataclass(slots=True)
class ChunkRecord:
    path: str
    title: str
    excerpt: str
    tokens: Counter[str]


class RetrievalIndex:
    def __init__(self, documents: list[IndexedDocument]) -> None:
        self.documents = documents
        self.chunk_records: list[ChunkRecord] = []
        self.document_lookup = {doc.path: doc for doc in documents}
        self.idf: dict[str, float] = {}
        self._build()

    def _build(self) -> None:
        doc_freq: Counter[str] = Counter()
        for document in self.documents:
            for _, chunk in chunk_document(document):
                tokens = tokenize(chunk)
                if not tokens:
                    continue
                token_counts = Counter(tokens)
                self.chunk_records.append(
                    ChunkRecord(
                        path=document.path,
                        title=document.title,
                        excerpt=chunk[:700].strip(),
                        tokens=token_counts,
                    )
                )
                doc_freq.update(set(token_counts.keys()))

        chunk_total = max(len(self.chunk_records), 1)
        self.idf = {
            token: math.log((chunk_total + 1) / (freq + 1)) + 1.0 for token, freq in doc_freq.items()
        }

    def query(self, question: str, limit: int = 6, note_path: str | None = None) -> list[SourceExcerpt]:
        query_tokens = tokenize(question)
        if not query_tokens:
            return []

        query_counts = Counter(query_tokens)
        ranked: list[tuple[float, ChunkRecord]] = []

        for record in self.chunk_records:
            score = 0.0
            for token, qtf in query_counts.items():
                if token not in record.tokens:
                    continue
                tf = 1 + math.log(record.tokens[token])
                score += qtf * tf * self.idf.get(token, 1.0)

            if note_path and record.path == note_path:
                score += 1.5

            if score > 0:
                ranked.append((score / max(len(record.tokens), 1), record))

        ranked.sort(key=lambda item: item[0], reverse=True)

        seen_paths: set[tuple[str, str]] = set()
        results: list[SourceExcerpt] = []
        for score, record in ranked:
            key = (record.path, record.excerpt)
            if key in seen_paths:
                continue
            seen_paths.add(key)
            results.append(
                SourceExcerpt(
                    path=record.path,
                    title=record.title,
                    excerpt=record.excerpt,
                    score=round(score, 4),
                )
            )
            if len(results) >= limit:
                break
        return results
