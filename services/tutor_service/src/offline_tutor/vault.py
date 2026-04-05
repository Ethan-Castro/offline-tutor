from __future__ import annotations

import json
import re
from hashlib import sha1
from pathlib import Path
from typing import Any

from .models import IndexedDocument, SyncedDocument

WIKILINK_PATTERN = re.compile(r"\[\[([^\]|#]+)")
INLINE_TAG_PATTERN = re.compile(r"(?<!\w)#([a-zA-Z][\w/-]+)")
EMBED_PATTERN = re.compile(r"!\[\[([^\]|#]+)")
MARKDOWN_MEDIA_PATTERN = re.compile(r"!\[[^\]]*]\(([^)]+)\)")
HEADING_PATTERN = re.compile(r"^#+\s+(.*)$", re.MULTILINE)


def _document_id(path: str) -> str:
    return sha1(path.encode("utf-8")).hexdigest()


def parse_frontmatter(raw_content: str) -> tuple[dict[str, Any], str]:
    if not raw_content.startswith("---\n"):
        return {}, raw_content

    parts = raw_content.split("\n---\n", 1)
    if len(parts) != 2:
        return {}, raw_content

    header, body = parts
    frontmatter_text = header.removeprefix("---\n")
    frontmatter: dict[str, Any] = {}
    current_key: str | None = None

    for line in frontmatter_text.splitlines():
        if not line.strip():
            continue
        if line.startswith("  - ") or line.startswith("- "):
            if current_key is not None:
                frontmatter.setdefault(current_key, [])
                frontmatter[current_key].append(line.split("- ", 1)[1].strip())
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value:
            frontmatter[key] = value
            current_key = None
        else:
            frontmatter[key] = []
            current_key = key
    return frontmatter, body


def markdown_to_text(raw_content: str) -> str:
    _, body = parse_frontmatter(raw_content)
    text = re.sub(r"`([^`]+)`", r"\1", body)
    text = re.sub(r"\[\[([^\]|#]+)\|?([^\]]+)?\]\]", lambda m: m.group(2) or m.group(1), text)
    text = re.sub(r"!\[[^\]]*]\(([^)]+)\)", r"\1", text)
    text = re.sub(r"\[(.*?)\]\((.*?)\)", r"\1", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*_>~-]", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_headings(raw_content: str) -> list[str]:
    _, body = parse_frontmatter(raw_content)
    return [match.group(1).strip() for match in HEADING_PATTERN.finditer(body)]


def extract_links(raw_content: str) -> list[str]:
    return sorted(set(match.group(1).strip() for match in WIKILINK_PATTERN.finditer(raw_content)))


def extract_tags(raw_content: str, frontmatter: dict[str, Any]) -> list[str]:
    tags = set()
    frontmatter_tags = frontmatter.get("tags", [])
    if isinstance(frontmatter_tags, str):
        tags.add(frontmatter_tags)
    else:
        tags.update(str(tag) for tag in frontmatter_tags)
    tags.update(match.group(1) for match in INLINE_TAG_PATTERN.finditer(raw_content))
    return sorted(tag.strip() for tag in tags if tag.strip())


def extract_attachments(raw_content: str) -> list[str]:
    attachments = {match.group(1).strip() for match in EMBED_PATTERN.finditer(raw_content)}
    attachments.update(match.group(1).strip() for match in MARKDOWN_MEDIA_PATTERN.finditer(raw_content))
    return sorted(item for item in attachments if item)


def _normalize_title(path: str) -> str:
    return Path(path).stem.replace("-", " ").replace("_", " ").strip()


def document_from_markdown(path: Path, root: Path) -> IndexedDocument:
    raw_content = path.read_text(encoding="utf-8")
    relative_path = path.relative_to(root).as_posix()
    frontmatter, _ = parse_frontmatter(raw_content)
    title = str(frontmatter.get("title") or _normalize_title(relative_path))
    return IndexedDocument(
        id=_document_id(relative_path),
        path=relative_path,
        title=title,
        text=markdown_to_text(raw_content),
        raw_content=raw_content,
        subject=_maybe_string(frontmatter.get("subject")),
        grade_band=_maybe_string(frontmatter.get("grade_band")),
        concepts=_string_list(frontmatter.get("concepts")),
        tags=extract_tags(raw_content, frontmatter),
        links=extract_links(raw_content),
        attachments=extract_attachments(raw_content),
        headings=extract_headings(raw_content),
        prerequisites=_string_list(frontmatter.get("prerequisites")),
        frontmatter=frontmatter,
        source_type="note",
    )


def document_from_canvas(path: Path, root: Path) -> IndexedDocument:
    payload = json.loads(path.read_text(encoding="utf-8"))
    relative_path = path.relative_to(root).as_posix()
    node_labels: list[str] = []
    links: list[str] = []
    attachments: list[str] = []

    for node in payload.get("nodes", []):
        if node.get("text"):
            node_labels.append(str(node["text"]))
        if node.get("file"):
            target = str(node["file"])
            links.append(target)
            attachments.append(target)

    text = "\n".join(node_labels).strip() or f"Canvas map {Path(relative_path).stem}"
    return IndexedDocument(
        id=_document_id(relative_path),
        path=relative_path,
        title=Path(relative_path).stem,
        text=text,
        raw_content=json.dumps(payload),
        links=sorted(set(links)),
        attachments=sorted(set(attachments)),
        source_type="canvas",
    )


def documents_from_sync(sync_documents: list[SyncedDocument]) -> list[IndexedDocument]:
    indexed: list[IndexedDocument] = []
    for doc in sync_documents:
        frontmatter = doc.frontmatter
        title = doc.title or str(frontmatter.get("title") or _normalize_title(doc.path))
        indexed.append(
            IndexedDocument(
                id=_document_id(doc.path),
                path=doc.path,
                title=title,
                text=markdown_to_text(doc.content) if doc.source_type == "note" else doc.content,
                raw_content=doc.content,
                subject=_maybe_string(frontmatter.get("subject")),
                grade_band=_maybe_string(frontmatter.get("grade_band")),
                concepts=_string_list(frontmatter.get("concepts")),
                tags=sorted(set(doc.tags) | set(_string_list(frontmatter.get("tags")))),
                links=sorted(set(doc.links) | set(extract_links(doc.content))),
                attachments=sorted(set(doc.attachments) | set(extract_attachments(doc.content))),
                headings=extract_headings(doc.content) if doc.source_type == "note" else [],
                prerequisites=_string_list(frontmatter.get("prerequisites")),
                frontmatter=frontmatter,
                source_type=doc.source_type,
            )
        )
    return indexed


def load_vault_documents(root: Path) -> list[IndexedDocument]:
    documents: list[IndexedDocument] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() == ".md":
            documents.append(document_from_markdown(path, root))
        elif path.suffix.lower() == ".canvas":
            documents.append(document_from_canvas(path, root))
    return documents


def _maybe_string(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()] if str(value).strip() else []
