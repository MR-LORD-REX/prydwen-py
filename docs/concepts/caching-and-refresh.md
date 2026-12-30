# Caching and refresh

Every game client persists validated resource data as JSON. A valid entry has no automatic expiry: it remains available until you explicitly refresh or clear it. Choose a refresh schedule that suits how current your application needs its source snapshot to be.

## What a read does

1. Check the selected resource's cache and validate its schema, source identity, and payload checksum.
2. Reuse a valid entry, or fetch and parse the source after a cache miss.
3. Return a model with delivery metadata for this read.

A missing, corrupt, or incompatible entry becomes a cache miss. A filesystem access failure raises `CacheError`. A refresh is persisted only after parsing and validation succeed. If a forced refresh fails, it raises and preserves the old valid file; it does not return that file as a successful refresh.

The default root is **`Path.cwd() / ".prywen_cache"`**, with that exact spelling. It is captured when you construct the client. Endfield and Star Rail use separate `arknights-endfield/` and `star-rail/` directories below the root.

## Inspect the current read

This complete example reads the same resource twice, then explicitly refreshes it:

<!-- offline-example: endfield -->
```python
import asyncio

from prydwen import Prydwen


async def main() -> None:
    async with Prydwen.Endfield() as client:
        first = await client.characters()
        cached = await client.characters()
        refreshed = await client.characters(force_new=True)

        assert cached.delivery is not None
        assert cached.delivery.from_cache is True
        assert cached.source == first.source
        print(cached.source.fetched_at, cached.delivery.read_at)

        assert refreshed.delivery is not None
        assert refreshed.delivery.from_cache is False


asyncio.run(main())
```

The first read may already be cached from an earlier process. `source.fetched_at` records the source fetch; `delivery.read_at` records this call. Runtime delivery metadata is excluded from serialization. See [provenance and diagnostics](provenance-and-diagnostics.md) for the other timestamps and versions.

## Refresh scope

`force_new=True` refreshes the selected resource. It does not refresh every resource that a method consults.

| Operation | Refresh scope |
| --- | --- |
| Endfield `character_build(...)` | Selected character guide. Discovery still uses the character index's normal cache policy. |
| Endfield `gear(...)`, `gear_set(...)` | Shared gear and set catalog. |
| Star Rail `character_build(...)` | Selected guide and its live identity enrichment. Initial character lookup can use a cached index. |
| Star Rail `get_light_cone(...)`, `get_relic(...)`, `get_planar(...)` | Selected detail, its recommendation relationship, and identity enrichment. Discovery indexes can remain cached. |
| Star Rail mode tier methods | Shared tier-list resource, projected into the requested mode. |
| Banner methods | Shared banner resource for that game. |
| `redeem_codes(...)` | That game's code resource. |

Refresh the discovery method separately when you need newly added entities. For example, call `characters(force_new=True)` before requesting a newly published character guide.

Banner projections and code expiry are evaluated at read time, including cache hits. These checks can remove entries with known elapsed dates; they cannot discover newly published records or upstream corrections. See the [Endfield](../games/endfield/guides/banners-and-codes.md) and [Star Rail](../games/star-rail/guides/banners-and-codes.md) timing guides.

## Full and concise guides

Both games persist the full character guide even when the first request uses `detailed=False`. Concise output is derived after loading and never replaces the full cached guide. Switching output modes can reuse the same guide resource.

The projections differ: [Endfield](../games/endfield/guides/character-builds.md) shortens selected prose while retaining its structural records; [Star Rail](../games/star-rail/guides/character-builds.md) removes narrative sections and kit descriptions while retaining structured data and conditions.

Star Rail's [`review_done` option](../games/star-rail/guides/review-metadata.md) deliberately updates the cached full guide, including on a cache hit. A cache hit therefore does not always mean the operation performs no local writes.

## Override or clear

Pass the same cache root to construction and clearing. `clear_cache()` does not require an open client.

```python
import asyncio
from pathlib import Path

from prydwen import Prydwen


async def main() -> None:
    cache_root = Path("data/prydwen-cache")
    async with Prydwen.Endfield(cache_dir=cache_root) as client:
        await client.characters()

    await Prydwen.clear_cache(
        "arknights-endfield",
        resource="characters",
        cache_dir=cache_root,
    )


asyncio.run(main())
```

| Selection | Effect |
| --- | --- |
| `clear_cache("arknights-endfield", resource="character_builds")` | Remove all Endfield character guides while retaining the index. |
| `clear_cache("star-rail")` | Remove registered Star Rail caches. |
| `clear_cache(resource="characters")` | Clear the character resource for each game that registers it. |
| `clear_cache()` | Clear registered caches for both games. |

These calls use the default root unless `cache_dir` is supplied. If your working directory changes, an existing client retains its captured root while a later `clear_cache()` call resolves its own default root.

## Resource keys

Use resource group names from this table, rather than a file path or an individual character identifier. An unsupported game or resource raises `ValueError`.

| Game | Registered cache groups |
| --- | --- |
| `arknights-endfield` | `characters`, `weapons`, `gear`, `banners`, `codes`, `tier_list`, `team_tier_list`, `character_builds` |
| `star-rail` | `characters`, `light_cones`, `relic_sets`, `banners`, `codes`, `tier_list`, `character_builds`, `light_cone_details`, `relic_details`, `used_by`, `nanoka_manifest`, `nanoka_catalogs` |

## Persistence guarantees

Writes replace a complete JSON file atomically from a temporary file in the same directory. Simultaneous loads of one resource within a client are coalesced. Separate clients or processes can each fetch; the cache does not provide a cross-process request lock.

Clearing a resource invalidates in-process writes already associated with that cache root and game, including child guides in the selected group. A separate process can repopulate it later. Cache paths must remain within their configured root; linked paths are rejected.

The cache stores data rather than sessions, cookies, or Python pickles. Derived `metadata.json` discovery fragments can be rebuilt from valid resources. Returned lists and dictionaries can be modified in memory, but those changes do not edit the persistent entry.
