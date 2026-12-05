"""Extract the current server-rendered HSR profile without discarding hidden tabs."""

from __future__ import annotations

import re
from typing import Any, Literal
from urllib.parse import urlsplit

from bs4 import Tag

from prydwen.core.models import Diagnostic
from prydwen.parsing.document import Document, attr, text
from prydwen.parsing.embedded import mapping

from ..identity import NanokaIndex, parse_score, parse_superimposition
from ..models.builds import (
    BuildRating,
    GuideSection,
    InvestmentGuide,
    InvestmentOption,
    LightConeRecommendation,
    RelicRecommendation,
    RelicWeightGroup,
    SkillInfo,
    StatChoice,
    StatTarget,
    Synergy,
    TeamMode,
    TeamVariant,
    TraceBonus,
    TracePriority,
    WeightClass,
)
from ..models.common import CharacterStats
from ..models.sections import PriorityEntry, SourcePriority, TeamMeasurement
from .analytics import MODES, parse_analytics
from .build_skills import _trace_steps
from .common import highlights
from .content import content, page_sections
from .editorial import parse_editorial_teams
from .profile import parse_profile
from .references import References, observation, source_icon


def _ranking_rows(
    document: Document, nanoka: NanokaIndex
) -> tuple[list[LightConeRecommendation], list[RelicWeightGroup]]:
    """Preserve rankings, superimpositions, specialist conditions, and mixed-set membership."""
    cones = []
    groups: list[RelicWeightGroup] = []
    for card in document.soup.select("#build .hsr-rank-card"):
        heading = text(card.select_one("h3"))
        is_cone = "hsr-light-cone-card" in (card.get("class") or [])
        slot: Literal["cavern", "planar"] = (
            "planar" if "planetary" in heading.casefold() or "planar" in heading.casefold() else "cavern"
        )
        weight = WeightClass.SPECIALIST if "specialist" in heading.casefold() else WeightClass.BEST
        recommendations = []
        for row_index, row in enumerate(card.select("tbody > tr")):
            rank_text = text(row.select_one(".rank-cell"))
            rank = int(rank_text) if rank_text.isdigit() else None
            score, score_text = parse_score(text(row.select_one(".percent-cell")))
            reason = text(row.select_one(".notes-cell")) or None
            items = row.select(".item-cell .hsr-gear-item")
            for item in items:
                name = text(item.select_one(".hsr-gear-name"))
                if not name:
                    continue
                if is_cone:
                    record = nanoka.light_cone(name)
                    rarity = attr(item.select_one(".hsr-gear-icon"), "data-rarity")
                    cones.append(
                        LightConeRecommendation(
                            name=name,
                            heading=heading,
                            rank=rank,
                            score=score,
                            score_text=score_text,
                            official_id=int(record["id"]) if record else None,
                            superimposition=parse_superimposition(text(item.select_one(".hsr-gear-badge"))),
                            rarity=int(rarity) if rarity else None,
                            weight=weight
                            if weight == WeightClass.SPECIALIST or row_index == 0
                            else WeightClass.ALTERNATIVE,
                            reason=reason,
                            asset=source_icon(
                                item.select_one("img"),
                                document,
                                nanoka.light_cone_asset(record) if record else None,
                            ),
                        )
                    )
                else:
                    record = nanoka.relic(name)
                    badge = text(item.select_one(".hsr-gear-badge"))
                    pieces_match = re.search(r"([24])\s*[- ]?\s*(?:pc|piece)", badge, re.I)
                    pieces = int(pieces_match[1]) if pieces_match else None
                    recommendations.append(
                        RelicRecommendation(
                            name=name,
                            rank=rank,
                            score=score,
                            score_text=score_text,
                            reason=reason,
                            official_id=int(record["id"]) if record else None,
                            pieces=pieces,
                            slot=slot,
                            weight=weight,
                            combination_id=f"{len(groups)}:{row_index}" if len(items) > 1 else None,
                            flex=slot == "cavern" and pieces == 2,
                            asset=source_icon(
                                item.select_one("img"),
                                document,
                                nanoka.relic_asset(record) if record else None,
                            ),
                        )
                    )
        if recommendations:
            groups.append(
                RelicWeightGroup(heading=heading, weight=weight, slot=slot, recommendations=recommendations)
            )
    return cones, groups


def _stats(document: Document, nanoka: NanokaIndex) -> dict[str, Any]:
    """Read displayed level stats, ordered stat alternatives, and qualified endgame targets."""
    choices = []
    for row in document.soup.select("#build .hsr-main-stat-row"):
        value = text(row.select_one(".hsr-main-stat-panel strong"))
        parts = re.split(r"\s*(>=|<=|[>=/]|\u2265|\u2264)\s*", value)
        values = [part for part in parts[::2] if part]
        choices.append(
            StatChoice(
                slot=text(row.select_one(".hsr-stat-tile span")),
                values=values,
                operators=parts[1::2],
                raw_text=text(row),
                icons=[nanoka.stat_asset(value) for value in values],
                slot_icon=source_icon(row.select_one(".hsr-stat-tile img"), document),
                note=text(row.select_one(".hsr-main-stat-comment, .hsr-main-stat-note")) or None,
            )
        )
    substats = document.soup.select_one("#build .substats-panel .hsr-priority-strip")
    substats_raw = attr(substats, "aria-label") or text(substats) or None
    skills = document.soup.select_one("#build .skills-panel .hsr-priority-strip")
    skill_text = attr(skills, "aria-label") or text(skills) or None
    trace = TracePriority(
        skills=skill_text,
        raw_text=skill_text,
        skill_operators=re.findall(r">=|<=|[>=/]|\u2265|\u2264", skill_text or ""),
    )
    targets = []
    for row in document.soup.select("#build .hsr-endgame-row"):
        stat = text(row.select_one(".hsr-stat-tile span"))
        target = text(row.select_one(".hsr-endgame-value .value"))
        notes = [text(node) for node in row.select("p") if text(node)] or [
            text(node) for node in row.select(".hsr-endgame-comment, .hsr-endgame-note") if text(node)
        ]
        if stat and target:
            targets.append(
                StatTarget(
                    stat=stat,
                    target=target,
                    notes=notes,
                    icon=source_icon(row.select_one(".hsr-stat-tile img"), document, nanoka.stat_asset(stat)),
                )
            )
    stat_values: dict[str, int] = {}
    labels = {"HP": "hp", "ATK": "atk", "DEF": "defence", "Speed": "speed", "SPD": "speed"}
    for row in document.soup.select(
        ".level-stat-grid > div, .level-stat, .level-stats-grid > div, .level-stats-grid > article"
    ):
        label = text(row.select_one(".stat-label, dt, span")).removeprefix("Base ")
        value = text(row.select_one(".stat-value, dd, strong"))
        if label in labels and re.fullmatch(r"[\d,]+", value):
            stat_values[labels[label]] = int(value.replace(",", ""))
    return {
        "main_stats": choices,
        "substats_raw": substats_raw,
        "substats": [
            part.strip()
            for part in re.split(r"\s*(?:>=|<=|[>=/]|\u2265|\u2264)\s*", substats_raw or "")
            if part.strip()
        ],
        "substat_priority": SourcePriority(
            steps=[
                PriorityEntry(
                    label=text(tile.select_one("span")), icon=source_icon(tile.select_one("img"), document)
                )
                for tile in document.soup.select("#build .substats-panel .hsr-priority-tile")
            ],
            operators=[
                text(node) for node in document.soup.select("#build .substats-panel .hsr-priority-operator")
            ],
            notes=[text(node) for node in document.soup.select("#build .substats-panel .hsr-priority-note")],
        ),
        "stat_targets": targets,
        "trace_priority": trace,
        "stats": CharacterStats(**stat_values),
    }


def _kit(document: Document, nanoka: NanokaIndex, identifier: int | None) -> dict[str, Any]:
    """Retain combat skills, major/minor traces, and Eidolon descriptions."""

    def skill(node: Tag, kind: str) -> SkillInfo:
        """Keep the exact source heading and selected-level description."""
        label = text(node.select_one(".talent-type")) or kind
        return SkillInfo(
            kind=label,
            name=text(node.select_one("h3")),
            description=text(node.select_one(".kit-description")) or None,
            icon=source_icon(
                node.select_one(".hsr-kit-icon"),
                document,
                nanoka.skill_asset(identifier, label) if kind == "Skill" else None,
            ),
            trace_level=text(node.select_one(".mini-label")) or None,
        )

    skills = [skill(node, "Skill") for node in document.soup.select(".hsr-skills-section article")]
    traces = [skill(node, "Major Trace") for node in document.soup.select("#hsr-major-traces article")]
    eidolons = [skill(node, "Eidolon") for node in document.soup.select("#hsr-eidolons article")]
    bonuses = [
        TraceBonus(
            stat=text(node.select_one("h3")),
            value=text(node.select_one(".hsr-minor-trace-value")),
            icon=source_icon(
                node.select_one("img"), document, nanoka.stat_asset(text(node.select_one("h3")))
            ),
        )
        for node in document.soup.select("#hsr-minor-traces article")
    ]
    return {"skills": skills, "major_traces": traces, "eidolons": eidolons, "trace_bonuses": bonuses}


def _rendered_teams(document: Document, references: References) -> list[TeamMode]:
    """Keep only the visible mode when its hidden datasets are not available."""
    root = document.soup.select_one(".hsr-common-teams")
    if root is None:
        return []
    selected = text(root.select_one(".mode-tile.selected"))
    mode = next(((key, label) for key, label in MODES if label == selected), None)
    if mode is None:
        return []
    document.diagnostics.append(
        Diagnostic(
            code="team_modes_unavailable",
            message="Only the rendered team mode is available; hidden modes were not inferred",
            field_path="teams",
        )
    )
    variants = []
    for table in root.select(".team-rankings table"):
        headings = [text(node.select_one(".eidolon-full") or node) for node in table.select("thead th")]
        for row in table.select("tbody > tr"):
            metrics = [text(node) for node in row.select("td.metric")]
            if len(metrics) != 3 or len(headings) != 5:
                continue
            members = []
            for anchor in row.select(".lineup a[href]"):
                slug = urlsplit(attr(anchor, "href") or "").path.rstrip("/").rsplit("/", 1)[-1]
                member = references.character(slug, attr(anchor.select_one("img"), "alt"))
                members.append(
                    member.model_copy(
                        update={"icon": source_icon(anchor.select_one("img"), document, member.icon)}
                    )
                )
            rank = text(row.select_one(".rank"))
            variants.append(
                TeamVariant(
                    characters=[member.name for member in members],
                    character_slugs=[member.slug or "" for member in members],
                    character_assets=[member.icon for member in members],
                    members=members,
                    rank=int(rank) if rank.isdecimal() else None,
                    application_rate=metrics[0],
                    performance=dict(zip(headings[3:], metrics[1:], strict=True)),
                    measurements=[
                        TeamMeasurement(
                            label=label,
                            value=observation(value, "cycles" if "cycles" in label.casefold() else "score"),
                        )
                        for label, value in zip(headings[3:], metrics[1:], strict=True)
                    ],
                )
            )
    return [
        TeamMode(
            mode="anomaly" if mode[0] == "aa" else mode[0],
            label=mode[1],
            variants=variants,
            source_path="dom.hsr-common-teams",
        )
    ]


def _teams(document: Document, nanoka: NanokaIndex) -> list[TeamMode]:
    """Read all embedded game modes, including those not currently selected in the DOM."""
    payload = mapping(
        document.records,
        lambda row: (
            isinstance(row.get("modes"), list)
            and any(
                isinstance(mode, dict) and "metricLabel" in mode and "rows" in mode for mode in row["modes"]
            )
        ),
    )
    if payload is None:
        return _rendered_teams(document, References(document, nanoka))
    document.used_embedded = True
    references = References(document, nanoka)
    portraits = payload.get("portraits") or {}
    teams = []
    for mode in payload["modes"]:
        variants = []
        for row in mode.get("rows", []):
            slugs = row.get("members") or []
            names, assets, members = [], [], []
            for slug in slugs:
                portrait = portraits.get(slug) or {}
                member = references.character(slug, portrait.get("name"), portrait.get("image"))
                members.append(member)
                names.append(member.name)
                assets.append(member.icon)
            variants.append(
                TeamVariant(
                    characters=names,
                    character_slugs=slugs,
                    character_assets=assets,
                    rank=row.get("rank"),
                    application_rate=row.get("appRate"),
                    performance={
                        mode["metricLabel"]: str(row.get("metric", "-")),
                        mode["metricLabelE1"]: str(row.get("metricE1", "-")),
                    },
                    members=members,
                    measurements=[
                        TeamMeasurement(
                            label=label,
                            value=observation(
                                str(row.get(key, "-")), "cycles" if "cycles" in label.casefold() else "score"
                            ),
                        )
                        for key, label in (
                            ("metric", mode["metricLabel"]),
                            ("metricE1", mode["metricLabelE1"]),
                        )
                    ],
                )
            )
        teams.append(
            TeamMode(
                mode="anomaly" if mode["key"] == "aa" else mode["key"],
                label=mode["label"],
                variants=variants,
                source_path=f"embedded.teams.{mode['key']}",
            )
        )
    return teams


def current_build(document: Document, nanoka: NanokaIndex, identifier: int | None) -> dict[str, Any]:
    """Assemble the current layout into the original HSR Cards renderer contracts."""
    cones, groups = _ranking_rows(document, nanoka)
    stats = _stats(document, nanoka)
    trace = stats["trace_priority"]
    steps = _trace_steps(trace, identifier, nanoka)
    tiles = document.soup.select("#build .skills-panel .hsr-priority-tile")
    stats["trace_priority"] = trace.model_copy(
        update={
            "skill_steps": [
                step.model_copy(
                    update={"asset": source_icon(tiles[index].select_one("img"), document, step.asset)}
                )
                if index < len(tiles)
                else step
                for index, step in enumerate(steps)
            ]
        }
    )
    references = References(document, nanoka)
    synergies = []
    for card in document.soup.select(".hsr-synergy-card"):
        names, assets, members = [], [], []
        for anchor in card.select(".hsr-synergy-heading"):
            slug = urlsplit(attr(anchor, "href") or "").path.rstrip("/").rsplit("/", 1)[-1]
            member = references.character(slug, text(anchor.select_one(".hsr-synergy-name")))
            member = member.model_copy(
                update={
                    "icon": source_icon(anchor.select_one(".hsr-synergy-portrait img"), document, member.icon)
                }
            )
            members.append(member)
            names.append(member.name)
            assets.append(member.icon)
        synergies.append(
            Synergy(
                characters=names,
                character_assets=assets,
                note=text(card.select_one(".hsr-synergy-description")),
                role=text(card.select_one(".hsr-synergy-role")) or None,
                members=members,
                content=content(card.select_one(".hsr-synergy-description"), document),
            )
        )
    sections = []
    for body in document.soup.select("#review .hsr-review-body"):
        parent = body.find_parent(["section", "article"])
        sections.append(
            GuideSection(
                title=(text(parent.select_one("h3, h4, h5")) if parent is not None else "Review"),
                paragraphs=[
                    text(node)
                    for node in body.find_all(["p", "li"])
                    if text(node) and (node.name == "p" or node.find("p") is None)
                ]
                or [text(body)],
                highlights=highlights(body),
                rows=[[text(cell) for cell in row.select("th, td")] for row in body.select("tr")],
                content=content(body, document),
            )
        )
    ratings = [
        BuildRating(
            role=text(role.select_one(".hsr-role-chip")),
            mode=text(box.select_one("p")),
            tier=text(box.select_one(".rating-box")),
            condition=text(group.select_one(":scope > .mini-label"))
            if (group := box.find_parent(class_="hsr-rating-group")) is not None
            else None,
        )
        for role in document.soup.select("#review .hsr-rating-role")
        for box in role.select(".rating-box-container")
    ]
    investment = InvestmentGuide()
    for card in document.soup.select("#build .hsr-build-card"):
        if "investment" in text(card.select_one("h3")).casefold():
            investment = InvestmentGuide(
                order=[InvestmentOption(label=text(item)) for item in card.select("ol > li")],
                notes=[text(node) for node in card.select("p") if text(node)],
            )
    notes = [
        text(node)
        for node in document.soup.select("#build .hsr-priority-note, #build .hsr-build-note")
        if text(node)
    ]
    editorial = parse_editorial_teams(document, references)
    analytics = parse_analytics(document, nanoka)
    teams = _teams(document, nanoka)
    phases: dict[str, str | None] = {mode.mode: mode.phase for mode in analytics.modes}
    teams = [
        mode.model_copy(update={"phase": phases.get("aa" if mode.mode == "anomaly" else mode.mode)})
        for mode in teams
    ]
    return {
        **stats,
        **_kit(document, nanoka, identifier),
        "light_cones": cones,
        "relic_sets": groups,
        "synergies": synergies,
        "teams": teams,
        "editorial_teams": editorial,
        "profile": parse_profile(document, nanoka, stats["stats"]),
        "analytics": analytics,
        "page_sections": page_sections(document),
        "review_sections": sections,
        "review_ratings": ratings,
        "review_notes": [
            f"{section.title}: {paragraph}"
            for section in sections
            if section.title.casefold() in {"pros", "cons"}
            for paragraph in section.paragraphs
        ],
        "investment": investment,
        "notes": notes,
    }
