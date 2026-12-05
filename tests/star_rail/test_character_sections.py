"""Offline coverage of the entire published HSR roster captured on December 5, 2026."""

import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from prydwen import Prydwen
from prydwen.games.star_rail.build_text import concise_build
from prydwen.games.star_rail.models import CharacterBuild
from prydwen.games.star_rail.parsers.analytics import parse_analytics
from prydwen.games.star_rail.parsers.build_current import _teams
from prydwen.games.star_rail.parsers.builds import parse_character_build
from prydwen.games.star_rail.parsers.catalogs import parse_characters
from prydwen.games.star_rail.parsers.references import observation
from prydwen.parsing.document import Document, text

FIXTURES = Path(__file__).parents[1] / "fixtures" / "star_rail" / "character_guides"
MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
CAPTURE_TIME = datetime(2026, 12, 5, tzinfo=UTC)
OBSERVATIONS = json.loads(gzip.decompress((FIXTURES / "browser-observations.json.gz").read_bytes()))
BROWSER_PAGES = {row["slug"]: row for row in OBSERVATIONS["characters"]}


def captured(slug):
    return Document(
        gzip.decompress((FIXTURES / f"{slug}.html.gz").read_bytes()).decode(),
        f"https://www.prydwen.gg/star-rail/characters/{slug}",
        CAPTURE_TIME,
    )


def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.children)


@pytest.mark.parametrize("entry", MANIFEST, ids=lambda entry: entry["slug"])
def test_all_published_character_sections(entry, nanoka_index):
    compressed = (FIXTURES / entry["fixture"]).read_bytes()
    assert hashlib.sha256(compressed).hexdigest() == entry["compressed_sha256"]
    assert hashlib.sha256(gzip.decompress(compressed)).hexdigest() == entry["fixture_sha256"]
    document = captured(entry["slug"])
    data = parse_character_build(document, nanoka=nanoka_index, expected_identifier=entry["slug"])
    assert data.schema_version == 2
    assert data.character.slug == entry["slug"]
    browser = BROWSER_PAGES[entry["slug"]]
    assert [section.key for section in data.page_sections] == browser["tabs"]
    assert [section.key for section in data.page_sections] == [
        "profile",
        "review",
        "build",
        "analytics",
        "teams-synergies",
    ]
    assert not data.warnings
    assert data.profile.stats == data.stats
    assert len(data.profile.levels) == 14
    assert data.profile.levels[-1].stats == data.stats
    assert [
        {
            "label": level.label,
            "stats": [
                format(value, ",")
                for value in (level.stats.hp, level.stats.atk, level.stats.defence, level.stats.speed)
            ],
        }
        for level in data.profile.levels
    ] == browser["level_stats"]
    assert [group.title for group in data.profile.skill_groups if group.ally] == browser["ally_tabs"]
    assert all(switch["selected"] == "true" for switches in browser["modes"].values() for switch in switches)
    assert len(data.profile.materials) == 2
    assert sum(len(group.materials) for group in data.profile.materials) == len(
        document.soup.select(".material-row")
    )
    assert sum(len(group.skills) for group in data.profile.skill_groups) == len(
        document.soup.select("#profile .hsr-skill-card")
    )
    assert len(data.profile.eidolons) == len(document.soup.select("#hsr-eidolons article"))
    assert len(data.editorial_teams) == len(document.soup.select(".hsr-team-row"))
    assert len(data.synergies) == len(document.soup.select(".hsr-synergy-card"))
    assert data.character.drawcard.provider == "prydwen"
    assert all(
        skill.icon and skill.icon.provider == "prydwen"
        for group in data.profile.skill_groups
        for skill in group.skills
    )
    for section in data.page_sections:
        tree = list(walk(section.content))
        assert tree
        assert all(node.kind not in {"script", "svg", "style"} for node in tree)
        assert all(str(node.url).startswith(("https://", "http://")) for node in tree if node.url)
        for heading in document.soup.select(f"#{section.key} h2, #{section.key} h3, #{section.key} h4"):
            assert text(heading) in [
                " ".join(child.text for child in walk(node.children) if child.kind == "text" and child.text)
                for node in tree
                if node.kind == "heading"
            ]
    if data.analytics.available:
        assert len(data.analytics.light_cones) == len(
            document.soup.select(".hsr-analytics-cones .hsr-usage-row")
        )
        assert len(data.analytics.main_stats) == 4
        assert [row.level for row in data.analytics.eidolons] == list(range(7))
    else:
        assert data.analytics.unavailable_reason
    for mode in data.teams:
        for team in mode.variants:
            assert len(team.members) == len(team.character_slugs) == 4
            assert all(member.icon and member.icon.provider == "prydwen" for member in team.members)
            assert len(team.measurements) == 2
    assert CharacterBuild.model_validate(data.model_dump(mode="json", round_trip=True)) == data
    concise = concise_build(data)
    assert not concise.page_sections and not concise.review_sections and not concise.calculations
    assert concise.analytics == data.analytics
    assert concise.teams == data.teams
    assert concise.light_cones == data.light_cones and concise.relic_sets == data.relic_sets
    assert concise.stat_targets == data.stat_targets and concise.main_stats == data.main_stats
    assert concise.substat_priority == data.substat_priority
    assert concise.review == data.review
    assert len(concise.synergies) == len(data.synergies)
    assert data.profile.skill_groups[0].skills[0].description
    assert not concise.profile.skill_groups[0].skills[0].description
    assert concise.profile.facts == data.profile.facts and not concise.profile.overview
    assert concise.profile.skill_groups[0].skills[0].levels == data.profile.skill_groups[0].skills[0].levels
    assert CharacterBuild.model_validate(concise.model_dump(mode="json", round_trip=True)) == concise


def test_trailblazer_partner_modes_scaling_and_source_icons(nanoka_index):
    data = parse_character_build(captured("trailblazer-elation"), nanoka=nanoka_index)
    analytics = data.analytics
    assert analytics.sample_size == 6710
    assert [mode.mode for mode in analytics.modes] == ["moc", "pf", "as", "aa"]
    assert [mode.sample_size for mode in analytics.modes] == [2814, 1204, 1497, 1195]
    assert [mode.partners[0].usage.display for mode in analytics.modes] == [
        "77.12%",
        "66.27%",
        "68.49%",
        "72.93%",
    ]
    assert analytics.modes[0].phase == "4.6.1 \u2014 Survival of the Fittest"
    assert analytics.modes[0].partners[0].character.slug == "yao-guang"
    assert analytics.light_cones[0].usage.value == 78.88
    assert analytics.equipment_scope == "combined"
    elation = next(group for group in data.profile.skill_groups if group.key == "hsr-elation").skills[0]
    assert len(elation.levels) == elation.max_level == 12
    assert elation.levels[9].parameters == [8, 0.2, 0.6]
    assert elation.source_toughness_damage == "60" and elation.toughness_damage == "20"
    assert all("(E2)" in mode.variants[0].measurements[1].label for mode in data.teams)
    assert data == parse_character_build(captured("trailblazer-elation"), nanoka=nanoka_index)


def test_ally_variants_special_eidolons_and_editorial_slot_alternatives(nanoka_index):
    cyrene = parse_character_build(captured("cyrene"), nanoka=nanoka_index)
    allies = [group for group in cyrene.profile.skill_groups if group.ally]
    assert len(allies) == 14
    assert len({group.ally.slug for group in allies}) == 14
    assert all(group.skills and group.skills[0].levels for group in allies)
    acheron = parse_character_build(captured("acheron"), nanoka=nanoka_index)
    assert len(acheron.profile.eidolons) == 7
    affinitive = next(upgrade for upgrade in acheron.profile.eidolons if upgrade.name == "Affinitive Eidolon")
    assert affinitive.label == "Special"
    slots = acheron.editorial_teams[0].slots
    assert len(slots) == 4
    assert slots[-1].role == "Sustain"
    assert [member.character.slug for member in slots[-1].members] == ["hyacine", "dan-heng-permansor-terrae"]
    assert any(part.flex for row in acheron.analytics.relic_sets for part in row.items)
    arlan = parse_character_build(captured("arlan"), nanoka=nanoka_index)
    assert {rating.condition for rating in arlan.review_ratings} == {"Eidolon 0", "Eidolon 6"}
    assert not arlan.analytics.available


def test_dom_fallback_exposes_only_rendered_modes(nanoka_index):
    document = captured("trailblazer-elation")
    document.records = []
    analytics = parse_analytics(document, nanoka_index)
    assert analytics.modes[0].partners
    assert all(mode.partners is None for mode in analytics.modes[1:])
    teams = _teams(document, nanoka_index)
    assert len(teams) == 1 and teams[0].mode == "moc"
    assert len(teams[0].variants) == 10
    assert teams[0].variants[0].members[0].icon.provider == "prydwen"
    assert {diagnostic.code for diagnostic in document.diagnostics} == {
        "partner_modes_unavailable",
        "team_modes_unavailable",
    }


def test_measurement_missing_values_are_distinct_from_zero():
    assert observation("0%").value == 0
    assert observation("-").value is None
    assert observation("99.99", "cycles").value == 99.99
    assert observation("30,000", "score").value == 30000


def test_captured_roster_matches_the_source_index(nanoka_index):
    document = Document(
        gzip.decompress((FIXTURES / "index.html.gz").read_bytes()).decode(),
        "https://www.prydwen.gg/star-rail/characters",
        CAPTURE_TIME,
    )
    catalog = parse_characters(document, nanoka=nanoka_index)
    assert [character.slug for character in catalog.characters] == [entry["slug"] for entry in MANIFEST]
    assert len(catalog.characters) == len(BROWSER_PAGES) == 94


def test_missing_partner_mode_does_not_hide_other_analytics(nanoka_index):
    data = parse_character_build(captured("anaxa"), nanoka=nanoka_index)
    assert data.analytics.available and data.analytics.unavailable_reason is None
    assert data.analytics.modes[0].partners == []
    assert data.analytics.light_cones and data.analytics.relic_sets and data.analytics.main_stats


async def test_old_guide_cache_is_rebuilt_before_concise_delivery(hsr_transports, tmp_path):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        full = await client.character_build("acheron")
        resource = "character_builds/acheron"
        await client._cache.write(resource, full.model_copy(update={"schema_version": 1}))
        before = len(pages.calls)
        refreshed = await client.character_build("acheron", detailed=False)
        assert len(pages.calls) == before + 1 and not refreshed.delivery.from_cache
        assert refreshed.schema_version == 2 and refreshed.analytics.available
        assert not refreshed.review_sections
        cached = await client.character_build("acheron")
        assert cached.delivery.from_cache and cached.detailed and cached.review_sections
