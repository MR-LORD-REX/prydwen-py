"""Structured source content and observations shared across character forms."""

from __future__ import annotations

from typing import Literal, TypeAlias

from pydantic import Field, HttpUrl

from prydwen.core.models import AssetLink, Model

from .common import AssetRef, CharacterStats

ContentKind: TypeAlias = Literal[
    "group",
    "text",
    "heading",
    "paragraph",
    "list",
    "list_item",
    "table",
    "row",
    "cell",
    "image",
    "link",
    "strong",
    "emphasis",
    "details",
    "summary",
    "break",
    "video",
    "code",
    "quote",
    "control",
]


class ContentNode(Model):
    """An ordered, inert content tree preserving source semantics without executable HTML."""

    kind: ContentKind
    text: str | None = None
    children: list[ContentNode] = Field(default_factory=list)
    source_id: str | None = None
    label: str | None = None
    role: str | None = None
    url: HttpUrl | None = None
    image: AssetLink | None = None
    video_id: str | None = None
    level: int | None = None
    ordered: bool | None = None
    colspan: int | None = None
    rowspan: int | None = None


class PageSection(Model):
    """One published top-level tab, with its complete nested source content."""

    key: str
    title: str
    content: list[ContentNode] = Field(default_factory=list)


class GuideEntity(Model):
    """A source entity reference; missing metadata never changes its observed identity."""

    name: str
    slug: str | None = None
    official_id: int | None = None
    page_url: HttpUrl | None = None
    icon: AssetRef | None = None


class SkillLevel(Model):
    """The source parameter vector for one explicitly numbered skill level."""

    level: int = Field(ge=1)
    parameters: list[float] = Field(default_factory=list)


class SkillEffect(Model):
    """An explanation of a named mechanic attached to a skill."""

    name: str
    description: str | None = None


class ProfileSkill(Model):
    """One base, enhanced, memosprite, Elation, or ally-specific combat skill."""

    source_id: str | None = None
    kind: str
    name: str
    effect: str | None = None
    icon: AssetRef | None = None
    default_level: int | None = None
    max_level: int | None = None
    levels: list[SkillLevel] = Field(default_factory=list)
    description_template: str | None = None
    description: list[ContentNode] = Field(default_factory=list)
    energy_cost: float | None = None
    energy_generation: str | None = None
    toughness_damage: str | None = None
    toughness_damage_secondary: str | None = None
    source_toughness_damage: str | None = None
    source_toughness_damage_secondary: str | None = None
    extra_effects: list[SkillEffect] = Field(default_factory=list)


class SkillGroup(Model):
    """A source kit section or conditional variant, including its explicit ally condition."""

    key: str
    title: str
    ally: GuideEntity | None = None
    skills: list[ProfileSkill] = Field(default_factory=list)


class ProfileUpgrade(Model):
    """A trace or Eidolon, including special upgrades without a numeric Eidolon level."""

    kind: Literal["trace", "eidolon"]
    name: str
    label: str | None = None
    icon: AssetRef | None = None
    description: list[ContentNode] = Field(default_factory=list)


class MaterialRequirement(Model):
    """A source material row, preserving exact quantities and acquisition information."""

    name: str
    quantity: int | None = None
    quantity_text: str
    obtained_from: str | None = None
    icon: AssetRef | None = None


class MaterialGroup(Model):
    """Ascension and trace requirements remain separate source totals."""

    title: str
    note: str | None = None
    materials: list[MaterialRequirement] = Field(default_factory=list)


class LevelStats(Model):
    """One audited source slider step, distinguishing pre- and post-ascension caps."""

    level: int
    ascended: bool
    label: str
    stats: CharacterStats


class PriorityEntry(Model):
    """One ordered source priority label and its observed icon."""

    label: str
    icon: AssetRef | None = None


class SourcePriority(Model):
    """A comparison chain with the source's exact operators and qualifying notes."""

    steps: list[PriorityEntry] = Field(default_factory=list)
    operators: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProfileFact(Model):
    """One explicitly labeled source fact, such as a release date or faction."""

    label: str
    value: str


class CharacterProfile(Model):
    """Complete profile data with source skill scaling and conditional kit groups."""

    level_label: str | None = None
    facts: list[ProfileFact] = Field(default_factory=list)
    overview: list[ContentNode] = Field(default_factory=list)
    banner_history_url: HttpUrl | None = None
    stats: CharacterStats = Field(default_factory=CharacterStats)
    base_stats: dict[str, float] = Field(default_factory=dict)
    levels: list[LevelStats] = Field(default_factory=list)
    materials: list[MaterialGroup] = Field(default_factory=list)
    skill_groups: list[SkillGroup] = Field(default_factory=list)
    major_traces: list[ProfileUpgrade] = Field(default_factory=list)
    eidolons: list[ProfileUpgrade] = Field(default_factory=list)
    gallery: list[AssetLink] = Field(default_factory=list)


class ObservedValue(Model):
    """A displayed measurement; unavailable markers stay distinct from a measured zero."""

    display: str
    value: float | None = None
    unit: Literal["percent", "cycles", "score"] | None = None


class PartnerUsage(Model):
    """A partner share within one source endgame mode."""

    character: GuideEntity
    usage: ObservedValue


class ModeAnalytics(Model):
    """Mode-specific partners, phase and sample size, without borrowing another mode's data."""

    mode: Literal["moc", "pf", "as", "aa"]
    label: str
    phase: str | None = None
    sample_size: int | None = None
    partners: list[PartnerUsage] | None = None


class EquipmentUsagePart(Model):
    """One member of an observed equipment combination, with its original piece count."""

    item: GuideEntity | None = None
    pieces: int | None = None
    label: str | None = None
    flex: bool = False


class EquipmentUsage(Model):
    """One ranked observation; a mixed relic combination is a single measured option."""

    items: list[EquipmentUsagePart] = Field(default_factory=list)
    usage: ObservedValue
    label: str | None = None


class StatUsage(Model):
    """One observed main-stat share, retaining its source name and icon."""

    stat: str
    icon: AssetRef | None = None
    usage: ObservedValue


class SlotUsage(Model):
    """The main-stat distribution for a single relic slot."""

    slot: str
    icon: AssetRef | None = None
    stats: list[StatUsage] = Field(default_factory=list)


class EidolonUsage(Model):
    """One observed Eidolon level and its displayed share."""

    level: int = Field(ge=0, le=6)
    usage: ObservedValue
    icon: AssetRef | None = None


class CharacterAnalytics(Model):
    """Observed usage, explicitly separating per-mode partners from combined gear statistics."""

    available: bool = False
    unavailable_reason: str | None = None
    sample_size: int | None = None
    sample_scope: Literal["source_snapshot"] = "source_snapshot"
    modes: list[ModeAnalytics] = Field(default_factory=list)
    equipment_scope: Literal["combined"] = "combined"
    light_cones: list[EquipmentUsage] = Field(default_factory=list)
    relic_sets: list[EquipmentUsage] = Field(default_factory=list)
    planar_sets: list[EquipmentUsage] = Field(default_factory=list)
    main_stats: list[SlotUsage] = Field(default_factory=list)
    eidolons: list[EidolonUsage] = Field(default_factory=list)


class TeamMeasurement(Model):
    """One team's observed performance under an exact source investment label."""

    label: str
    value: ObservedValue
