"""Editorial parties retain explicit slot alternatives and their source role expressions."""

from __future__ import annotations

from urllib.parse import urlsplit

from prydwen.parsing.document import Document, attr, text

from ..identity import normalize_name
from ..models.builds import EditorTeam, EditorTeamMember, EditorTeamSlot
from ..models.sections import GuideEntity
from .content import content
from .references import References, source_icon


def _named_member(name: str, references: References) -> GuideEntity:
    """Join exact normalized source names, leaving unmatched alternatives explicitly unresolved."""
    candidates = [
        row for row in references.characters.values() if normalize_name(row["name"]) == normalize_name(name)
    ]
    if len(candidates) == 1:
        return references.character(candidates[0]["slug"], name)
    return GuideEntity(name=name, official_id=references.nanoka.character_id(name=name))


def parse_editorial_teams(document: Document, references: References) -> list[EditorTeam]:
    """Parse named parties and semicolon-delimited source role/alternative expressions."""
    teams = []
    for row in document.soup.select("#teams-synergies .hsr-team-row"):
        primary = []
        for index, anchor in enumerate(row.select(".hsr-team-member")):
            slug = urlsplit(attr(anchor, "href") or "").path.rstrip("/").rsplit("/", 1)[-1]
            member = references.character(slug, text(anchor.select_one(".hsr-team-member-name")))
            member = member.model_copy(
                update={
                    "icon": source_icon(anchor.select_one(".hsr-team-portrait img"), document, member.icon)
                }
            )
            primary.append(
                EditorTeamMember(
                    name=member.name,
                    slot=index + 1,
                    asset=member.icon,
                    character=member,
                    element=text(anchor.select_one(".hsr-team-member-element")) or None,
                )
            )
        description = row.select_one(".hsr-team-description")
        role_paragraph = (
            next((text(node) for node in description.select("p") if text(node).startswith("Roles:")), None)
            if description
            else None
        )
        role_slots = role_paragraph.removeprefix("Roles:").strip().split(";") if role_paragraph else []
        slots = []
        for index, primary_member in enumerate(primary):
            source_text = role_slots[index].strip() if len(role_slots) == len(primary) else None
            role, separator, choices = (source_text or "").partition(primary_member.name)
            members = [primary_member]
            if separator:
                role = role.strip()
                members = [primary_member.model_copy(update={"role": role})]
                if choices.strip().startswith("/"):
                    for choice in choices.strip().removeprefix("/").split("/"):
                        name = choice.strip()
                        if not name:
                            continue
                        alternative = _named_member(name, references)
                        members.append(
                            EditorTeamMember(
                                name=name,
                                slot=index + 1,
                                role=role,
                                asset=alternative.icon,
                                character=alternative,
                            )
                        )
            slots.append(
                EditorTeamSlot(
                    role=role.strip() or None if separator else None, source_text=source_text, members=members
                )
            )
        teams.append(
            EditorTeam(
                name=text(row.select_one(".hsr-team-name")),
                members=[member for slot in slots for member in slot.members],
                slots=slots,
                note=text(description) or None,
                tag=text(row.select_one(".hsr-team-tag")) or None,
                content=content(description, document),
            )
        )
    return teams
