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
    """An inert source-content node with ordered nested formatting.

    Scripts, styles, SVG geometry, and executable URLs are omitted. Optional
    metadata is populated only for the corresponding kind of source element.

    Attributes:
        kind: Semantic element category, such as ``paragraph``, ``heading``,
            ``table``, ``image``, or ``control``; unclassified containers use
            ``group`` when their identity or accessibility metadata matters.
        text: Whitespace-normalized text for a text node, or the source value
            attribute for a control; otherwise usually ``None``. Container text
            remains in child nodes rather than being duplicated here.
        children: Nested nodes in document order, retaining inline emphasis,
            links, list structure, and table contents.
        source_id: HTML element ID, when retained; unrelated to official game IDs.
        label: Source accessibility label or title, when present.
        role: Source HTML accessibility role, when present.
        url: Resolved HTTP(S) link destination or video source, when available.
        image: Observed image URL and available image metadata for an image node.
        video_id: Source video identifier, such as a YouTube facade's ID; the
            model stores a reference and does not download or play the video.
        level: Heading depth from 1 through 6 for a heading node.
        ordered: Whether a list is numbered; ``False`` denotes a bullet list and
            ``None`` denotes a non-list node.
        colspan: Explicit source table-cell column span, or ``None`` when absent.
        rowspan: Explicit source table-cell row span, or ``None`` when absent.
    """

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
    """One published top-level character-page tab.

    Attributes:
        key: Source section ID used by the tab's anchor, such as ``profile`` or
            ``teams-synergies``.
        title: Published navigation label, falling back to the section ID when
            the source does not provide a tab label.
        content: Nested source-content nodes in document order, including
            headings, prose, tables, and media references.
    """

    key: str
    title: str
    content: list[ContentNode] = Field(default_factory=list)


class GuideEntity(Model):
    """A character or equipment reference resolved from guide content.

    Attributes:
        name: Observed or resolved display name; retained even when no catalog
            entry or official game identity can be matched.
        slug: Prydwen page slug for the specific character form, Light Cone, or
            relic set, or ``None`` when no source entry is resolved.
        official_id: Official game ID matched through the live Nanoka catalog;
            ``None`` means unresolved and does not imply a missing source entity.
        page_url: Resolved Prydwen detail-page URL, when a source slug is known.
        icon: Observed Prydwen artwork or an available Nanoka fallback; ``None``
            means neither provider supplied a resolved reference.
    """

    name: str
    slug: str | None = None
    official_id: int | None = None
    page_url: HttpUrl | None = None
    icon: AssetRef | None = None


class SkillLevel(Model):
    """The source parameter vector for one numbered skill level.

    Attributes:
        level: One-based skill level represented by this parameter row.
        parameters: Numerical substitution values in the source template's
            order. Their meanings and units depend on the associated
            ``ProfileSkill.description_template``; they are not final damage
            calculations or uniformly percentage values.
    """

    level: int = Field(ge=1)
    parameters: list[float] = Field(default_factory=list)


class SkillEffect(Model):
    """A named mechanic explained alongside a combat skill.

    Attributes:
        name: Published mechanic or status-effect name.
        description: Source explanation of the mechanic, or ``None`` when
            unavailable or removed by ``detailed=False``.
    """

    name: str
    description: str | None = None


class ProfileSkill(Model):
    """One base, enhanced, memosprite, Elation, or ally-specific combat skill.

    Memosprites are summoned companions with their own kit entries. Conditional
    variants remain separate skills within their source ``SkillGroup``.

    Attributes:
        source_id: Source skill ID, including an ID obtained from its icon path
            during DOM fallback; not the character's official game ID.
        kind: Published skill-type label, such as Basic ATK, Skill, Ultimate,
            Talent, Technique, or an enhanced or memosprite variant.
        name: Published skill name.
        effect: Source effect/category label, when supplied by the embedded kit
            record; ``None`` when absent.
        icon: Observed source skill artwork, or ``None`` when unavailable.
        default_level: Skill level initially selected by the source panel, when
            the embedded record supplies it.
        max_level: Highest level offered by the source skill record, when known.
        levels: Every published level's ordered parameter vector; empty when
            only the rendered skill description is available.
        description_template: Source description with its parameter placeholders,
            or ``None`` when absent or removed by ``detailed=False``.
        description: Structured description at the source's displayed level;
            empty when absent or removed by ``detailed=False``.
        energy_cost: Source Ultimate-energy cost, when supplied; ``None`` does
            not establish that the skill is free or uses ordinary Energy.
        energy_generation: Source Energy-generation value as text, retaining
            its original representation; ``None`` when not supplied.
        toughness_damage: Primary Toughness reduction in Prydwen's displayed
            units: the embedded value divided by three and rounded to the
            nearest integer. ``"-"`` denotes an unavailable embedded value;
            ``None`` is retained when only the DOM fallback is available.
        toughness_damage_secondary: Secondary Toughness reduction in the same
            displayed units, or ``None`` when no secondary value is supplied.
        source_toughness_damage: Unscaled primary Toughness value from the
            embedded record as text, or ``None`` when absent.
        source_toughness_damage_secondary: Unscaled secondary Toughness value
            from the embedded record as text, or ``None`` when absent.
        extra_effects: Named mechanic explanations in source order; their prose
            descriptions are removed by ``detailed=False``.
    """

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
    """A kit section or conditional skill variant from the source page.

    Attributes:
        key: Source section ID, or ``ally:<slug>`` for an embedded ally-specific
            panel; identifies the group rather than an individual skill.
        title: Published kit-section or ally-panel label.
        ally: Character whose presence selects this skill variant, or ``None``
            for a group without an explicit ally condition.
        skills: Combat skills in the order supplied by this source section or
            conditional panel.
    """

    key: str
    title: str
    ally: GuideEntity | None = None
    skills: list[ProfileSkill] = Field(default_factory=list)


class ProfileUpgrade(Model):
    """A major Trace or Eidolon upgrade described by the source.

    Traces are character-kit upgrades; Eidolons are character-copy upgrades.
    Special entries such as an Affinitive Eidolon retain their own label and
    are not assigned an invented numeric Eidolon level.

    Attributes:
        kind: Whether this entry is a major ``trace`` or an ``eidolon``.
        name: Published upgrade name.
        label: Source qualifier, such as an ascension requirement, ``E1``, or
            ``Special``; ``None`` when no label is published.
        icon: Observed source upgrade artwork, when available.
        description: Structured upgrade description in source order; empty when
            absent or removed by ``detailed=False``.
    """

    kind: Literal["trace", "eidolon"]
    name: str
    label: str | None = None
    icon: AssetRef | None = None
    description: list[ContentNode] = Field(default_factory=list)


class MaterialRequirement(Model):
    """One material required for the source group's character upgrades.

    Attributes:
        name: Published material or currency name.
        quantity: Integer quantity parsed from the source after removing comma
            separators, or ``None`` when the displayed quantity is not numeric.
        quantity_text: Original displayed quantity, retaining formatting or
            nonnumeric qualifiers even when ``quantity`` is unavailable.
        obtained_from: Source acquisition-location or activity text, when shown.
        icon: Observed source material artwork, when available.
    """

    name: str
    quantity: int | None = None
    quantity_text: str
    obtained_from: str | None = None
    icon: AssetRef | None = None


class MaterialGroup(Model):
    """One published material total, keeping ascension and Trace costs separate.

    Attributes:
        title: Published group heading, such as Ascension Materials or Trace
            Materials.
        note: Source explanation of the total's scope, such as ascending from
            level 1 to 80 or unlocking and leveling every Trace; ``None`` when
            no scope note is published.
        materials: Required material rows in source order, without combining
            quantities with other groups.
    """

    title: str
    note: str | None = None
    materials: list[MaterialRequirement] = Field(default_factory=list)


class LevelStats(Model):
    """One source level-slider step with its ascension state.

    Attributes:
        level: Character level represented by this step, rather than skill level.
        ascended: Whether this step is after the relevant ascension; distinguishes
            pre- and post-ascension stats at the same level cap.
        label: Level and unlocked cap in source display form, such as ``20/20``
            before ascension or ``20/30`` after ascension.
        stats: HP, ATK, DEF, and SPD for this source slider step, without equipped
            Light Cones, relics, or team buffs.
    """

    level: int
    ascended: bool
    label: str
    stats: CharacterStats


class PriorityEntry(Model):
    """One entry in a published upgrade or stat priority chain.

    Attributes:
        label: Published skill, Trace, or stat label at this position.
        icon: Observed source icon associated with the label, when available.
    """

    label: str
    icon: AssetRef | None = None


class SourcePriority(Model):
    """A priority chain retaining the source's comparisons and qualifications.

    Attributes:
        steps: Priority entries in source order rather than a numerical ranking
            calculated by the SDK.
        operators: Published comparisons between successive entries, such as
            ``>`` or ``=``; preserve their distinction when rendering the chain.
        notes: Qualifying source notes in order, including conditions that may
            change the recommended priority.
    """

    steps: list[PriorityEntry] = Field(default_factory=list)
    operators: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProfileFact(Model):
    """One explicitly labeled character-profile fact.

    Attributes:
        label: Published fact heading, such as Release Date or Faction.
        value: Displayed fact value as text; dates and other values are not
            normalized into a separate type.
    """

    label: str
    value: str


class CharacterProfile(Model):
    """Character profile, upgrade costs, and conditional kit data.

    Attributes:
        level_label: Initially displayed character level, such as ``80/80``, or
            ``None`` when the page does not publish a level label.
        facts: Labeled source facts, including release date and faction, in
            published order.
        overview: Structured introduction from the profile; empty when absent
            or removed by ``detailed=False``.
        banner_history_url: Resolved source banner-history link, when available.
        stats: Source-displayed character HP, ATK, DEF, and SPD for the displayed
            level, without equipment or team buffs; unknown values remain ``None``.
        base_stats: Numeric embedded stat values under their original keys, such
            as ``hp_base`` and ``speed_base``; these are inputs to the source
            slider scaling rather than equipped character stats.
        levels: Source slider steps, including both sides of ascension caps.
            Empty when base values are unavailable or their scaling disagrees
            with the displayed maximum-level stats.
        materials: Separately scoped ascension and Trace material groups in
            source order; their totals are not merged.
        skill_groups: Published kit sections followed by embedded ally-specific
            variants, retaining each group's condition and all skill levels.
        major_traces: Major Trace upgrades in source order; minor stat bonuses
            are exposed separately by the enclosing character build.
        eidolons: Published Eidolon upgrades in source order, including special
            nonnumeric entries when present; not restricted to six records.
        gallery: Observed gallery image URLs and image metadata in source order.
    """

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
    """A source measurement retaining its display text and numeric interpretation.

    Attributes:
        display: Source measurement text after trimming surrounding whitespace,
            preserving percentage signs, precision, commas, or missing markers.
        value: Parsed number with comma separators and a trailing percent sign
            removed; percentages remain percentage points, so ``78.88%`` becomes
            ``78.88``. Unavailable text such as ``-`` becomes ``None``, while a
            measured zero remains ``0.0``.
        unit: ``percent`` for percentage displays, or ``cycles`` or ``score``
            when the calling parser supplies that metric context; otherwise
            ``None``. A unit does not make an unavailable value numeric.
    """

    display: str
    value: float | None = None
    unit: Literal["percent", "cycles", "score"] | None = None


class PartnerUsage(Model):
    """One character's observed partner share within an endgame mode.

    Attributes:
        character: Partner's source identity and any resolved official ID or icon.
        usage: Published percentage for this partner in the mode's partner data;
            the SDK does not recalculate its denominator or infer team strength.
    """

    character: GuideEntity
    usage: ObservedValue


class ModeAnalytics(Model):
    """Partner observations and sample context for one endgame mode.

    Attributes:
        mode: ``moc`` for Memory of Chaos, ``pf`` for Pure Fiction, ``as`` for
            Apocalyptic Shadow, or ``aa`` for Anomaly Arbitration.
        label: Full source-facing endgame-mode name.
        phase: Published phase, patch, or cycle label for this mode, or ``None``
            when not supplied; retained as text rather than parsed as a date.
        sample_size: Mode's count from the source snapshot's sample breakdown,
            or ``None`` when unavailable; not an inferred count of this
            character's appearances.
        partners: Partner observations in published order. ``None`` means the
            mode's partner dataset is unavailable, including hidden modes in
            DOM-only fallback; an empty list means it was explicitly published
            without partner entries.
    """

    mode: Literal["moc", "pf", "as", "aa"]
    label: str
    phase: str | None = None
    sample_size: int | None = None
    partners: list[PartnerUsage] | None = None


class EquipmentUsagePart(Model):
    """One component of an observed Light Cone or relic combination.

    Attributes:
        item: Named Light Cone or relic-set reference, or ``None`` for an unnamed
            flexible component.
        pieces: Published relic piece count, typically two or four; ``None`` for
            Light Cones or when no count is shown.
        label: Source piece-count or flexible-component text, when shown.
        flex: Whether the source explicitly leaves this component flexible,
            rather than naming a particular set.
    """

    item: GuideEntity | None = None
    pieces: int | None = None
    label: str | None = None
    flex: bool = False


class EquipmentUsage(Model):
    """One published equipment option and its observed usage share.

    Attributes:
        items: Components in source order. A mixed two-piece/two-piece relic
            option stays in one row, while a Light Cone row usually has one item.
        usage: Published percentage for the complete option, not a separate
            percentage for each component or a recommendation score.
        label: Row's additional flexible-component label, when present; detailed
            component labels remain available in ``items``.
    """

    items: list[EquipmentUsagePart] = Field(default_factory=list)
    usage: ObservedValue
    label: str | None = None


class StatUsage(Model):
    """One observed relic main-stat choice within a slot.

    Attributes:
        stat: Published main-stat name, such as CRIT Rate or ATK%, retaining its
            source notation rather than a normalized stat key.
        icon: Observed source stat icon, when available.
        usage: Published share of this main-stat choice for its enclosing slot;
            not the numerical amount of the stat granted by the relic.
    """

    stat: str
    icon: AssetRef | None = None
    usage: ObservedValue


class SlotUsage(Model):
    """The observed main-stat distribution for one relic equipment slot.

    Attributes:
        slot: Published slot label, such as Body, Feet, Planar Sphere, or Link Rope.
        icon: Observed source artwork for this equipment slot, when available.
        stats: Main-stat choices and their observed shares in source order;
            percentages are preserved without renormalizing the distribution.
    """

    slot: str
    icon: AssetRef | None = None
    stats: list[StatUsage] = Field(default_factory=list)


class EidolonUsage(Model):
    """One observed character-copy investment level and its usage share.

    Attributes:
        level: Numeric Eidolon level from zero through six; ``0`` means no
            ordinary Eidolon unlocks and corresponds to the source label E0.
        usage: Published share for this Eidolon investment level; not a damage
            increase or a rating of the Eidolon.
        icon: Observed source artwork for the displayed Eidolon tile, when available.
    """

    level: int = Field(ge=0, le=6)
    usage: ObservedValue
    icon: AssetRef | None = None


class CharacterAnalytics(Model):
    """Observed usage with mode-specific partners and combined equipment data.

    Usage observations describe the published sample, not recommendations or
    controlled performance comparisons. Missing datasets are not synthesized.

    Attributes:
        available: Whether the source analytics section is published without its
            unavailable-data placeholder; does not guarantee every subsection
            or mode has observations.
        unavailable_reason: Source explanation when analytics are unavailable,
            or an SDK explanation when the entire section is absent; otherwise
            ``None``.
        sample_size: Count displayed for the source analytics snapshot, or
            ``None`` when unavailable; not an inferred character-use count.
        sample_scope: Always ``source_snapshot``, making the sample count's
            published scope explicit.
        modes: Available mode contexts and partner datasets in Memory of Chaos,
            Pure Fiction, Apocalyptic Shadow, then Anomaly Arbitration order;
            modes with no published context are omitted.
        equipment_scope: Always ``combined``: equipment and investment cards
            are not attributed to whichever partner-mode control is selected.
        light_cones: Published Light Cone usage options in source order.
        relic_sets: Published Cavern Relic options, including mixed sets and
            explicit flexible pieces, in source order.
        planar_sets: Published Planar Ornament usage options in source order;
            the page may label these Planetary Relics.
        main_stats: Per-slot main-stat distributions from the combined equipment
            cards, retaining all published choices.
        eidolons: Published E0-through-E6 investment shares in source order;
            an empty list means no such observations were extracted.
    """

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
    """One team's observed performance for a specific source investment label.

    Attributes:
        label: Exact source metric heading, including any Eidolon condition such
            as E0 or E2. The heading determines the investment being compared;
            its position does not imply a fixed Eidolon level.
        value: Displayed and parsed performance measurement, with ``cycles`` for
            a cycle metric or ``score`` for a score metric. Unavailable markers
            retain their display text and set the nested numeric ``value`` to
            ``None`` rather than zero; the measurement object itself remains.
    """

    label: str
    value: ObservedValue
