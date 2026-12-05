import gzip
import hashlib
import json
from datetime import date

import pytest

from prydwen.exceptions import UpstreamSchemaError
from prydwen.games.star_rail.build_text import concise_build
from prydwen.games.star_rail.models import CharacterBuild, WeightClass
from prydwen.games.star_rail.nanoka import parse_catalog, parse_manifest
from prydwen.games.star_rail.parsers.banners import parse_banners
from prydwen.games.star_rail.parsers.builds import parse_character_build
from prydwen.games.star_rail.parsers.catalogs import parse_characters, parse_light_cones, parse_relic_sets
from prydwen.games.star_rail.parsers.codes import parse_codes
from prydwen.games.star_rail.parsers.details import parse_light_cone, parse_relic_set, parse_used_by
from prydwen.games.star_rail.parsers.tiers import parse_tiers
from prydwen.parsing.document import Document

from .conftest import CAPTURE_TIME, FIXTURES


def test_captures_have_integrity(hsr_manifest):
    for entry in hsr_manifest:
        compressed = (FIXTURES / entry["fixture"]).read_bytes()
        assert hashlib.sha256(compressed).hexdigest() == entry["compressed_sha256"]
        assert hashlib.sha256(gzip.decompress(compressed)).hexdigest() == entry["fixture_sha256"]


def test_roster_forms_official_ids_and_foreign_ad_exclusion(hsr_document, nanoka_index):
    data = parse_characters(hsr_document("characters.html.gz"), nanoka=nanoka_index)
    assert data.total_count == 94
    by_slug = {character.slug: character for character in data.characters}
    assert "astra-yao" not in by_slug and "ellen" not in by_slug
    assert by_slug["acheron"].official_id == 1308
    assert by_slug["acheron"].source_unit_id == "49"
    assert by_slug["march-7th"].official_id == 1001
    assert by_slug["march-7th-swordmaster"].official_id == 1224
    for slug, official in [
        ("destruction", 8001),
        ("preservation", 8003),
        ("harmony", 8005),
        ("remembrance", 8007),
        ("elation", 8009),
    ]:
        assert by_slug[f"trailblazer-{slug}"].official_id == official
    assert by_slug["trailblazer-harmony"].alternate_ids == [8006]
    assert not data.diagnostics


def test_equipment_catalogs_use_real_ids_and_distinct_types(hsr_document, nanoka_index):
    cones = parse_light_cones(hsr_document("light-cones.html.gz"), nanoka=nanoka_index)
    sets = parse_relic_sets(hsr_document("relic-sets.html.gz"), nanoka=nanoka_index)
    assert cones.total_count == 172 and sets.total_count == 64
    assert (
        next(cone for cone in cones.light_cones if cone.identifier == "a-dream-scented-in-wheat").official_id
        == 21060
    )
    assert next(relic for relic in sets.relic_sets if relic.identifier == "rutilant-arena").kind == "planar"
    assert (
        next(relic for relic in sets.relic_sets if relic.identifier == "as-navigator-isee-sees-it").kind
        == "relic"
    )
    assert all(entry.official_id for entry in [*cones.light_cones, *sets.relic_sets])


def test_light_cone_detail_uses_own_stats_effects_and_recommendations(hsr_document, nanoka_index):
    catalog = parse_light_cones(hsr_document("light-cones.html.gz"), nanoka=nanoka_index)
    reference = next(cone for cone in catalog.light_cones if cone.official_id == 21060)
    users = parse_used_by(
        hsr_document("api-light-cones-a-dream-scented-in-wheat-characters.json.gz"), nanoka=nanoka_index
    )
    detail = parse_light_cone(
        hsr_document("light-cones-a-dream-scented-in-wheat.html.gz"),
        reference=reference.model_copy(update={"rarity": 3, "path": "Nihility"}),
        used_by=users,
    )
    assert (
        detail.level == 80
        and detail.stats.hp == 953
        and detail.stats.atk == 529
        and detail.stats.defence == 397
    )
    assert detail.effects[0].name == "Longing"
    assert detail.rarity == 4 and detail.path == "Erudition" and detail.obtained_from == ["Nameless Glory"]
    assert "12/14/16/18/20%" in detail.effects[0].highlights
    assert detail.used_by[0].official_id == 1204
    assert str(detail.source.url) != str(detail.used_by_source.url)


@pytest.mark.parametrize(
    "slug,kind,official,pieces",
    [("as-navigator-isee-sees-it", "relic", 131, [2, 4]), ("rutilant-arena", "planar", 309, [2])],
)
def test_set_details(hsr_document, nanoka_index, slug, kind, official, pieces):
    catalog = parse_relic_sets(hsr_document("relic-sets.html.gz"), nanoka=nanoka_index)
    reference = next(relic for relic in catalog.relic_sets if relic.identifier == slug)
    users = parse_used_by(hsr_document(f"api-relic-sets-{slug}-characters.json.gz"), nanoka=nanoka_index)
    detail = parse_relic_set(hsr_document(f"relic-sets-{slug}.html.gz"), reference=reference, used_by=users)
    assert detail.kind == kind and detail.official_id == official
    assert [bonus.pieces for bonus in detail.bonuses] == pieces
    assert detail.used_by
    with pytest.raises(UpstreamSchemaError):
        parse_relic_set(
            hsr_document(f"relic-sets-{slug}.html.gz"),
            reference=reference.model_copy(update={"kind": "planar" if kind == "relic" else "relic"}),
            used_by=users,
        )


@pytest.mark.parametrize(
    "slug,official", [("acheron", 1308), ("trailblazer-elation", 8009), ("march-7th-swordmaster", 1224)]
)
def test_current_build_complete_renderer_fields(hsr_document, nanoka_index, slug, official):
    data = parse_character_build(
        hsr_document(f"characters-{slug}.html.gz"), nanoka=nanoka_index, expected_identifier=slug
    )
    assert data.character.official_id == official
    assert data.character.description
    if slug == "acheron":
        assert data.character.description.startswith("A drifter claiming to be a Galaxy Ranger.")
        assert data.source.updated_on == date(2026, 11, 28)
    if slug == "march-7th-swordmaster":
        assert data.stat_targets[0].notes == ["Without E1 Shifu Buff"]
    assert data.stats.hp and data.stats.atk and data.stats.speed
    assert data.main_stats and data.stat_targets and data.trace_priority.skill_steps
    assert data.skills and data.major_traces and data.trace_bonuses and data.eidolons
    assert data.review_sections and data.review_ratings and data.synergies
    assert [mode.mode for mode in data.teams] == ["moc", "pf", "as", "anomaly"]
    assert all(len(mode.variants) == 10 for mode in data.teams)
    assert all(len(team.characters) == 4 for mode in data.teams for team in mode.variants)
    assert all(cone.official_id for cone in data.light_cones)
    assert not data.warnings
    assert CharacterBuild.model_validate(data.model_dump(mode="json", round_trip=True)) == data
    assert data == parse_character_build(hsr_document(f"characters-{slug}.html.gz"), nanoka=nanoka_index)


def test_legacy_specialist_mixed_sets_and_editorial_alternatives(hsr_document, nanoka_index):
    herta = parse_character_build(hsr_document("legacy-the-herta-build.html.gz"), nanoka=nanoka_index)
    assert [step.label for step in herta.trace_priority.skill_steps] == [
        "Talent",
        "Skill",
        "Ultimate",
        "Basic",
    ]
    assert herta.trace_priority.skill_operators == [">=", "=", ">"]
    specialist = next(group for group in herta.relic_sets if "Specialist" in group.heading)
    assert specialist.weight == WeightClass.SPECIALIST
    assert "<95 Speed" in specialist.recommendations[0].reason
    luka = parse_character_build(hsr_document("legacy-luka-build.html.gz"), nanoka=nanoka_index)
    pair = [row for group in luka.relic_sets for row in group.recommendations if row.combination_id]
    assert [row.name for row in pair] == ["Prisoner in Deep Confinement", "Pioneer Diver of Dead Waters"]
    assert pair[0].combination_id == pair[1].combination_id
    assert all(row.pieces == 2 and row.slot == "cavern" for row in pair)
    acheron = parse_character_build(hsr_document("legacy-acheron-build.html.gz"), nanoka=nanoka_index)
    assert [len(slot.members) for slot in acheron.editorial_teams[0].slots] == [1, 1, 1, 2]
    assert [mode.variants[0].rank for mode in acheron.teams] == [35, 14, 33, 65]
    assert acheron.teams[0].variants[1].raw_metrics["avg_round"] == 99.99
    assert acheron.teams[0].variants[1].performance["Avg. cycles"] == "-"
    cyrene = parse_character_build(hsr_document("legacy-cyrene-build.html.gz"), nanoka=nanoka_index)
    assert cyrene.teams[0].variants and all(not mode.variants for mode in cyrene.teams[1:])


def test_concise_view_keeps_every_equipment_and_team_record(hsr_document, nanoka_index):
    full = parse_character_build(hsr_document("characters-acheron.html.gz"), nanoka=nanoka_index)
    concise = concise_build(full)
    assert not concise.detailed and full.detailed
    assert [
        (cone.official_id, cone.rank, cone.superimposition, cone.score) for cone in concise.light_cones
    ] == [(cone.official_id, cone.rank, cone.superimposition, cone.score) for cone in full.light_cones]
    assert concise.teams == full.teams
    assert len(concise.synergies) == len(full.synergies)
    assert not concise.review_sections and full.review_sections
    assert not concise.page_sections and full.page_sections
    assert concise.analytics == full.analytics


def test_three_tier_modes_use_their_own_ratings(hsr_document, nanoka_index):
    data = parse_tiers(hsr_document("tier-list.html.gz"), nanoka=nanoka_index)

    def placements(mode):
        return [
            (tier.name, role.key, character.slug, character.eidolon)
            for tier in mode.tiers
            for role in tier.roles
            for character in role.characters
        ]

    assert data.moc.mode_key == "moc" and data.pf.mode_key == "pure" and data.as_.mode_key == "apo"
    assert placements(data.moc) != placements(data.pf) != placements(data.as_)
    assert all(
        character.official_id
        for mode in [data.moc, data.pf, data.as_]
        for tier in mode.tiers
        for role in tier.roles
        for character in role.characters
    )


def test_banners_codes_preserve_source_and_read_time_expiry(hsr_document, nanoka_index):
    banners = parse_banners(hsr_document("banners.html.gz"), nanoka=nanoka_index)
    assert banners.total_count == 18
    assert {banner.banner_type for banner in banners.banners} == {"character", "light_cone"}
    assert all(
        {schedule.region for schedule in banner.schedules} == {"asia", "eu", "na"}
        for banner in banners.banners
    )
    codes = parse_codes(hsr_document("codes.html.gz"))
    active = [code for code in codes.codes if code.is_active(CAPTURE_TIME)]
    assert len(active) == 8
    assert active[0].rewards[0].name == "Stellar Jade" and active[0].rewards[0].quantity == 60
    assert "code=OMEGA" in active[0].redeem_url


def test_bad_pages_wrong_owner_and_malformed_api_fail(hsr_document, nanoka_index):
    doc = hsr_document("characters-acheron.html.gz")
    with pytest.raises(UpstreamSchemaError):
        parse_character_build(doc, nanoka=nanoka_index, expected_identifier="blade")
    with pytest.raises(UpstreamSchemaError):
        parse_character_build(Document("<h1>Unknown</h1>", doc.url, CAPTURE_TIME), nanoka=nanoka_index)
    for payload in [{}, {"success": False}, {"characters": [{}]}]:
        with pytest.raises(UpstreamSchemaError):
            parse_used_by(Document(json.dumps(payload), doc.url, CAPTURE_TIME), nanoka=nanoka_index)


def test_nanoka_live_manifest_never_falls_back_to_beta(hsr_document):
    doc = hsr_document("live-character.json.gz")
    with pytest.raises(UpstreamSchemaError):
        parse_manifest(Document('{"hsr":{"latest":"4.8.51"}}', doc.url, CAPTURE_TIME))
    assert (
        parse_manifest(Document('{"hsr":{"live":"4.7","latest":"4.8.51"}}', doc.url, CAPTURE_TIME)).version
        == "4.7"
    )
    with pytest.raises(UpstreamSchemaError):
        parse_catalog(Document('{"1308":{"id":1205,"en":"Acheron"}}', doc.url, CAPTURE_TIME))
    assert len(parse_catalog(hsr_document("live-character.json.gz")).records) == 99
