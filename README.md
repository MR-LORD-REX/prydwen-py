# prydwen-py

An async Python library for **Arknights: Endfield** and **Honkai: Star Rail** Prydwen guide data. It parses public pages and embedded catalog metadata into Pydantic v2 models with asset URLs. Star Rail uses live Nanoka JSON to resolve official game identities.

Requires Python 3.11+. The initial version is under development; install it from this checkout:

```console
python -m pip install -e .
```

```python
import asyncio

from prydwen import Prydwen


async def main():
    async with Prydwen.Endfield() as endfield:
        characters = await endfield.characters()
        print(characters.total_count)
        print(characters.characters[0].name)

        pieces = await endfield.list_gears()
        piece = await endfield.gear(pieces[0].identifier)
        print(piece.name, piece.assets.icon)

        sets = await endfield.list_gear_sets()
        gear_set = await endfield.gear_set(sets[0].identifier)
        print(gear_set.name, gear_set.total_count)

        banners = await endfield.current_banners("character", region="asia")
        codes = await endfield.redeem_codes()
        print(banners.total_count, codes.total_count)


asyncio.run(main())
```

## Endfield methods

- `list_characters()`, `list_weapons()`, `list_gears()`, `list_gear_sets()` return lists of name/identifier models.
- `characters()` returns `AllCharacters` with `.characters` and `.total_count`.
- `character_build(identifier, detailed=True)` returns builds, review ratings, best teams, damage charts, and rotations. `detailed=False` shortens prose while retaining all structured data and highlights.
- `gear(identifier)` returns a specific `Gear`; `gear_set(identifier)` returns a `GearSet` with `.gears`, `.bonuses`, and `.total_count`.
- `banners()`, `current_banners()`, and `upcoming_banners()` accept `banner_type="both"`, `"character"`, or `"weapon"`. Upcoming includes teased entries.
- `redeem_codes()` returns currently source-listed active codes and rewards, applying known expiry at read time.
- `tier_list()` preserves each character's role/form placements. `team_tier_list()` preserves grouped teammate alternatives.

## Star Rail methods

```python
async with Prydwen.StarRail() as hsr:
    build = await hsr.character_build(1308)
    cone = await hsr.get_light_cone("a-dream-scented-in-wheat")
    relics = await hsr.list_relics()
    planars = await hsr.list_planars()
    relic = await hsr.get_relic("as-navigator-isee-sees-it")
    planar = await hsr.get_planar(309)
    moc, pf, shadow = await hsr.moc_tierlist(), await hsr.pf_tierlist(), await hsr.as_tierlist()
```

- `characters()`, `list_characters()`, and `get_character()` preserve separate Trailblazer paths and other character forms. Lookups accept official IDs, source slugs, or unambiguous names.
- `character_build()` ports HSR Cards' extraction for downstream rendering, including full equipment, stats, skills, traces, synergies, and teams. Concise output preserves all structured records.
- `light_cones()`, `list_light_cones()`, and `get_light_cone()` cover summaries and detail-page stats/effects/recommended characters.
- `list_relics()`, `list_planars()`, `get_relic()`, and `get_planar()` keep Cavern Relics and Planar Ornaments separate.
- `moc_tierlist()`, `pf_tierlist()`, and `as_tierlist()` share one page/cache while retaining each mode's rankings.
- Banner methods use `character`, `light_cone`, or `both`; `redeem_codes()` includes rewards and official redemption URLs.

See the [Star Rail reference](docs/reference/star-rail.md) for return models, live Nanoka provenance, renderer migration, and cache resources. Nanoka's `hsr.live` version is used exclusively; the raw adapter can later be replaced by `nanoka-py`.

Every data method accepts keyword-only `force_new=False`. The default cache root is **`<cwd>/.prywen_cache/`**, including that exact spelling, with separate `arknights-endfield/` and `star-rail/` directories. A missing/corrupt cache or `force_new=True` fetches the selected section. Valid caches have no automatic TTL. Collection results include `.source`, `.diagnostics`, and `.delivery` provenance.

```python
async with Prydwen.Endfield() as endfield:
    fresh = await endfield.characters(force_new=True)

await Prydwen.clear_cache("arknights-endfield", resource="characters")
```

Requests use aiohttp and switch to a serialized cloudscraper worker for recognized Cloudflare challenges. The default request interval is 10 seconds. Cache hits do not make network requests. Challenges requiring interactive verification raise a typed error.

Use `characters()` for index summaries and `character_build()` for an individual guide. See [character builds](docs/guides/character-builds.md) for renderer examples and concise output. Source omissions remain unknown; contradictory banner dates are preserved with diagnostics. Images are returned as URLs rather than downloaded. This library is an independent project; source content and artwork belong to their respective owners.

## Documentation and development

The [documentation](docs/index.md) covers installation, examples, every method, output models, cache behavior, and adding games. Its section structure follows the SKPort documentation layout and builds as a static GitHub Pages site.

```console
python -m pip install -e ".[dev,docs]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m mkdocs build --strict
python -m build
```

Normal tests use minimized captured HTML and fake transports. Enable external requests explicitly with `python -m pytest -m live tests/live`. See [CONTRIBUTING.md](CONTRIBUTING.md) for maintenance and [the publishing guide](docs/maintainers/publishing.md) for GitHub Pages setup. A project license has not been selected.
