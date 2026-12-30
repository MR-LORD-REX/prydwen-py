# Caching and refresh

!!! info "Shared behavior and game-specific refresh"
    The current guide is [Caching and refresh](../concepts/caching-and-refresh.md). It covers both games, their registered resource groups, and the different refresh scopes. The Endfield walkthrough below remains available for existing links.

The default root is captured when you construct a client: **`Path.cwd() / ".prywen_cache"`**. Its exact spelling is intentional. Endfield stores one JSON file per section or character guide under `arknights-endfield/` plus derived discovery metadata.

```text
.prywen_cache/
  arknights-endfield/
    characters.json
    weapons.json
    gear.json
    banners.json
    codes.json
    tier_list.json
    team_tier_list.json
    character_builds/
      si.json
    metadata.json
```

Valid entries have no automatic TTL. They remain until you refresh or clear them. A missing, corrupt, incompatible, or checksum-mismatched entry triggers a request and parsing for that one endpoint.

`force_new=True` bypasses cached data and writes a replacement only after parsing and validation succeed. A failed refresh raises a typed exception and preserves the old file. It never silently returns old data as a successful forced refresh.

Cache writes use a temporary file in the same directory followed by atomic replacement. Calls within one client coalesce simultaneous requests for the same resource. Separate processes can each fetch; the last valid writer wins. Returned models are reconstructed from disk, so changing a returned list does not change future cached results.

The cache stores no cookies, HTTP sessions, challenge pages, or Python pickles. Metadata records discovered identities and actual character paths; it can be rebuilt from valid catalogs without network access.

Endfield `character_build()` always caches the full guide, including when its first call uses `detailed=False`. Its concise output is a prose-only projection at read time. Switching modes can reuse the guide without another page request. The character index is also read for URL discovery; `force_new=True` refreshes the selected guide, while `characters(force_new=True)` explicitly refreshes discovery. [Star Rail concise output](../games/star-rail/guides/character-builds.md) has different projection rules.

## Override or clear

Star Rail uses the separate `star-rail/` game directory. Its indexes, three-mode tier dataset, guide and gear details, recommendation JSON, and versioned live Nanoka catalogs have independent resource keys. Full detail caches include explicit relationships. See [resource keys](../concepts/caching-and-refresh.md#resource-keys) and [refresh scope](../concepts/caching-and-refresh.md#refresh-scope) for both games.

```python
from pathlib import Path
from prydwen import Prydwen

cache_root = Path("data/prydwen-cache")

async with Prydwen.Endfield(cache_dir=cache_root) as endfield:
    await endfield.characters()

await Prydwen.clear_cache("arknights-endfield", resource="characters", cache_dir=cache_root)
await Prydwen.clear_cache("arknights-endfield", resource="character_builds", cache_dir=cache_root)
await Prydwen.clear_cache("arknights-endfield", cache_dir=cache_root)
await Prydwen.clear_cache(cache_dir=cache_root)
```

This fragment runs inside an async function. Pass the same root override when clearing. Endfield resource keys are `characters`, `weapons`, `gear`, `banners`, `codes`, `tier_list`, `team_tier_list`, and `character_builds`. Gear and gear sets share `gear`. `character_builds` clears all character guides while retaining the index. Clearing invalidates in-process writers that started before the clear, including writers inside the selected resource group. Another process can later repopulate a cleared resource.

Cache targets must stay inside the configured root; linked paths are rejected. If the working directory changes, an existing client keeps the root it captured. A separate `clear_cache()` call captures its own default CWD, so pass the original root explicitly when needed.
