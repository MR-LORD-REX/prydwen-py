"""Full HSR character extraction, retaining the legacy and current source layouts."""

from __future__ import annotations

from typing import Any

from prydwen.core.models import Diagnostic
from prydwen.exceptions import UpstreamSchemaError
from prydwen.parsing.document import Document, text
from prydwen.parsing.embedded import mapping

from ..identity import NanokaIndex, normalize_name
from ..models.builds import CharacterBuild, SourceMeta, TracePriority
from .build_common import _identity, _next_character_props, _stats
from .build_current import current_build
from .build_gear import _parse_cones, _parse_relics, _parse_stats
from .build_skills import (
    _parse_investment,
    _parse_major_traces,
    _parse_review_notes,
    _parse_skills,
    _parse_trace,
    _parse_trace_bonus,
    _trace_steps,
)
from .build_teams import (
    TEAM_MODES,
    _parse_editorial_teams,
    _parse_embedded_teams,
    _parse_synergies,
    _parse_teams,
)
from .common import character_identity, source_slug
from .references import source_icon


def _legacy_build(
    document: Document, nanoka: NanokaIndex, identifier: int | None, props: dict[str, Any]
) -> dict[str, Any]:
    """Port every original HSR Cards extraction field without local snapshot reads."""
    soup = document.soup
    section = soup.select_one("div.section-build")
    tab = section.find_parent("div", class_="tab-inside") if section else None
    tab = tab or section
    cones = _parse_cones(section, nanoka, props.get("coneBuilds")) if section else []
    relics, mixed = _parse_relics(section, nanoka) if section else ([], [])
    choices, substats, substats_raw, targets, target_notes = (
        _parse_stats(section, nanoka) if section else ([], [], None, [], [])
    )
    trace = _parse_trace(section) if section else TracePriority()
    trace = trace.model_copy(update={"skill_steps": _trace_steps(trace, identifier, nanoka)})
    synergy_intro, synergies = _parse_synergies(tab, nanoka) if tab else (None, [])
    teams = _parse_embedded_teams(props, nanoka) or (_parse_teams(tab, nanoka) if tab else [])
    stats = props.get("statBuilds") or []
    return {
        "build_name": stats[0].get("name") if stats and isinstance(stats[0], dict) else None,
        "stats": _stats(soup),
        "light_cones": cones,
        "relic_sets": relics,
        "mixed_relic_sets": mixed,
        "main_stats": choices,
        "substats": substats,
        "substats_raw": substats_raw,
        "stat_targets": targets,
        "stat_target_notes": target_notes,
        "trace_priority": trace,
        "trace_bonuses": _parse_trace_bonus(soup, nanoka),
        "skills": _parse_skills(soup, identifier, nanoka),
        "major_traces": _parse_major_traces(soup, identifier, nanoka),
        "investment": _parse_investment(soup, nanoka),
        "review_notes": _parse_review_notes(soup),
        "editorial_teams": _parse_editorial_teams(tab, nanoka) if tab else [],
        "synergies": synergies,
        "synergy_intro": synergy_intro,
        "teams": teams,
        "team_comments": [text(node) for node in tab.find_all("p", recursive=False) if text(node)]
        if tab
        else [],
        "notes": [
            text(node) for node in section.select(":scope > p, .build-stats > .information") if text(node)
        ]
        if section
        else [],
        "warnings": ["Multiple named stat builds in source; verify build-specific associations"]
        if len(stats) > 1
        else [],
    }


def parse_character_build(
    document: Document, *, nanoka: NanokaIndex, expected_identifier: str | None = None
) -> CharacterBuild:
    """Validate the page owner and assemble complete data for downstream HSR guide rendering."""
    slug = source_slug(document.url, "characters")
    if expected_identifier is not None and slug != expected_identifier:
        raise UpstreamSchemaError("Character guide redirected to another form")
    props = _next_character_props(document.soup, slug)
    record = mapping(
        document.records,
        lambda row: row.get("slug") == slug and isinstance(row.get("name"), str) and "path" in row,
    )
    if record:
        identity = character_identity(record, nanoka, document)
        heading = text(document.soup.select_one("h1"))
        if not heading or not normalize_name(heading).startswith(normalize_name(identity.name)):
            raise UpstreamSchemaError("Character guide heading conflicts with the expected owner")
        identity = identity.model_copy(
            update={
                "last_updated": text(document.soup.select_one(".hero-copy .freshness strong")) or None,
                "description": text(
                    document.soup.select_one(
                        ".overview-cms-intro, .hsr-overview-copy, .char-intro .rte-plain"
                    )
                )
                or None,
            }
        )
        document.used_embedded = True
    else:
        if document.soup.select_one(".character-top, .character-intro") is None:
            raise UpstreamSchemaError("Character guide has no recognizable owner section")
        identity = _identity(document.soup, slug, document.url, nanoka)
    current = document.soup.select_one(".hsr-hero-name") is not None
    if current:
        identity = identity.model_copy(
            update={
                "drawcard": source_icon(
                    document.soup.select_one(".hero-portrait img"), document, identity.drawcard
                ),
                "element_icon": source_icon(
                    document.soup.select_one(".hero-chips .element img"), document, identity.element_icon
                ),
                "path_icon": source_icon(
                    document.soup.select_one(".hero-chips .path img"), document, identity.path_icon
                ),
            }
        )
    values = (
        current_build(document, nanoka, identity.nanoka_id)
        if current
        else _legacy_build(document, nanoka, identity.nanoka_id, props)
    )
    sections = {
        "has_build_section": document.soup.select_one("#build .hsr-build-card, .section-build") is not None,
        "has_light_cones": bool(values.get("light_cones")),
        "has_relics": bool(values.get("relic_sets")),
        "has_main_stats": bool(values.get("main_stats")),
        "has_stat_targets": bool(values.get("stat_targets")),
        "has_trace_priority": bool(values.get("trace_priority") and values["trace_priority"].skills),
        "has_trace_bonuses": bool(values.get("trace_bonuses")),
        "has_skills": bool(values.get("skills")),
        "has_teams": any(mode.variants for mode in values.get("teams", [])),
        "has_editorial_teams": bool(values.get("editorial_teams")),
        "has_synergies": bool(values.get("synergies")),
        "has_source_updated": bool(identity.last_updated),
        "has_analytics": bool(values.get("analytics") and values["analytics"].available),
    }
    warnings = values.pop("warnings", [])
    for key, message in (
        ("has_build_section", "Build and teams section not published"),
        ("has_light_cones", "No Light Cone recommendations published"),
        ("has_relics", "No relic recommendations published"),
        ("has_main_stats", "No main stat recommendations published"),
    ):
        if not sections[key]:
            warnings.append(message)
            document.diagnostics.append(
                Diagnostic(code="guide_section_unavailable", message=message, record_key=slug, field_path=key)
            )
    if identity.nanoka_id is None:
        warnings.append("Official character ID could not be resolved against live Nanoka data")
    updates = {
        text(node.select_one(".name")): text(node.select_one(".info"))
        for node in document.soup.select(".last-update .element")
        if text(node.select_one(".name"))
    }
    if props and isinstance(props.get("updatedAt"), str):
        updates["updatedAt"] = props["updatedAt"]
    selected = document.soup.select_one(
        ".tier-list-switcher .option.selected, .hsr-common-teams .mode-tile.selected"
    )
    primary_mode = next(
        (key for key, label in TEAM_MODES if selected and text(selected).casefold() == label.casefold()), None
    )
    source = document.source()
    return CharacterBuild(
        source=source,
        diagnostics=document.diagnostics,
        nanoka=nanoka.provenance,
        generated_at=document.fetched_at,
        character=identity,
        warnings=warnings,
        sections=sections,
        source_meta=SourceMeta(
            url=document.url,
            fetched_at=document.fetched_at,
            last_updated=identity.last_updated,
            last_review_update=next(
                (value for key, value in updates.items() if "review" in key.casefold()), None
            ),
            last_major_build_update=next(
                (value for key, value in updates.items() if "major build" in key.casefold()), None
            ),
            primary_mode=primary_mode,
            html_sha256=source.content_sha256,
            website_updates=updates,
            parser_version="3",
        ),
        **values,
    )
