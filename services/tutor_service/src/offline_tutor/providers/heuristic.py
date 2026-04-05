from __future__ import annotations

import re

from ..models import SourceExcerpt, TutorGenerationInput, TutorResponse
from .base import TutorProvider

UNSAFE_PATTERN = re.compile(r"\b(self-harm|suicide|weapon|kill|violence|abuse)\b", re.IGNORECASE)


class HeuristicTutorProvider(TutorProvider):
    name = "heuristic-local"

    def generate(self, payload: TutorGenerationInput) -> TutorResponse:
        safety_flags = []
        if UNSAFE_PATTERN.search(payload.question):
            safety_flags.append("review_required")

        sources = payload.sources[:4]
        key_source = sources[0] if sources else None
        summary = self._summary(payload, sources)
        answer_markdown = self._answer_markdown(payload, key_source, sources, safety_flags)
        follow_up_questions = self._follow_up_questions(payload, sources)
        practice_tasks = self._practice_tasks(payload, sources)
        return TutorResponse(
            summary=summary,
            answer_markdown=answer_markdown,
            sources=sources,
            follow_up_questions=follow_up_questions,
            practice_tasks=practice_tasks,
            safety_flags=safety_flags,
            provider=self.name,
            fallback_used=False,
        )

    def _summary(self, payload: TutorGenerationInput, sources: list[SourceExcerpt]) -> str:
        if not sources:
            return "The tutor answered from the current note context because no indexed source matched strongly."
        titles = ", ".join(source.title for source in sources[:2])
        return f"Answered the {payload.mode} request using {titles}."

    def _answer_markdown(
        self,
        payload: TutorGenerationInput,
        key_source: SourceExcerpt | None,
        sources: list[SourceExcerpt],
        safety_flags: list[str],
    ) -> str:
        if safety_flags:
            return (
                "## Pause\n\n"
                "This question should be reviewed by a parent, teacher, or trusted adult before the tutor answers in detail."
            )

        lead = (
            f"Based on **{key_source.title}**, the main idea is:\n\n{key_source.excerpt}"
            if key_source
            else "I do not have enough indexed material yet, so I can only use the note text you sent with the question."
        )
        attachment_line = ""
        if payload.attachments:
            attachment_names = ", ".join(attachment.name for attachment in payload.attachments[:3])
            attachment_line = f"\n\nI also noticed these attached materials: {attachment_names}."

        if payload.mode == "quiz":
            quiz_items = "\n".join(
                f"1. {task}" if index == 0 else f"{index + 1}. {task}"
                for index, task in enumerate(self._practice_tasks(payload, sources))
            )
            return (
                "## Quick Quiz\n\n"
                f"{lead}{attachment_line}\n\n"
                "## Questions\n\n"
                f"{quiz_items}\n"
            )

        if payload.mode == "study-plan":
            plan_steps = "\n".join(
                [
                    "1. Read the main source once for the big idea.",
                    "2. Rewrite the important vocabulary in your own words.",
                    "3. Answer one practice question without looking back at the note.",
                    "4. Review the connected notes listed in the sources section.",
                ]
            )
            return (
                "## Study Plan\n\n"
                f"{lead}{attachment_line}\n\n"
                "## Next Steps\n\n"
                f"{plan_steps}\n"
            )

        source_lines = "\n".join(f"- {source.title} ({source.path})" for source in sources) or "- Current note"
        return (
            "## Explanation\n\n"
            f"{lead}{attachment_line}\n\n"
            "## How To Think About It\n\n"
            "Break the question into the key vocabulary, find the matching source, and explain the idea in your own words before answering.\n\n"
            "## Sources Used\n\n"
            f"{source_lines}\n"
        )

    def _follow_up_questions(
        self, payload: TutorGenerationInput, sources: list[SourceExcerpt]
    ) -> list[str]:
        base = [
            f"What is the most important vocabulary word in {sources[0].title}?" if sources else "Which part still feels confusing?",
            "Can you explain the idea without looking at the note?",
            "What evidence from the lesson supports your answer?",
        ]
        if payload.mode == "study-plan":
            base[0] = "Which note should you review first and why?"
        return base

    def _practice_tasks(self, payload: TutorGenerationInput, sources: list[SourceExcerpt]) -> list[str]:
        source_title = sources[0].title if sources else "the lesson"
        return [
            f"Write one sentence that teaches the main idea of {source_title}.",
            "Make a two-column list of vocabulary words and definitions.",
            "Answer the original question using one quoted detail from the note.",
        ]
