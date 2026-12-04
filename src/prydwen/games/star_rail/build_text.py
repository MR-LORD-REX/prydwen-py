"""Deterministic prose-only concise views; structural guide data always stays intact."""

from __future__ import annotations

import re
from typing import Any

from prydwen.core.models import Model

from .models.builds import CharacterBuild
from .models.common import ReviewInfo


def concise_text(value: str, highlights: list[str] | None = None) -> str:
    """Extract source sentences favoring emphasis, conditions, and actionable recommendations."""
    if len(value) <= 240:
        return value
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z"(])', value)
    if len(sentences) < 2:
        return value
    emphasis = highlights or []

    def score(sentence: str) -> int:
        """Prefer source emphasis and concrete conditions without rewriting their meaning."""
        return (
            sum(phrase.casefold() in sentence.casefold() for phrase in emphasis) * 5
            + len(
                re.findall(
                    r"\b(?:best|must|only|requires?|unless|when|however|instead|avoid|recommended|important)\b",
                    sentence,
                    re.I,
                )
            )
            * 2
            + bool(re.search(r"\d", sentence))
        )

    selected = {0}
    for index in sorted(
        range(1, len(sentences)), key=lambda position: (-score(sentences[position]), position)
    ):
        if len(selected) >= 2 or sum(len(sentences[position]) for position in selected) >= 220:
            break
        selected.add(index)
    return " ".join(sentences[index] for index in sorted(selected))


def concise_build(data: CharacterBuild) -> CharacterBuild:
    """Shorten source prose only; preserve all ranked records, conditions, and team slots."""
    fields = {
        "description",
        "reason",
        "note",
        "notes",
        "paragraphs",
        "review_notes",
        "team_comments",
        "synergy_intro",
    }

    def visit(value: Any, field: str = "") -> Any:
        """Copy every model and collection without projecting away renderer data."""
        if isinstance(value, ReviewInfo):
            return value
        if isinstance(value, Model):
            return value.model_copy(
                update={name: visit(getattr(value, name), name) for name in type(value).model_fields}
            )
        if isinstance(value, list):
            return [visit(child, field) for child in value]
        if isinstance(value, dict):
            return {key: visit(child, key) for key, child in value.items()}
        return concise_text(value) if isinstance(value, str) and field in fields else value

    result: CharacterBuild = visit(data)
    return result.model_copy(update={"detailed": False})
