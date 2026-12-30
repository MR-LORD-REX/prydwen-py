"""Character build, review, chart, and rotation contracts for card renderers."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import Field, HttpUrl, computed_field

from prydwen.core.models import AssetLink, Dataset, EntityAssets, Model

from .common import CharacterRef
from .stats import StatValue


class GuideLink(Model):
    """An observed inline reference retained beside plain display text.

    Attributes:
        text: Displayed anchor text.
        url: Absolute HTTP(S) destination resolved from the source link.
    """

    text: str
    url: HttpUrl


class GuideBlock(Model):
    """Ordered display content with media and rotation references.

    Only fields appropriate to ``kind`` are populated. These records preserve
    display data rather than executable source HTML.

    Attributes:
        kind: Content category: heading, paragraph, list, table, callout, image,
            video, or reference to a separately parsed rotation.
        text: Plain heading/paragraph/callout text, or None for other block kinds.
        highlights: Distinct emphasized phrases in observed order.
        level: Heading level from 1 through 6, or None for non-headings.
        ordered: Whether list items have an ordered rather than bulleted meaning.
        items: List-item display strings in source order.
        rows: Table rows of plain cell text, preserving cell order.
        links: Observed links within this block.
        children: Nested list blocks, in source order.
        image: Observed image or video thumbnail, or None when absent.
        media_url: Observed/resolved video URL, or None when unavailable.
        video_id: YouTube identifier recovered from an observed thumbnail, or
            None when the source does not establish one.
        rotation_index: Zero-based index into the containing BuildTeam's
            ``rotations`` list for a rotation block, otherwise None.
    """

    kind: Literal["heading", "paragraph", "list", "table", "callout", "image", "video", "rotation"]
    text: str | None = None
    highlights: list[str] = Field(default_factory=list)
    level: int | None = Field(default=None, ge=1, le=6)
    ordered: bool = False
    items: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    links: list[GuideLink] = Field(default_factory=list)
    children: list[GuideBlock] = Field(default_factory=list)
    image: AssetLink | None = None
    media_url: HttpUrl | None = None
    video_id: str | None = None
    rotation_index: int | None = Field(default=None, ge=0)


class SectionAvailability(Model):
    """Whether a guide section has published content.

    Attributes:
        status: ``available`` for populated data, ``pending`` for an explicit
            coming-soon placeholder, or ``unavailable`` for other empty content.
        message: Source placeholder or explanatory text, or None when absent.
    """

    status: Literal["available", "pending", "unavailable"]
    message: str | None = None


class BuildRating(Model):
    """A review-tab tier for a role/form and optional game mode.

    Attributes:
        role: Displayed review role or form heading.
        tier: Source tier label retained without numeric remapping.
        mode: Displayed game-mode label, or None when not supplied.
        notes: Matching source index-rating tags, deduplicated in source order.
    """

    role: str
    tier: str
    mode: str | None = None
    notes: list[str] = Field(default_factory=list)


class CharacterReview(Model):
    """Review ratings, strengths, weaknesses, and display prose.

    Attributes:
        ratings: Displayed role/form ratings in source order.
        pros: Source-listed strengths; sentences may be shortened in concise
            output while retaining all entries.
        cons: Source-listed weaknesses, with the same concise-output behavior.
        content: Ordered full or concise review content blocks.
    """

    ratings: list[BuildRating] = Field(default_factory=list)
    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)
    content: list[GuideBlock] = Field(default_factory=list)


class EquipmentRef(Model):
    """Published equipment identity with optional catalog enrichment.

    An unresolved catalog join leaves optional metadata unknown while preserving
    the observed name and image.

    Attributes:
        kind: Whether this refers to a weapon, gear piece, or gear set.
        identifier: Resolved source slug or normalized gear-set name, or None
            when no unique catalog record establishes an identity.
        source_id: Numeric Prydwen catalog ID, or None when unavailable.
        name: Displayed equipment name.
        rarity: Published star rarity when established, otherwise None.
        slot: Gear slot/category when established, otherwise None; a recommended
            loadout may retain the more specific displayed slot label.
        set_name: Associated gear-set name for a gear piece, or None when unknown.
        weapon_type: Weapon category for a weapon, or None when unavailable.
        base_attack: Weapon catalog ATK for the referenced setup, or None.
        defense: Gear catalog DEF contribution, or None when unavailable.
        stats: Structured modifiers available from the matched catalog record.
        passive: Plain-text catalog passive effect, or None when unavailable.
        assets: Observed equipment imagery, including the recommendation icon.
    """

    kind: Literal["weapon", "gear", "gear_set"]
    identifier: str | None = None
    source_id: int | None = None
    name: str
    rarity: int | None = None
    slot: str | None = None
    set_name: str | None = None
    weapon_type: str | None = None
    base_attack: int | None = None
    defense: int | None = None
    stats: list[StatValue] = Field(default_factory=list)
    passive: str | None = None
    assets: EntityAssets = Field(default_factory=EntityAssets)


class BuildPerformance(Model):
    """Published comparative percentages for a source setup.

    Values use percentage points: 100 is the comparison baseline, and 110 means
    110% of that baseline. They are not damage-distribution shares.

    Attributes:
        solo_percent: Displayed operator-only comparison, or None when absent.
        team_percent: Displayed full-team comparison, or None when absent.
    """

    solo_percent: Decimal | None = Field(default=None, ge=0)
    team_percent: Decimal | None = Field(default=None, ge=0)


class WeaponRecommendation(Model):
    """A ranked weapon option at its source-defined potential.

    Attributes:
        rank: One-based rank explicitly displayed for the recommendation.
        weapon: Referenced weapon and available catalog metadata.
        potential: Displayed weapon duplicate/potential level, including zero
            where published, or None when absent.
        archetype: Source recommendation archetype, or None without metadata.
        performance: Independently published solo/team baseline comparisons.
        explanation: Ordered source notes, shortened only as prose in concise
            output; empty when no explanatory content is published.
    """

    rank: int = Field(ge=1)
    weapon: EquipmentRef
    potential: int | None = Field(default=None, ge=0)
    archetype: str | None = None
    performance: BuildPerformance = Field(default_factory=BuildPerformance)
    explanation: list[GuideBlock] = Field(default_factory=list)


class GearAlternative(Model):
    """A source replacement group that may be equipped together.

    Attributes:
        pieces: Gear references belonging to this one replacement suggestion,
            preserving grouping rather than treating them as separate options.
        explanation: Ordered notes describing the replacement and its conditions.
    """

    pieces: list[EquipmentRef] = Field(default_factory=list)
    explanation: list[GuideBlock] = Field(default_factory=list)


class GearRecommendation(Model):
    """A ranked gear set or full loadout with grouped replacements.

    Attributes:
        rank: One-based rank explicitly displayed for this option.
        name: Displayed set or loadout label, including a setless baseline label.
        gear_set: Referenced set, or None for a source-defined setless loadout.
        performance: Published solo/team comparisons for this option.
        pieces: Recommended pieces in source order, preserving repeated Kit
            slots instead of deduplicating them by equipment category.
        alternatives: Grouped replacement suggestions in source order.
        explanation: Ordered general notes and recommendation conditions.
    """

    rank: int = Field(ge=1)
    name: str
    gear_set: EquipmentRef | None = None
    performance: BuildPerformance = Field(default_factory=BuildPerformance)
    pieces: list[EquipmentRef] = Field(default_factory=list)
    alternatives: list[GearAlternative] = Field(default_factory=list)
    explanation: list[GuideBlock] = Field(default_factory=list)


class GearPieceComparison(Model):
    """One slot-specific comparison, including an unequipped baseline.

    Attributes:
        slot: Source comparison-column label identifying the equipment slot.
        piece: Referenced piece, or None for a displayed unequipped baseline.
        label: Exact displayed option label, retained even without a piece.
        performance: Published solo/team comparisons for this slot option.
        has_disclaimer: Whether the source attaches an asterisk disclaimer to
            the piece reference.
    """

    slot: str
    piece: EquipmentRef | None = None
    label: str
    performance: BuildPerformance = Field(default_factory=BuildPerformance)
    has_disclaimer: bool = False


class PotentialRecommendation(Model):
    """One operator duplicate upgrade and its cumulative comparison.

    Attributes:
        potential: Published Potential number, starting at 1 for the first dupe
            upgrade rather than the unduplicated operator.
        name: Displayed upgrade name.
        performance: Source cumulative solo/team comparison at this Potential.
        explanation: Ordered source explanation and conditions for the upgrade.
    """

    potential: int = Field(ge=1)
    name: str
    performance: BuildPerformance = Field(default_factory=BuildPerformance)
    explanation: list[GuideBlock] = Field(default_factory=list)


class SkillPriority(Model):
    """An archetype's skill-upgrade priority and exact operators.

    Attributes:
        archetype: Source playstyle heading, such as Main Field.
        expression: Full priority expression with normalized spacing.
        skills: Ordered skill labels, such as Ultimate, Combo Skill, Battle Skill,
            or Basic Attack, as displayed by the source.
        operators: Operators between adjacent skills: ``>`` for higher priority,
            ``>=`` for weak priority, or ``=`` for equal priority.
        explanation: Ordered source notes qualifying the priority.
    """

    archetype: str
    expression: str
    skills: list[str]
    operators: list[Literal[">", ">=", "="]]
    explanation: list[GuideBlock] = Field(default_factory=list)


class CharacterSynergy(Model):
    """An explicitly recommended partner and the source's explanation.

    Attributes:
        character: Recommended partner's observed identity.
        explanation: Ordered source content describing the synergy.
    """

    character: CharacterRef
    explanation: list[GuideBlock] = Field(default_factory=list)


class RotationStep(Model):
    """One instruction in an untimed ordered rotation.

    Attributes:
        order: One-based position in the source sequence.
        character: Explicitly identified actor, or None when the source does not
            establish one; the guide owner is not assumed.
        action: Displayed action/instruction text without an invented duration.
    """

    order: int = Field(ge=1)
    character: CharacterRef | None = None
    action: str


class TimelineAction(Model):
    """An action block in a source rotation timeline.

    Positions and durations describe the source visualization calibrated against
    its second markers, not independently measured cast or animation times.

    Attributes:
        action: Displayed block label.
        start_seconds: Start position in seconds from the timeline origin.
        duration_seconds: Positive displayed block width expressed in seconds.
        color: Source CSS background color, or None when absent.
        end_seconds: Sum of ``start_seconds`` and ``duration_seconds``.
    """

    action: str
    start_seconds: Decimal = Field(ge=0)
    duration_seconds: Decimal = Field(gt=0)
    color: str | None = None

    @computed_field
    @property
    def end_seconds(self) -> Decimal:
        """Return the end of the displayed action block."""
        return self.start_seconds + self.duration_seconds


class TimelineRow(Model):
    """One actor lane in a source rotation timeline.

    Attributes:
        label: Resolved operator name or original lane label/image alt text.
        character: Resolved actor identity, or None when no unique identity is
            established by the source.
        actions: Action blocks sorted by their timeline start in seconds.
    """

    label: str
    character: CharacterRef | None = None
    actions: list[TimelineAction]


class TeamRotation(Model):
    """A timed lane diagram or an untimed instruction sequence.

    Attributes:
        kind: ``timeline`` for calibrated lanes or ``sequence`` for ordered steps.
        title: Nearest source heading within this team's guide, or None.
        rows: Actor lanes for a timeline, empty for a sequence.
        steps: Ordered instructions for a sequence, empty for a timeline.
        displayed_duration_seconds: Timeline extent in seconds, covering the
            final marker and action blocks; None for an untimed sequence.
    """

    kind: Literal["timeline", "sequence"]
    title: str | None = None
    rows: list[TimelineRow] = Field(default_factory=list)
    steps: list[RotationStep] = Field(default_factory=list)
    displayed_duration_seconds: Decimal | None = Field(default=None, ge=0)


class BuildTeam(Model):
    """A named guide team with its displayed and complete rosters.

    Attributes:
        name: Displayed team name.
        members: Roster used by the guide, preserving flexible alternatives;
            the guide owner is prepended when the source implicitly omits them.
        displayed_members: Exactly the partner/member references displayed in
            source order, before adding an implicit owner.
        owner_implicit: Whether the parser prepended the guide owner to the
            three displayed partners that omitted that owner.
        guide: Ordered team explanation, with rotation blocks referencing the
            corresponding entries in ``rotations``.
        rotations: Timed or untimed rotations belonging to this team's guide.
    """

    name: str
    members: list[CharacterRef]
    displayed_members: list[CharacterRef]
    owner_implicit: bool = False
    guide: list[GuideBlock] = Field(default_factory=list)
    rotations: list[TeamRotation] = Field(default_factory=list)


class DamageContribution(Model):
    """One named pie slice preserving published zeroes and rounding.

    Attributes:
        label: Source damage category or contributing operator label.
        percent: Published percentage points from 0 through 100; 25 means 25%.
        character: Resolved contributor for a team slice, or None for a damage
            category or an unresolved identity.
    """

    label: str
    percent: Decimal = Field(ge=0, le=100)
    character: CharacterRef | None = None


class DamageDistribution(Model):
    """Source pie-chart data without invented rendering colors.

    Attributes:
        kind: Chart form, currently always ``pie``.
        title: Displayed chart title, or the parser's owner-based fallback title.
        scope: ``character`` for one operator's damage categories or ``team`` for
            contributions from the calculation team.
        contributions: Source-ordered slices, including explicit zero values.
        notes: Notes associated with the chart, empty when none are attached.
        total_percent: Sum of the published slices without renormalization;
            source rounding can make it differ from 100.
    """

    kind: Literal["pie"] = "pie"
    title: str
    scope: Literal["character", "team"]
    contributions: list[DamageContribution]
    notes: list[GuideBlock] = Field(default_factory=list)

    @computed_field
    @property
    def total_percent(self) -> Decimal:
        """Sum the published slices without renormalizing them."""
        return sum((entry.percent for entry in self.contributions), Decimal(0))


class CalculationMember(Model):
    """An operator's actual equipment in the comparison setup.

    Attributes:
        character: Operator participating in the source calculation setup.
        weapon: Displayed equipped weapon, or None when absent.
        gear_set: Displayed equipped set, or None when absent.
        pieces: Individually displayed gear pieces in source order, including
            repeated slots when the setup publishes them.
    """

    character: CharacterRef
    weapon: EquipmentRef | None = None
    gear_set: EquipmentRef | None = None
    pieces: list[EquipmentRef] = Field(default_factory=list)


class BuildCalculations(Model):
    """The published comparison setup, notes, and optional damage pies.

    Attributes:
        members: Calculation-setup operators and their equipment in source order.
        charts: Damage distributions with recoverable source numerical values;
            charts without such values are omitted with diagnostics.
        notes: Ordered calculation assumptions and explanatory content.
    """

    members: list[CalculationMember] = Field(default_factory=list)
    charts: list[DamageDistribution] = Field(default_factory=list)
    notes: list[GuideBlock] = Field(default_factory=list)


class BuildUpdates(Model):
    """Independent source patch labels for guide revisions.

    Attributes:
        review_patch: Source review-update patch label, or None when unavailable.
        build_patch: Source major build/calculation patch label, or None.
        teams_patch: Source synergy/team revision patch label, or None.
    """

    review_patch: str | None = None
    build_patch: str | None = None
    teams_patch: str | None = None


class CharacterBuild(Dataset):
    """An operator guide with Dataset provenance and diagnostics.

    Concise output shortens prose while retaining all structured recommendations,
    identities, comparisons, source emphasis, charts, and rotation records.

    Attributes:
        character: Operator whose guide was retrieved.
        detailed: Whether full source prose is retained; False marks the concise
            view rather than a smaller set of recommendations.
        availability: Named section states distinguishing populated data from
            explicit pending placeholders and other unavailable content.
        updates: Independent review, build/calculation, and synergy patch labels.
        review: Source ratings, strengths, weaknesses, and review content.
        weapons: Ranked weapon options in source order.
        gear_sets: Ranked sets/loadouts, preserving setless options and grouped
            replacement suggestions.
        gear_pieces: Individual-slot comparisons, including unequipped baselines.
        potentials: Operator duplicate-upgrade recommendations and comparisons.
        skill_priority: Skill-upgrade priorities for every published archetype.
        synergies: Recommended partners and their source explanations.
        teams: Named teams with their guides, rosters, and rotations.
        calculations: Published reference setups, assumptions, and damage pies.
        notes: Additional ordered content keyed by normalized source section
            headings, including preamble and cautionary notes.
    """

    character: CharacterRef
    detailed: bool = True
    availability: dict[str, SectionAvailability]
    updates: BuildUpdates = Field(default_factory=BuildUpdates)
    review: CharacterReview = Field(default_factory=CharacterReview)
    weapons: list[WeaponRecommendation] = Field(default_factory=list)
    gear_sets: list[GearRecommendation] = Field(default_factory=list)
    gear_pieces: list[GearPieceComparison] = Field(default_factory=list)
    potentials: list[PotentialRecommendation] = Field(default_factory=list)
    skill_priority: list[SkillPriority] = Field(default_factory=list)
    synergies: list[CharacterSynergy] = Field(default_factory=list)
    teams: list[BuildTeam] = Field(default_factory=list)
    calculations: BuildCalculations = Field(default_factory=BuildCalculations)
    notes: dict[str, list[GuideBlock]] = Field(default_factory=dict)
