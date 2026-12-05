"""Deterministic removal of prose while preserving recommendations and source conditions."""

from __future__ import annotations

from typing import Any

from prydwen.core.models import Model

from .models.builds import CharacterBuild, SkillInfo, Synergy
from .models.common import CharacterIdentity, ReviewInfo
from .models.sections import CharacterProfile, ProfileSkill, ProfileUpgrade, SkillEffect


def concise_build(data: CharacterBuild) -> CharacterBuild:
    """Remove narrative sections; keep every option, measurement, parameter, and qualifying note."""

    def visit(value: Any) -> Any:
        if isinstance(value, ReviewInfo):
            return value
        if isinstance(value, Model):
            updates = {name: visit(getattr(value, name)) for name in type(value).model_fields}
            if "content" in updates:
                updates["content"] = []
            if isinstance(value, (CharacterIdentity, SkillInfo, SkillEffect)):
                updates["description"] = None
            if isinstance(value, (ProfileSkill, ProfileUpgrade)):
                updates["description"] = []
            if isinstance(value, ProfileSkill):
                updates["description_template"] = None
            if isinstance(value, CharacterProfile):
                updates["overview"] = []
            if isinstance(value, Synergy):
                updates.update(note="", snippet=None)
            return value.model_copy(update=updates)
        if isinstance(value, list):
            return [visit(child) for child in value]
        if isinstance(value, dict):
            return {key: visit(child) for key, child in value.items()}
        return value

    result: CharacterBuild = visit(data)
    return result.model_copy(
        update={
            "detailed": False,
            "page_sections": [],
            "review_sections": [],
            "review_notes": [],
            "calculations": [],
            "team_comments": [],
            "synergy_intro": None,
        }
    )
