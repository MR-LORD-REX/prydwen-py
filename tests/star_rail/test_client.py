import asyncio
import json
from datetime import timedelta

import pytest

from prydwen import Prydwen
from prydwen.exceptions import ClientClosedError, NotFoundError, UpstreamSchemaError

from .conftest import CAPTURE_TIME


async def test_public_batch_and_live_identity_provenance(hsr_transports, tmp_path, monkeypatch):
    pages, nanoka = hsr_transports
    client = Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka)
    assert not tmp_path.joinpath("star-rail").exists() and not pages.calls and not nanoka.calls
    async with client:
        assert not pages.calls and not nanoka.calls
        monkeypatch.setattr(client, "_now", lambda: CAPTURE_TIME)
        characters = await client.characters()
        assert characters.total_count == len(await client.list_characters()) == 94
        assert characters.nanoka.version == "4.7"
        assert len(characters.nanoka.sources) == 4
        assert all(source.extraction == "json" for source in characters.nanoka.sources)
        assert len(await client.list_light_cones()) == 172
        relics, planars = await client.list_relics(), await client.list_planars()
        assert relics and planars and len(relics) + len(planars) == 64
        assert not {entry.official_id for entry in relics} & {entry.official_id for entry in planars}
        modes = await asyncio.gather(client.moc_tierlist(), client.pf_tierlist(), client.as_tierlist())
        assert [mode.mode_key for mode in modes] == ["moc", "pure", "apo"]
        assert modes[0].source == modes[1].source == modes[2].source
        assert (await client.banners()).total_count == 18
        assert (await client.redeem_codes()).total_count == 8
    assert len(pages.calls) == 6 and len(nanoka.calls) == 4
    assert all("4.7.55" not in url for url in nanoka.calls)
    metadata = json.loads((tmp_path / "star-rail" / "metadata.json").read_text(encoding="utf-8"))
    assert len(metadata["resources"]["characters"]["paths"]) == 94
    with pytest.raises(ClientClosedError):
        await client.characters()


async def test_official_id_name_slug_and_protagonist_forms(hsr_transports, tmp_path):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        assert (await client.get_character("Acheron")) == (await client.get_character(1308))
        assert (await client.get_character(" 1308 ")).slug == "acheron"
        assert (await client.get_character("march-7th-swordmaster")).official_id == 1224
        for path, identifier in [
            ("destruction", 8001),
            ("preservation", 8003),
            ("harmony", 8005),
            ("remembrance", 8007),
            ("elation", 8009),
        ]:
            assert (await client.get_character(identifier)).slug == f"trailblazer-{path}"
        assert (await client.get_character(8006)).slug == "trailblazer-harmony"
        for name in ["Trailblazer", "March 7th"]:
            with pytest.raises(ValueError, match="Ambiguous"):
                await client.get_character(name)
        with pytest.raises(NotFoundError):
            await client.get_character(999999)
    assert len(pages.calls) == 1 and len(nanoka.calls) == 4


async def test_build_projections_and_details_cache_across_instances(hsr_transports, tmp_path):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        full = await client.character_build(1308)
        concise = await client.character_build("Acheron", detailed=False)
        assert concise.delivery.from_cache and not concise.detailed
        assert full.teams == concise.teams and full.light_cones != []
        cone = await client.get_light_cone(21060)
        relic = await client.get_relic(131)
        planar = await client.get_planar("Rutilant Arena")
        assert cone.official_id == 21060 and cone.used_by[0].official_id == 1204
        assert relic.kind == "relic" and planar.kind == "planar"
        before = len(pages.calls)
        with pytest.raises(NotFoundError):
            await client.get_planar(131)
        with pytest.raises(NotFoundError):
            await client.get_relic(309)
        assert len(pages.calls) == before
    requests = pages.calls.copy(), nanoka.calls.copy()
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        assert (await client.character_build("acheron")).delivery.from_cache
        assert (await client.get_light_cone("a-dream-scented-in-wheat")).delivery.from_cache
        assert (await client.get_relic(131)).used_by == relic.used_by
        assert (await client.get_planar(309)).delivery.from_cache
    assert (pages.calls, nanoka.calls) == requests


async def test_force_refresh_is_scoped_and_failed_parse_keeps_good_detail(hsr_transports, tmp_path):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        original = await client.get_light_cone(21060)
        await client.get_planar(309)
        before = len(pages.calls)
        fresh = await client.get_light_cone(21060, force_new=True)
        assert not fresh.delivery.from_cache and len(pages.calls) == before + 2
        assert (await client.get_planar(309)).delivery.from_cache
        assert pages.calls.count("https://www.prydwen.gg/star-rail/light-cones") == 1
        cache = tmp_path / "star-rail" / "light_cone_details" / "a-dream-scented-in-wheat.json"
        good = cache.read_bytes()
        pages.pages[str(original.source.url)] = "<html>Changed schema</html>"
        with pytest.raises(UpstreamSchemaError):
            await client.get_light_cone(21060, force_new=True)
        assert cache.read_bytes() == good
        assert (await client.get_light_cone(21060)).effects == original.effects


async def test_clear_scoped_by_game_and_resource(hsr_transports, transport, tmp_path):
    pages, nanoka = hsr_transports
    async with Prydwen.Endfield(cache_dir=tmp_path, transport=transport) as endfield:
        await endfield.characters()
        async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
            await client.character_build("acheron")
            await client.pf_tierlist()
            await Prydwen.clear_cache("star-rail", resource="character_builds", cache_dir=tmp_path)
            assert (tmp_path / "arknights-endfield" / "characters.json").exists()
            assert (tmp_path / "star-rail" / "tier_list.json").exists()
            assert not (tmp_path / "star-rail" / "character_builds").exists()
            assert (await client.pf_tierlist()).delivery.from_cache
            assert not (await client.character_build("acheron")).delivery.from_cache
            await Prydwen.clear_cache("star-rail", cache_dir=tmp_path)
            assert not (tmp_path / "star-rail").exists()
            assert (await endfield.characters()).delivery.from_cache


async def test_live_nanoka_missing_manifest_live_is_a_typed_failure(hsr_transports, tmp_path):
    pages, nanoka = hsr_transports
    nanoka.pages["https://static.nanoka.cc/manifest.json"] = '{"hsr":{"latest":"4.8.51"}}'
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        with pytest.raises(UpstreamSchemaError, match="live HSR"):
            await client.characters()
    assert len(nanoka.calls) == 1
    assert not (tmp_path / "star-rail" / "characters.json").exists()


async def test_codes_expiry_changes_without_a_refetch(hsr_transports, tmp_path, monkeypatch):
    pages, nanoka = hsr_transports
    expiry = (CAPTURE_TIME + timedelta(days=1)).isoformat()
    pages.pages["https://www.prydwen.gg/star-rail/codes"] = (
        '<div class="codes-page"><div id="active-code-list">'
        f'<div class="code-card" data-code="KNOWN" data-expires-at="{expiry}"></div>'
        '<div class="code-card" data-code="UNKNOWN"></div></div></div>'
    )
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        monkeypatch.setattr(client, "_now", lambda: CAPTURE_TIME)
        first = await client.redeem_codes()
        monkeypatch.setattr(client, "_now", lambda: CAPTURE_TIME + timedelta(days=365))
        later = await client.redeem_codes()
        assert later.delivery.from_cache and first.total_count == 2
        assert [code.code for code in later.codes] == ["UNKNOWN"]
    assert len(pages.calls) == 1 and not nanoka.calls


@pytest.mark.parametrize(
    "method,args,kwargs",
    [
        ("get_character", [True], {}),
        ("get_light_cone", ["cone"], {"force_new": 1}),
        ("character_build", ["acheron"], {"detailed": "false"}),
        ("get_planar", [309], {"force_new": "yes"}),
        ("get_relic", [""], {}),
        ("pf_tierlist", [], {"force_new": 1}),
        ("banners", ["weapon"], {}),
    ],
)
async def test_invalid_arguments_do_not_trigger_requests(hsr_transports, tmp_path, method, args, kwargs):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        with pytest.raises((ValueError, TypeError)):
            await getattr(client, method)(*args, **kwargs)
    assert not pages.calls and not nanoka.calls
