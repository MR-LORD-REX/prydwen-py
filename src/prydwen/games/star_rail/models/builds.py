"""Full HSR Cards build contracts with shared SDK provenance and immutable models."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import Field

from prydwen.core.models import Model

from .common import AssetRef, CharacterIdentity, CharacterStats, ReviewInfo, StarRailDataset
from .sections import (
    CharacterAnalytics,
    CharacterProfile,
    ContentNode,
    GuideEntity,
    PageSection,
    SourcePriority,
    TeamMeasurement,
)


class GuideSection(Model):
    """A source section retaining ordered prose, emphasis, and comparison tables."""

    title: str
    paragraphs: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    content: list[ContentNode] = Field(default_factory=list)


class BuildRating(Model):
    """A review rating in its original role and game mode."""

    role: str
    mode: str
    tier: str
    condition: str | None = None


class WeightClass(StrEnum):
    """Preserve source recommendation categories without converting them into numerical scores."""

    BEST = "best"
    ALTERNATIVE = "alternative"
    GENERAL = "general"
    SPECIFIC = "specific"
    SPECIALIST = "specialist"


class LightConeRecommendation(Model):
    """Store one ranked cone with superimposition, source conditions, and a local asset reference."""

    name: str
    official_id: int | None = None
    heading: str | None = None
    build_type: str | None = None
    superimposition: int | None = Field(default=None, ge=1, le=5)
    rarity: int | None = Field(default=None, ge=1, le=5)
    rank: int | None = Field(default=None, ge=1)
    score: float | None = None
    score_text: str | None = None
    weight: WeightClass = WeightClass.ALTERNATIVE
    reason: str | None = None
    usage: str | None = None
    endgame_notes: dict[str, str] = Field(default_factory=dict)
    asset: AssetRef | None = None


class RelicRecommendation(Model):
    """Store one relic option, retaining piece counts and two-piece combination membership."""

    name: str
    official_id: int | None = None
    pieces: int | None = Field(default=None, ge=2, le=4)
    rank: int | None = Field(default=None, ge=1)
    combination_id: str | None = None
    slot: Literal["cavern", "planar"] = "cavern"
    score: float | None = None
    score_text: str | None = None
    weight: WeightClass = WeightClass.ALTERNATIVE
    reason: str | None = None
    usage: str | None = None
    flex: bool = False
    asset: AssetRef | None = None


class RelicWeightGroup(Model):
    """Group cavern or planar recommendations beneath their original source heading."""

    heading: str
    weight: WeightClass
    slot: Literal["cavern", "planar"] = "cavern"
    recommendations: list[RelicRecommendation] = Field(default_factory=list)


class StatChoice(Model):
    """Keep ordered stat alternatives, comparison operators, and source wording for one relic slot."""

    slot: str
    values: list[str] = Field(default_factory=list)
    operators: list[str] = Field(default_factory=list)
    raw_text: str
    icons: list[AssetRef | None] = Field(default_factory=list)
    slot_icon: AssetRef | None = None
    note: str | None = None


class StatTarget(Model):
    """Keep a recommended stat threshold and the exact conditions that qualify it."""

    stat: str
    target: str
    notes: list[str] = Field(default_factory=list)
    icon: AssetRef | None = None


class TracePriority(Model):
    """Retain source skill/major-trace priorities, operators, and resolved step icons."""

    skills: str | None = None
    major_traces: str | None = None
    raw_text: str | None = None
    skill_steps: list[TraceStep] = Field(default_factory=list)
    skill_operators: list[str] = Field(default_factory=list)


class TraceBonus(Model):
    """Store one minor-trace stat increase with its source value and optional icon."""

    stat: str
    value: str
    icon: AssetRef | None = None


class TraceStep(Model):
    """Store a source priority label and an optional resolved combat-skill icon."""

    label: str
    asset: AssetRef | None = None


class SkillInfo(Model):
    """One combat skill or major trace shown in the kit section."""

    kind: str
    name: str
    trace_level: str | None = None
    description: str | None = None
    icon: AssetRef | None = None


class InvestmentOption(Model):
    """Preserve one investment priority and its qualifying source note."""

    label: str
    note: str | None = None


class InvestmentGuide(Model):
    """Preserve ordered investment recommendations and general investment notes."""

    order: list[InvestmentOption] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class Synergy(Model):
    """One editorial synergy entry from the build tab.

    ``characters`` may contain several linked characters for grouped entries
    such as the Aventurine/Lingsha sustain pair.
    """

    characters: list[str] = Field(default_factory=list)
    character_assets: list[AssetRef | None] = Field(default_factory=list)
    note: str
    role: str | None = None
    snippet: str | None = None
    members: list[GuideEntity] = Field(default_factory=list)
    content: list[ContentNode] = Field(default_factory=list)


class TeamVariant(Model):
    """Keep one analytics team with usage, performance metrics, and character identities."""

    characters: list[str] = Field(default_factory=list)
    character_assets: list[AssetRef | None] = Field(default_factory=list)
    rank: int | None = None
    application_rate: str | None = None
    performance: dict[str, str] = Field(default_factory=dict)
    raw_metrics: dict[str, float | int | None] = Field(default_factory=dict)
    character_slugs: list[str] = Field(default_factory=list)
    members: list[GuideEntity] = Field(default_factory=list)
    measurements: list[TeamMeasurement] = Field(default_factory=list)


class EditorTeamMember(Model):
    """Store one editorial member choice with its slot, role, and optional artwork."""

    name: str
    slot: int | None = None
    role: str | None = None
    asset: AssetRef | None = None
    character: GuideEntity | None = None
    element: str | None = None


class EditorTeamSlot(Model):
    """Group alternatives for one team slot without increasing the party size."""

    role: str | None = None
    source_text: str | None = None
    members: list[EditorTeamMember] = Field(default_factory=list)


class EditorTeam(Model):
    """Keep one source editorial team, including slot alternatives and explanatory notes."""

    name: str
    members: list[EditorTeamMember] = Field(default_factory=list)
    slots: list[EditorTeamSlot] = Field(default_factory=list)
    note: str | None = None
    tag: str | None = None
    content: list[ContentNode] = Field(default_factory=list)


class TeamMode(Model):
    """Group analytics teams under their actual game mode and source snapshot or phase."""

    mode: str
    label: str
    variants: list[TeamVariant] = Field(default_factory=list)
    source_file: str | None = None
    source_path: str | None = None
    phase: str | None = None


class SourceMeta(Model):
    """Revision metadata shown on the card and used for review diffs."""

    url: str
    fetched_at: datetime | None = None
    last_updated: str | None = None
    last_review_update: str | None = None
    last_major_build_update: str | None = None
    primary_mode: str | None = None
    html_sha256: str | None = None
    raw_file: str | None = None
    parser_version: str = "2"
    website_updates: dict[str, str] = Field(default_factory=dict)


class CharacterBuild(StarRailDataset):
    """Validated build input preserving source conditions, review state, diagnostics, and render data."""

    schema_version: Literal[2] = 2
    generated_at: datetime
    detailed: bool = True
    profile: CharacterProfile = Field(default_factory=CharacterProfile)
    analytics: CharacterAnalytics = Field(default_factory=CharacterAnalytics)
    page_sections: list[PageSection] = Field(default_factory=list)
    review_sections: list[GuideSection] = Field(default_factory=list)
    review_ratings: list[BuildRating] = Field(default_factory=list)
    eidolons: list[SkillInfo] = Field(default_factory=list)
    calculations: list[GuideSection] = Field(default_factory=list)
    source_meta: SourceMeta | None = None
    review: ReviewInfo = Field(default_factory=ReviewInfo)
    character: CharacterIdentity
    build_name: str | None = None
    stats: CharacterStats = Field(default_factory=CharacterStats)
    light_cones: list[LightConeRecommendation] = Field(default_factory=list)
    relic_sets: list[RelicWeightGroup] = Field(default_factory=list)
    mixed_relic_sets: list[AssetRef] = Field(default_factory=list)
    main_stats: list[StatChoice] = Field(default_factory=list)
    substats: list[str] = Field(default_factory=list)
    substats_raw: str | None = None
    substat_priority: SourcePriority = Field(default_factory=SourcePriority)
    stat_targets: list[StatTarget] = Field(default_factory=list)
    stat_target_notes: list[str] = Field(default_factory=list)
    trace_priority: TracePriority = Field(default_factory=TracePriority)
    trace_bonuses: list[TraceBonus] = Field(default_factory=list)
    skills: list[SkillInfo] = Field(default_factory=list)
    major_traces: list[SkillInfo] = Field(default_factory=list)
    investment: InvestmentGuide = Field(default_factory=InvestmentGuide)
    review_notes: list[str] = Field(default_factory=list)
    editorial_teams: list[EditorTeam] = Field(default_factory=list)
    synergies: list[Synergy] = Field(default_factory=list)
    synergy_intro: str | None = None
    teams: list[TeamMode] = Field(default_factory=list)
    team_comments: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    sections: dict[str, bool] = Field(default_factory=dict)

    def to_json_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible build payload, retaining explicit null fields."""
        return self.model_dump(mode="json", exclude_none=False)


BuildCardData = CharacterBuild
