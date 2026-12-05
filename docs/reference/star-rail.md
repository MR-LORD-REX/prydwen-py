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
- `character_build(identifier, detailed=True, *, force_new=False, review_done=False, review=None)` returns `CharacterBuild`. All flags must be bools. `detailed=False` removes narrative sections and kit descriptions while retaining recommendations, qualifying conditions, ranks, statistics, skill level parameters, ratings, team slots, and saved maintainer review metadata.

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

The build parser supports both the captured legacy layout and the current character pages. `CharacterBuild.schema_version` is now `2`; incompatible version-1 guide caches are fetched again automatically. Existing method names, flat recommendation fields, identity resolution and review persistence remain supported.

Full results include:

- `.page_sections`: every published tab in source order. Each `PageSection.content` contains recursive `ContentNode` records for headings, paragraphs, emphasis, lists, links, images, tables with spans, disclosure panels, video references and nested controls. Scripts, executable URLs and SVG geometry are excluded. This preserves editorial content that has no dedicated numerical model.
- `.profile`: the 14 source level/ascension stat steps, original base-stat inputs, ascension and trace material groups with exact quantities and acquisition information, gallery images, all skill groups, traces and Eidolons. `SkillGroup.ally` explicitly identifies conditional ally variants. Skills preserve source IDs, icons, default/maximum levels, every level's parameter vector, description templates, effects, energy and toughness data. Toughness values retain both source catalog units and the displayed units. Special upgrades such as Affinitive Eidolons retain their source label instead of receiving an invented Eidolon number.
- `.analytics`: availability and its source reason, snapshot sample size, per-mode phase/sample/partner records, combined Light Cone/relic/planar observations, main-stat distributions for all four slots and E0-E6 usage. `ObservedValue` keeps exact display text, an optional numeric value and its unit. A missing value stays distinct from zero. Mixed sets remain one observation with multiple `EquipmentUsagePart` records, including explicit Flex members.
- `.review_ratings`: role, source tier, mode and the source investment condition, including separate Eidolon 0 and Eidolon 6 groups. `.review_sections` retain ordered content, paragraphs, highlights and tables.
- `.editorial_teams`: source names, tags, notes and four ordered slots. A slot's explicit role expression and alternatives are preserved without expanding every possible party combination. `.synergies` include full source identities and ordered content.
- `.teams`: every published mode, original ranks, application rates, phase and member identities. `.measurements` retain the exact performance/investment labels, including `E2` where the source uses it. Existing `.performance`, `.character_slugs` and `.character_assets` remain available.

Analytics mode keys are `moc`, `pf`, `as` and `aa`. The earlier `.teams` compatibility field retains `anomaly` for Anomaly Arbitration. Equipment observations have `equipment_scope="combined"`; they are not incorrectly attributed to the currently selected partner mode. Samples describe the source snapshot and are not claimed to count uses of the current character. Per-mode partners can be `None` when unpublished and an empty list when explicitly published empty. DOM-only fallback parses only the selected mode and adds diagnostics for missing hidden datasets.

`detailed=False` removes `.page_sections`, `.review_sections`, `.review_notes`, `.calculations`, `.team_comments`, `.synergy_intro`, kit description text/templates and synergy explanations. Equipment reasons, stat notes, editorial slot expressions, priorities and investment notes remain intact because they qualify structured choices. Analytics, ranks, team measurements, skill parameters and `ReviewInfo` are unchanged. The complete detailed model is always cached first.

```python
async with Prydwen.StarRail() as hsr:
    guide = await hsr.character_build("trailblazer-elation")
    for mode in guide.analytics.modes:
        print(mode.mode, mode.phase, mode.sample_size)
        for partner in mode.partners or []:
            print(partner.character.name, partner.usage.display)
    for group in guide.profile.skill_groups:
        print(group.title, group.ally)
        for skill in group.skills:
            print(skill.name, skill.default_level, skill.levels)
```

For downstream `hsr-guides`, import models from `prydwen.games.star_rail.models`. `BuildCardData` aliases `CharacterBuild`; familiar fields such as `.character.nanoka_id`, `.source_meta`, `.review`, `.light_cones`, `.relic_sets`, `.trace_priority`, `.editorial_teams`, and `.teams` remain available. Section-presence booleans are in `.sections`; `.diagnostics` follows this SDK's list of typed issues. Both `.character.official_id` and the retained `.character.nanoka_id` refer to the official game ID.

`AssetRef` retains `.ref`, `.relative_path`, `.local_name`, and `.source_url`, and now includes `.provider` (`prydwen` or `nanoka`). Observed Prydwen CDN links take priority; Nanoka supplies optional fallbacks and official identity enrichment. Prydwen references use a provider/host/path namespace for local filenames; do not prepend Nanoka's asset root to these paths. Missing icons remain optional. This SDK returns metadata and URLs; the rendering library handles downloads and local files. No rendering dependency or HSR Cards installation is required.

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
