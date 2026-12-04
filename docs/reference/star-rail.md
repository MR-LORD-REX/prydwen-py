# Honkai: Star Rail

`Prydwen.StarRail()` provides character guides, Light Cone details, Cavern Relics, Planar Ornaments, three tier lists, banners, and codes. Use it inside an asynchronous context. Every data method accepts keyword-only `force_new=False`.

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as hsr:
    characters = await hsr.list_characters()
    acheron = await hsr.character_build(1308)
    concise = await hsr.character_build("acheron", detailed=False)
    cone = await hsr.get_light_cone("a-dream-scented-in-wheat")
    relic = await hsr.get_relic("as-navigator-isee-sees-it")
    planar = await hsr.get_planar(309)
    moc = await hsr.moc_tierlist()
    pf = await hsr.pf_tierlist()
    shadow = await hsr.as_tierlist()

    print(acheron.character.official_id, cone.stats.atk)
    print(relic.bonuses, planar.used_by)
```

## Identities and live Nanoka data

Character, Light Cone, and relic lookups accept a Prydwen slug, an unambiguous name, a positive official numeric ID, or its string representation. A missing entity raises `NotFoundError`. Ambiguous names raise `ValueError` and require a form slug or official ID. Prydwen's internal IDs remain separate in `source_id` and, for characters, `source_unit_id`.

Each Trailblazer path has its own source entry and primary official ID: Destruction `8001`, Preservation `8003`, Harmony `8005`, Remembrance `8007`, and Elation `8009`. Available female IDs are accepted through that entry's `alternate_ids`; this does not merge different paths. March 7th's Preservation and Hunt entries also remain separate. Use `march-7th-swordmaster` or `1224` for Hunt. Bare `Trailblazer` or `March 7th` is ambiguous.

Nanoka enrichment uses the raw manifest at `https://static.nanoka.cc/manifest.json` and only its `hsr.live` version. The adapter reads `{character,lightcone,relicset}.json` under that version. It never substitutes `latest`, beta catalogs, or Prydwen internal keys for missing official IDs. Unresolved joins retain the source identity, set the official ID to `None`, and add a diagnostic.

The internal `RawNanokaClient` is isolated in `games/star_rail/nanoka.py` so a future `nanoka-py` integration can replace it. Result `.nanoka` records the live version and all four JSON sources; `.source` describes the Prydwen document. Importing or constructing the client makes no network requests. A complete valid cache hit does not contact either provider.

## Characters and builds

- `characters()` returns `AllCharacters` with `.characters` and `.total_count` in source order.
- `list_characters()` returns `Identifier` models containing `.name`, `.identifier`, `.official_id`, and `.alternate_ids`.
- `get_character(identifier)` returns one `Character` summary from the index.
- `character_build(identifier, detailed=True, *, force_new=False, review_done=False, review=None)` returns `CharacterBuild`. All flags must be bools. `detailed=False` shortens descriptive prose while keeping all recommendations, conditions, ranks, stats, skills, tiers, teams, and complete review notes.

New builds have draft review metadata: `status="draft"`, with `reviewer`, `reviewed_at`, and `note` all `None`. Set `review_done=True` to save `status="reviewed"`, `reviewer="maintainer"`, the current timezone-aware UTC timestamp in `reviewed_at`, and `note=None`.

```python
async with Prydwen.StarRail() as hsr:
    reviewed = await hsr.character_build(1308, review_done=True)
    custom = await hsr.character_build(
        "acheron",
        review_done=True,
        review={"reviewer": "Sneha", "note": "Checked equipment and stat targets."},
    )
```

`review` accepts a mapping or `ReviewInfo` model from `prydwen.games.star_rail.models`. Only explicitly supplied fields override the completed-review defaults, including explicit `None` values for nullable fields. `status` accepts `draft`, `reviewed`, or the previously supported `approved`; `reviewed_at` accepts a datetime or an ISO 8601 datetime string. Supplying `review` without `review_done=True` raises `ValueError`; invalid fields fail validation before any requests.

When a valid build cache exists and `force_new=False`, the method updates that cache before returning, without fetching either provider. When fetching a new build, it applies the review before the initial cache write. Both paths save the full guide, even with `detailed=False`, and update the cache checksum and discovery metadata. Calls with the default `review_done=False` preserve an existing cached review. A forced refresh creates a new draft unless `review_done=True` is also supplied.

The build extraction ports HSR Cards' Prydwen data contracts and supports both its captured layout and Prydwen's current layout. It retains ranked Light Cones and superimpositions, relic/planar groups, specialist conditions, paired two-piece sets, main-stat alternatives, exact priority expressions/operators, qualified stat targets, skills, traces, investment notes, editorial team alternatives, synergies, and analytics teams. Current pages also provide review sections, role ratings, and eidolons. Unpublished sections stay empty with availability flags and diagnostics.

Analytics retain the source's separate MOC, PF, AS, and Anomaly modes. Their metrics and snapshot/rank values remain source data; the library does not calculate combat performance or infer missing modes.

For downstream `hsr-guides`, import models from `prydwen.games.star_rail.models`. `BuildCardData` aliases `CharacterBuild`; familiar fields such as `.character.nanoka_id`, `.source_meta`, `.review`, `.light_cones`, `.relic_sets`, `.trace_priority`, `.editorial_teams`, and `.teams` remain available. Section-presence booleans are in `.sections`; `.diagnostics` follows this SDK's list of typed issues. Both `.character.official_id` and the retained `.character.nanoka_id` refer to the official game ID.

`AssetRef` retains `.ref`, `.relative_path`, `.local_name`, and `.source_url`. This SDK returns metadata and URLs; the rendering library handles asset downloads and local files. No rendering dependency or HSR Cards installation is required.

## Light Cones and sets

- `light_cones()` returns `AllLightCones` index summaries.
- `list_light_cones()` returns name/slug/official-ID records.
- `get_light_cone(identifier)` returns `LightCone` from that cone's own detail page, with `.rarity`, `.path`, `.obtained_from`, `.level`, `.stats`, `.effects`, and `.used_by`.
- `list_relics()` and `list_planars()` return separate identity lists from the shared relic-set index.
- `get_relic(identifier)` returns a Cavern Relic `RelicSet`, including two- and four-piece bonuses.
- `get_planar(identifier)` returns a Planar Ornament `RelicSet`, including its two-piece bonus.

Passing a planar to `get_relic` or a Cavern Relic to `get_planar` raises `NotFoundError`. Detail parsing validates the page owner and set category before caching. Effects and bonuses retain source prose and highlights, including all displayed superimposition values. These values come from detail pages rather than the index's abbreviated descriptions.

The pages load recommended characters from public Prydwen JSON endpoints under `/api/star-rail/light-cones/<slug>/characters` and `/api/star-rail/relic-sets/<slug>/characters`. The client explicitly fetches these relationships on a detail cache miss. `.used_by_source` records that response, and each recommended character retains its official ID and specialist flag. A successful empty relationship is valid; a malformed response raises `UpstreamSchemaError`.

## Three tier methods

`moc_tierlist()`, `pf_tierlist()`, and `as_tierlist()` each return `ModeTierList`. They parse one shared page and cache all three modes together. `.mode_key` is respectively `moc`, `pure`, or `apo`, matching Prydwen's fields.

Each result has `.mode`, `.roles`, `.groups`, and a flattened `.tiers` property. A tier contains `.roles`, and a role contains `.characters`. Placements retain source tier labels, distinct roles, eidolons, tags, movement/watchlist marks, and official IDs. An older DOM-only page can supply only its selected mode; requesting another unavailable mode raises a schema error.

## Banners and codes

`banners(banner_type="both")`, `current_banners(banner_type="both", region="asia")`, and `upcoming_banners(banner_type="both", region="asia")` return `AllBanners`. Types are `character`, `light_cone`, or `both`; regions are `asia`, `eu`, or `na`. Unknown or contradictory schedules remain visible with diagnostics. Upcoming includes teased entries.

`redeem_codes()` returns `RedeemCodes` with `.codes` and `.total_count`. Rewards keep source names, quantities, and images. Each code has an official `.redeem_url`. Known expiry is applied on every read, including cache hits. An unknown expiry remains unknown and does not guarantee redeemability.

## Cache and refresh

The default game directory is `<cwd>/.prywen_cache/star-rail/`. Valid caches have no automatic TTL. Refresh the relevant method explicitly when you want a new source snapshot. Full builds are cached before concise projection. A detail refresh replaces its own page and recommendation response while keeping discovery indexes cached; refresh those indexes through their own methods.

Resources are `characters`, `light_cones`, `relic_sets`, `banners`, `codes`, `tier_list`, `character_builds`, `light_cone_details`, `relic_details`, `used_by`, `nanoka_manifest`, and `nanoka_catalogs`. Live identity documents are versioned under `nanoka_catalogs/`. Refreshing an enriched collection or relationship also refreshes its live manifest/catalog inputs. Existing cached guide results retain their recorded Nanoka version until refreshed.

```python
async with Prydwen.StarRail(cache_dir="data/prydwen") as hsr:
    await hsr.characters(force_new=True)
    await hsr.character_build(1308, force_new=True)

await Prydwen.clear_cache("star-rail", resource="character_builds", cache_dir="data/prydwen")
```

The constructor shares Endfield's `cache_dir`, `timeout`, `request_interval`, `max_response_bytes`, and caller-owned `transport` options. An additional `nanoka_transport` can supply raw JSON in offline applications or tests. Owned HTML and JSON transports apply the same response limits, pacing, retries, and challenge handling. Failures use the shared typed exceptions described in [errors and retries](../guides/errors-and-retries.md).
