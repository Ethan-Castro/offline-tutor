from __future__ import annotations

from .models import AttachmentInput, TutorGenerationInput


def tutor_contract() -> str:
    return (
        "You are a local, kid-safe tutor. Explain clearly, cite the supplied sources, "
        "do not invent outside facts, and keep the answer grounded in the provided material. "
        "If the context is insufficient, say so plainly. "
        "Return valid JSON matching this shape exactly: "
        '{"summary": string, "answer_markdown": string, "sources": array, '
        '"follow_up_questions": array, "practice_tasks": array, '
        '"safety_flags": array, "provider": string, "fallback_used": boolean}.'
    )


def render_attachment_summary(attachments: list[AttachmentInput]) -> str:
    if not attachments:
        return "No attachments provided."
    lines = ["Attachments:"]
    for attachment in attachments:
        lines.append(f"- {attachment.name} ({attachment.media_type}, {attachment.size_bytes} bytes)")
    return "\n".join(lines)


def render_sources(payload: TutorGenerationInput) -> str:
    if not payload.sources:
        return "No indexed sources were retrieved."

    lines = ["Retrieved sources:"]
    for source in payload.sources:
        lines.append(f"- {source.title} [{source.path}] score={source.score}: {source.excerpt}")
    return "\n".join(lines)


def build_system_prompt() -> str:
    return tutor_contract()


def build_user_prompt(payload: TutorGenerationInput) -> str:
    graph_context = (
        "Graph neighbors:\n- " + "\n- ".join(payload.graph_context)
        if payload.graph_context
        else "Graph neighbors: none"
    )
    return "\n\n".join(
        [
            f"Mode: {payload.mode}",
            f"Question: {payload.question}",
            f"Active note: {payload.note_path or 'none'}",
            f"Selection:\n{payload.selection_text or 'none'}",
            f"Current note text:\n{payload.note_text or 'none'}",
            render_sources(payload),
            render_attachment_summary(payload.attachments),
            graph_context,
        ]
    )
