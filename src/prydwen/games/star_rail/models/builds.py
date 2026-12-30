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
    """A source section retaining ordered prose, emphasis, and comparison tables.

    Attributes:
        title: Heading displayed above the review or calculation section.
        paragraphs: Paragraph and list-item text in source order.
        highlights: Emphasized source phrases extracted from the section.
        rows: Table rows in source order, each containing its header or data
            cells as text; values and units retain the source formatting.
        content: Recursive source content preserving structure, links, images,
            and table relationships beyond the flattened text fields.
    """

    title: str
    paragraphs: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    content: list[ContentNode] = Field(default_factory=list)


class BuildRating(Model):
    """A review rating in its original role and game mode.

    Attributes:
        role: Source role label under which the character is rated.
        mode: Rated endgame mode as displayed, such as Memory of Chaos.
        tier: Source tier label, preserved as text rather than a numeric score.
        condition: Qualification for the rating, such as ``Eidolon 0`` or
            ``Eidolon 6``; ``None`` when no condition was extracted.
    """

    role: str
    mode: str
    tier: str
    condition: str | None = None


class WeightClass(StrEnum):
    """Recommendation categories interpreted from source headings and rankings.

    These labels group equipment recommendations; they are not damage scores
    or observed equipment usage rates.

    Attributes:
        BEST: Leading or best-set recommendation in the source grouping.
        ALTERNATIVE: Other recommendation, or the fallback category when no
            more specific source category is recognized.
        GENERAL: Recommendation under a general-purpose source heading.
        SPECIFIC: Recommendation under a source heading for specific uses.
        SPECIALIST: Recommendation under a specialist heading or marked as
            a special build in legacy embedded data.
    """

    BEST = "best"
    ALTERNATIVE = "alternative"
    GENERAL = "general"
    SPECIFIC = "specific"
    SPECIALIST = "specialist"


class LightConeRecommendation(Model):
    """One ranked Light Cone, the weapon-equivalent equipment in Star Rail.

    Recommendations retain their source order and conditions. Missing optional
    values mean the page did not expose them or a live identity join failed.

    Attributes:
        name: Light Cone name displayed in the recommendation.
        official_id: Official Light Cone ID resolved through live Nanoka data;
            ``None`` when unresolved, independently of the displayed name.
        heading: Source ranking or recommendation-group heading, if present.
        build_type: Legacy embedded build-category value, such as ``special``;
            ``None`` when that metadata is unavailable.
        superimposition: Passive refinement level from S1 through S5, where
            duplicate Light Cones can enhance the passive; ``None`` if absent.
        rarity: Displayed star rarity, if available.
        rank: Positive source ranking position, if published. It is separate
            from the relative performance percentage in ``score``.
        score: First parsed relative-performance percentage, expressed as
            percentage points, such as ``105.8`` for ``105.80%``; ``None``
            when the source has no percentage.
        score_text: Whitespace-normalized source score, retaining percentage
            signs, qualifiers, or a legacy non-percentage rank label.
        weight: Recommendation category interpreted from the source grouping
            and ranking, rather than calculated from ``score``.
        reason: Source explanation and conditions for this recommendation,
            if supplied; compact output retains this qualifying text.
        usage: Legacy source usage label, including its original units;
            ``None`` if unavailable. This is distinct from ``score``.
        endgame_notes: Legacy source metadata pills keyed by their displayed
            labels, excluding the separately stored ``Usage`` pill.
        asset: Observed Prydwen icon or a resolved Nanoka fallback;
            ``None`` if neither is available. Images are not downloaded.
    """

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
    """One relic-set component in an equipment recommendation.

    Cavern Relics occupy four slots, while Planar Ornaments occupy two. A
    mixed two-plus-two Cavern recommendation has multiple records sharing a
    ``combination_id``; these records describe one equipment option.

    Attributes:
        name: Source relic or ornament set name without its piece-count suffix.
        official_id: Set ID resolved through live Nanoka data, or ``None``
            when the source name cannot be joined.
        pieces: Required set pieces, normally two or four; ``None`` when the
            source does not specify a piece count.
        rank: Positive source ranking position, or ``None`` when unpublished.
        combination_id: Parser-generated group-and-row key shared by sets
            recommended together; ``None`` for a standalone set. This is
            scoped to the parsed build and is not an official game ID.
        slot: ``cavern`` for Cavern Relics or ``planar`` for Planar Ornaments.
        score: First source performance percentage as percentage points,
            such as ``100.0`` for ``100%``; ``None`` without a percentage.
        score_text: Source score text retaining units and qualifiers, or
            ``None`` when no score label is available.
        weight: Recommendation category inherited from the source group.
        reason: Source explanation and build conditions for the row, if any;
            all components of a mixed row can share this explanation.
        usage: Legacy source usage text, including its original units, if
            provided; it is distinct from relative performance ``score``.
        flex: Whether this component is a two-piece Cavern set that can
            participate in a mixed setup; not a claim about free party slots.
        asset: Source set icon or resolved Nanoka fallback, if available;
            the SDK retains a reference rather than downloading the image.
    """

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
    """Cavern or planar recommendations beneath one source heading.

    Attributes:
        heading: Displayed recommendation-group or ranking heading.
        weight: Recommendation category interpreted from that heading.
        slot: ``cavern`` for four-slot Cavern sets or ``planar`` for two-slot
            Planar Ornament sets.
        recommendations: Set components in source order. Components sharing
            a ``combination_id`` belong to the same mixed-set recommendation.
    """

    heading: str
    weight: WeightClass
    slot: Literal["cavern", "planar"] = "cavern"
    recommendations: list[RelicRecommendation] = Field(default_factory=list)


class StatChoice(Model):
    """Recommended main stats for one relic slot, retaining source priorities.

    Attributes:
        slot: Source slot label, such as Body, Feet, Planar Sphere, or Link Rope.
        values: Main-stat alternatives in their displayed order, retaining
            labels such as ``ATK%`` rather than converting them to amounts.
        operators: Source comparison or alternative separators between the
            stat choices, such as ``>``, ``>=``, or ``/``.
        raw_text: Whitespace-normalized text of the complete source stat row.
        icons: Stat-icon references aligned with ``values``; an entry is
            ``None`` if its corresponding stat icon could not be resolved.
        slot_icon: Observed source icon for the relic slot, if available.
        note: Source comment qualifying this slot's recommendations, if any;
            retained when the build is requested with ``detailed=False``.
    """

    slot: str
    values: list[str] = Field(default_factory=list)
    operators: list[str] = Field(default_factory=list)
    raw_text: str
    icons: list[AssetRef | None] = Field(default_factory=list)
    slot_icon: AssetRef | None = None
    note: str | None = None


class StatTarget(Model):
    """A source endgame-stat target with its qualifying conditions.

    Attributes:
        stat: Displayed stat label, such as CRIT Rate, SPD, or Effect Hit Rate.
        target: Source target text, preserving ranges, percentage signs,
            minimum markers, and other qualifiers instead of evaluating them.
        notes: Source conditions explaining the target, in displayed order.
        icon: Source stat icon or a resolved Nanoka fallback, if available.
    """

    stat: str
    target: str
    notes: list[str] = Field(default_factory=list)
    icon: AssetRef | None = None


class TracePriority(Model):
    """Skill and major-Trace upgrade priorities from the source guide.

    Traces are character upgrades; major Traces unlock additional passive
    effects, while combat-skill upgrades improve their associated abilities.

    Attributes:
        skills: Source combat-skill priority expression, or ``None`` if absent.
        major_traces: Source major-Trace priority expression, when supplied;
            separate from the skill-upgrade ordering.
        raw_text: Combined skill and major-Trace priority text on legacy pages,
            or the skill-priority text on current pages; ``None`` if absent.
        skill_steps: Ordered skill labels with icons, parsed from ``skills``.
        skill_operators: Comparison or alternative operators separating the
            skill steps, preserving source symbols such as ``>=`` and ``/``.
    """

    skills: str | None = None
    major_traces: str | None = None
    raw_text: str | None = None
    skill_steps: list[TraceStep] = Field(default_factory=list)
    skill_operators: list[str] = Field(default_factory=list)


class TraceBonus(Model):
    """A displayed total stat increase from minor Traces.

    Attributes:
        stat: Stat increased by the character's minor Trace nodes.
        value: Source total bonus text, retaining its units, such as a percent.
        icon: Observed source stat icon or a resolved fallback, if available.
    """

    stat: str
    value: str
    icon: AssetRef | None = None


class TraceStep(Model):
    """One step in a combat-skill upgrade priority chain.

    Attributes:
        label: Source skill label, such as Ultimate, Skill, Talent, or Basic ATK.
        asset: Observed source or resolved combat-skill icon, if available.
    """

    label: str
    asset: AssetRef | None = None


class SkillInfo(Model):
    """A flattened combat skill, major Trace, or Eidolon from the kit section.

    Full skill scaling and conditional ally groups are available separately in
    ``CharacterBuild.profile`` rather than inferred from this summary.

    Attributes:
        kind: Source ability category, such as Basic ATK, Skill, Ultimate,
            Major Trace, or Eidolon, preserving source category wording.
        name: Displayed name of the ability, Trace, or Eidolon upgrade.
        trace_level: Source mini-label or legacy major-Trace unlock label,
            such as ``A2``; ``None`` if unavailable. It is not a universally
            numeric skill level.
        description: Plain-text description for the displayed source state,
            or ``None`` when unavailable or removed by ``detailed=False``.
        icon: Source icon or resolved skill/Trace fallback, if available.
    """

    kind: str
    name: str
    trace_level: str | None = None
    description: str | None = None
    icon: AssetRef | None = None


class InvestmentOption(Model):
    """One source recommendation for spending character-upgrade resources.

    Attributes:
        label: Investment step as written, potentially naming an Eidolon
            character-copy upgrade or a Light Cone and Superimposition level.
        note: Additional condition attached to the step, if supplied.
    """

    label: str
    note: str | None = None


class InvestmentGuide(Model):
    """Ordered source advice for character and equipment investment.

    Attributes:
        order: Investment steps in source priority order, without assigning
            costs, guaranteed damage gains, or numerical recommendation scores.
        notes: General source explanations and conditions for the investment
            sequence, in displayed order.
    """

    order: list[InvestmentOption] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class Synergy(Model):
    """One editorial synergy entry from the build tab.

    ``characters`` may contain several linked characters for grouped entries
    such as the Aventurine/Lingsha sustain pair.

    Attributes:
        characters: Linked partner names in source order; one entry may
            discuss several alternative teammates together.
        character_assets: Icon references aligned with ``characters``;
            unresolved icons remain ``None`` at their original positions.
        note: Plain-text source explanation of the synergy; an empty string
            when narrative text is removed by ``detailed=False``.
        role: Source partner-role label, if available; for example, a sustain
            role describes teammates that help the party survive.
        snippet: Optional short source summary; ``None`` when absent or
            removed by ``detailed=False``.
        members: Structured partner identities on layouts that expose them;
            legacy layouts can retain names without populating this list.
        content: Recursive source explanation content, preserving links and
            formatting in detailed output; empty in compact output.
    """

    characters: list[str] = Field(default_factory=list)
    character_assets: list[AssetRef | None] = Field(default_factory=list)
    note: str
    role: str | None = None
    snippet: str | None = None
    members: list[GuideEntity] = Field(default_factory=list)
    content: list[ContentNode] = Field(default_factory=list)


class TeamVariant(Model):
    """One observed team lineup with its source usage and performance data.

    Observed teams describe a source analytics sample rather than editorial
    recommendations. Preserve displayed investment labels instead of inferring
    that every alternate metric represents the same Eidolon level.

    Attributes:
        characters: Party member names in source lineup order.
        character_assets: Icon references aligned with ``characters``, with
            ``None`` placeholders for unavailable images.
        rank: Source team ranking position, or ``None`` when unavailable.
        application_rate: Displayed team application-rate text, normally a
            percentage of the relevant source sample; ``None`` if absent.
        performance: Displayed performance labels mapped to their original
            values, such as average cycles or score. Keys retain investment
            conditions, including source labels such as ``(E2)``.
        raw_metrics: Numeric fields from legacy embedded analytics, such as
            ``app_rate``, ``avg_round``, and ``avg_round_c1``; source nulls and
            sentinel values are retained. This can be empty on current pages.
        character_slugs: Prydwen member slugs in lineup order where available;
            legacy rendered rows can leave this list empty.
        members: Structured member identities in lineup order on layouts that
            expose them; legacy rows can provide only names and icon references.
        measurements: Ordered performance observations with exact source
            investment labels and explicit cycle/score units. Unavailable
            measurements remain distinct from a measured zero.
    """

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
    """One candidate for a slot in a source editorial team recommendation.

    Attributes:
        name: Displayed character or alternative-choice name.
        slot: Source-layout parser slot index, or ``None`` if unspecified.
            Current editorial rows use one-based positions; legacy role-box
            rows use zero-based positions. Prefer the parent slot grouping.
        role: Source role assigned to this choice, if provided.
        asset: Observed character portrait or a resolved fallback, if available.
        character: Structured source and official identity, where available;
            unresolved alternatives can retain a name without a source slug.
        element: Source element label for a primary member, if exposed;
            alternatives may leave this unset even when their identity resolves.
    """

    name: str
    slot: int | None = None
    role: str | None = None
    asset: AssetRef | None = None
    character: GuideEntity | None = None
    element: str | None = None


class EditorTeamSlot(Model):
    """Alternative character choices for one editorial party slot.

    Attributes:
        role: Source role for this slot, such as DPS, Amplifier, or Sustain,
            or ``None`` when no role can be matched to the slot.
        source_text: Original role-and-alternatives expression for the slot,
            if available, preserving choices separated by ``/``.
        members: Candidates for this single slot in source order. They are
            alternatives rather than additional simultaneous party members.
    """

    role: str | None = None
    source_text: str | None = None
    members: list[EditorTeamMember] = Field(default_factory=list)


class EditorTeam(Model):
    """A source editorial team with slot alternatives and explanatory notes.

    Attributes:
        name: Source team title.
        members: Flattened candidates from all slots in source order. Its
            length may exceed party size because alternatives are included.
        slots: Party slots containing their own roles and alternative members;
            use this grouping to reconstruct a valid lineup.
        note: Complete plain-text source team explanation, if present.
        tag: Short source team category or badge, if present.
        content: Structured source explanation, including links and formatting;
            empty when unavailable or omitted by ``detailed=False``.
    """

    name: str
    members: list[EditorTeamMember] = Field(default_factory=list)
    slots: list[EditorTeamSlot] = Field(default_factory=list)
    note: str | None = None
    tag: str | None = None
    content: list[ContentNode] = Field(default_factory=list)


class TeamMode(Model):
    """Observed team lineups grouped by endgame mode and source snapshot.

    Attributes:
        mode: Compatibility key: ``moc`` for Memory of Chaos, ``pf`` for Pure
            Fiction, ``as`` for Apocalyptic Shadow, or ``anomaly`` for Anomaly
            Arbitration. The separate analytics models use ``aa`` for the last.
        label: Displayed full game-mode name.
        variants: Observed team rows in source order; an empty list means no
            rows were extracted for this mode, not a synthesized ranking.
        source_file: Optional compatibility reference to a source snapshot
            file; ordinary network parsing leaves it unset.
        source_path: Logical embedded-data or DOM extraction path, if recorded;
            this is not necessarily a filesystem path or fetchable URL.
        phase: Source phase or season label when exposed by the layout;
            ``None`` when unavailable.
    """

    mode: str
    label: str
    variants: list[TeamVariant] = Field(default_factory=list)
    source_file: str | None = None
    source_path: str | None = None
    phase: str | None = None


class SourceMeta(Model):
    """Guide revision metadata for display and comparisons across updates.

    These compatibility fields supplement the inherited dataset provenance;
    source revision strings are retained without assuming a uniform date format.

    Attributes:
        url: Character guide URL used for extraction.
        fetched_at: Guide-fetch timestamp, or ``None`` in payloads without it;
            a cache read does not turn it into the current delivery time.
        last_updated: Source character or guide update label, if available.
        last_review_update: Source review-update label, if published.
        last_major_build_update: Source major-build-update label, if published.
        primary_mode: Mode key matching the rendered selected mode, if one
            can be recognized; not a claim that other modes are unavailable.
        html_sha256: Hash of the source HTML recorded during parsing, if known.
        raw_file: Optional compatibility reference to a raw capture file;
            ordinary network parsing leaves it unset.
        parser_version: Guide parser revision string, distinct from the build
            schema version and the shared source parser revision.
        website_updates: Original source update labels and values, including
            embedded update metadata where available.
    """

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
    """Validated Star Rail guide data for a single source character form.

    Inherits ``source``, ``diagnostics``, ``delivery``, and ``nanoka`` from
    ``StarRailDataset``. Source content, observed analytics, and editorial
    recommendations retain their separate meanings. The full guide is cached
    before ``detailed=False`` removes narrative content for the caller.

    Attributes:
        schema_version: Build payload contract version, fixed at ``2``;
            incompatible older guide payloads must be refreshed.
        generated_at: Timestamp associated with generating the parsed guide,
            normally its original fetch time rather than the current cache read.
        detailed: Whether the payload retains narrative sections and kit
            descriptions. Compact output preserves structured recommendations,
            qualifying conditions, analytics, parameters, and maintainer review.
        profile: Detailed identity facts, level/ascension stats, materials,
            conditional skill groups, upgrades, and gallery references.
        analytics: Source-observed usage distributions and mode-specific
            partners, including sample metadata and availability information.
        page_sections: Recursive content for every extracted source tab in
            source order; empty in compact output.
        review_sections: Source review prose and tables as structured sections;
            empty in compact output.
        review_ratings: Source tier ratings with role, mode, and investment
            conditions; these are separate from maintainer ``review`` state.
        eidolons: Flattened source Eidolon upgrades, including special upgrades
            when published. ``profile.eidolons`` retains richer structure.
        calculations: Compatibility collection for detailed calculation
            sections when supplied; empty if unavailable or in compact output.
        source_meta: Additional guide revision and extraction metadata, if
            available, complementing inherited ``source`` provenance.
        review: Locally maintained review status, reviewer, timestamp, and
            notes; persisted independently of the source editorial review text.
        character: The guide owner's source identity and optional live official
            ID, keeping different playable character forms distinct.
        build_name: Legacy named stat-build label, or ``None`` when the source
            does not expose a named build.
        stats: Displayed character level stats, rather than a calculated total
            for a recommended equipment setup.
        light_cones: Light Cone recommendations in source order, retaining
            Superimposition, relative performance, and specialist conditions.
        relic_sets: Source Cavern Relic and Planar Ornament recommendation
            groups, including mixed-set components and their grouping keys.
        mixed_relic_sets: Resolved set-icon references from legacy mixed-set
            lists; current layouts can represent mixtures through ``relic_sets``
            while leaving this compatibility list empty.
        main_stats: Ordered main-stat choices for the recommended relic slots,
            preserving comparison operators and qualifying notes.
        substats: Flattened substat labels in source priority order; use
            ``substat_priority`` or ``substats_raw`` for comparison operators.
        substats_raw: Original normalized substat-priority expression, if any.
        substat_priority: Structured priority steps, operators, icons, and
            qualifying notes on layouts that expose them.
        stat_targets: Endgame-stat target expressions and their conditions,
            without calculating or applying them to the character.
        stat_target_notes: General legacy source notes qualifying the target
            list rather than one specific stat.
        trace_priority: Combat-skill and major-Trace upgrade priorities.
        trace_bonuses: Displayed total stat bonuses from minor Traces.
        skills: Flattened combat-skill summaries; full scaling and conditional
            ability variants are retained in ``profile.skill_groups``.
        major_traces: Flattened major-Trace summaries; richer upgrades are
            available through ``profile.major_traces``.
        investment: Ordered source investment advice, such as Eidolon and
            Light Cone priorities, with its qualifying explanations.
        review_notes: Legacy pros/cons text or equivalent flattened review
            notes when extracted; empty in compact output.
        editorial_teams: Source-authored team recommendations with separate
            slot alternatives, distinct from sampled ``teams`` rankings.
        synergies: Source partner recommendations and explanations, preserving
            grouped alternatives and character references.
        synergy_intro: Legacy source introduction to the synergy section,
            if present; ``None`` in compact output.
        teams: Observed team rankings grouped by actual endgame mode, retaining
            source investment labels and missing-value markers.
        team_comments: Legacy source paragraphs accompanying team data;
            empty in compact output.
        notes: General source build notes and priority conditions, in source
            order; retained in compact output.
        warnings: Parser-produced availability or ambiguity explanations,
            distinct from editorial source advice and detailed diagnostics.
        sections: Parser-derived ``has_*`` availability flags for extracted
            content; compact output retains the original section flags even
            when it removes the associated narrative text.
    """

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
