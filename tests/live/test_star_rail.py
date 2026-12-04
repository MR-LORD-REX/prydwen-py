import pytest

from prydwen import Prydwen


@pytest.mark.live
async def test_live_star_rail_guides_equipment_and_three_modes(tmp_path):
    async with Prydwen.StarRail(cache_dir=tmp_path, timeout=60) as client:
        characters = await client.characters()
        assert characters.nanoka.version
        assert (await client.get_character(8009)).slug == "trailblazer-elation"
        assert (await client.get_character(8006)).slug == "trailblazer-harmony"
        build = await client.character_build(1308)
        assert build.character.official_id == 1308 and build.light_cones and build.skills
        assert build.teams and build.review_sections and build.main_stats
        assert (await client.character_build("acheron", detailed=False)).delivery.from_cache
        cone = await client.get_light_cone("a-dream-scented-in-wheat")
        assert cone.official_id == 21060 and cone.stats.atk and cone.effects and cone.used_by
        assert (await client.get_relic("as-navigator-isee-sees-it")).kind == "relic"
        assert (await client.get_planar(309)).kind == "planar"
        assert await client.list_relics() and await client.list_planars()
        for method, mode in [
            (client.moc_tierlist, "moc"),
            (client.pf_tierlist, "pure"),
            (client.as_tierlist, "apo"),
        ]:
            tiers = await method()
            assert tiers.mode_key == mode and tiers.tiers
            assert any(role.characters for tier in tiers.tiers for role in tier.roles)
        assert (await client.banners()).banners
        assert all(code.code and code.redeem_url for code in (await client.redeem_codes()).codes)
