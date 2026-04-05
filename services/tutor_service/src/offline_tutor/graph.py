from __future__ import annotations

from pathlib import Path

from .models import GraphEdge, GraphNode, IndexedDocument, KnowledgeGraph


def build_knowledge_graph(documents: list[IndexedDocument]) -> KnowledgeGraph:
    nodes: dict[str, GraphNode] = {}
    edges: set[tuple[str, str, str]] = set()

    path_index = {doc.path: doc for doc in documents}
    title_index = {doc.title: doc for doc in documents}
    stem_index = {Path(doc.path).with_suffix("").as_posix(): doc for doc in documents}

    for doc in documents:
        note_id = f"note:{doc.path}"
        nodes[note_id] = GraphNode(
            id=note_id,
            type=doc.source_type,
            label=doc.title,
            metadata={"path": doc.path, "subject": doc.subject, "grade_band": doc.grade_band},
        )

        if doc.subject:
            subject_id = f"subject:{doc.subject}"
            nodes.setdefault(subject_id, GraphNode(id=subject_id, type="subject", label=doc.subject))
            edges.add((note_id, subject_id, "belongs_to_subject"))

        for concept in doc.concepts:
            concept_id = f"concept:{concept}"
            nodes.setdefault(concept_id, GraphNode(id=concept_id, type="concept", label=concept))
            edges.add((note_id, concept_id, "mentions_concept"))

        for tag in doc.tags:
            tag_id = f"tag:{tag}"
            nodes.setdefault(tag_id, GraphNode(id=tag_id, type="tag", label=tag))
            edges.add((note_id, tag_id, "tagged_with"))

        for attachment in doc.attachments:
            attachment_id = f"attachment:{attachment}"
            nodes.setdefault(
                attachment_id,
                GraphNode(id=attachment_id, type="attachment", label=attachment),
            )
            edges.add((note_id, attachment_id, "embeds"))

        for prerequisite in doc.prerequisites:
            target = resolve_document_reference(prerequisite, path_index, title_index, stem_index)
            if target is not None:
                edges.add((note_id, f"note:{target.path}", "requires"))

        for link in doc.links:
            target = resolve_document_reference(link, path_index, title_index, stem_index)
            if target is not None:
                edges.add((note_id, f"note:{target.path}", "links_to"))

    return KnowledgeGraph(
        nodes=list(nodes.values()),
        edges=[GraphEdge(source=source, target=target, kind=kind) for source, target, kind in sorted(edges)],
    )


def resolve_document_reference(
    raw_reference: str,
    path_index: dict[str, IndexedDocument],
    title_index: dict[str, IndexedDocument],
    stem_index: dict[str, IndexedDocument],
) -> IndexedDocument | None:
    if raw_reference in path_index:
        return path_index[raw_reference]
    if raw_reference in title_index:
        return title_index[raw_reference]

    candidate = raw_reference.rstrip("/")
    if candidate in stem_index:
        return stem_index[candidate]
    if not candidate.endswith(".md") and f"{candidate}.md" in path_index:
        return path_index[f"{candidate}.md"]
    return None


def describe_graph_context(graph: KnowledgeGraph, note_path: str | None) -> list[str]:
    if note_path is None:
        return []

    note_id = f"note:{note_path}"
    neighbor_ids: list[str] = []
    for edge in graph.edges:
        if edge.source == note_id:
            neighbor_ids.append(edge.target)
        elif edge.target == note_id:
            neighbor_ids.append(edge.source)

    node_labels = {node.id: node.label for node in graph.nodes}
    return [node_labels[node_id] for node_id in neighbor_ids if node_id in node_labels][:8]
