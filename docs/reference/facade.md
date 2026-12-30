---
description: Construct independent game clients and clear registered persistent caches with the Prydwen facade.
---

# Prydwen facade

```python
from prydwen import Prydwen
```

`Prydwen.Endfield` and `Prydwen.StarRail` are constructor aliases for
[EndfieldClient][prydwen.games.endfield.client.EndfieldClient] and
[StarRailClient][prydwen.games.star_rail.client.StarRailClient]. Choose the game directly;
the facade does not own a shared network session. Both constructors use
`<current working directory>/.prywen_cache` unless `cache_dir` is supplied.

See [client lifecycle](../concepts/clients-and-lifecycle.md) for resource ownership
and [caching and refresh](../concepts/caching-and-refresh.md) for cache scope.

## Clear registered caches

`clear_cache()` needs no open client and makes no network requests. Pass the same custom
`cache_dir` used by your clients. With no game selected, a resource selector applies only
to games that register it. A missing cache is harmless.

The `character_builds` resource clears all character guides while retaining the character
discovery index. Game keys are `arknights-endfield` and `star-rail`; selectors are registered
resource names, rather than arbitrary filesystem paths.

::: prydwen.client.Prydwen.clear_cache
    options:
      heading_level: 3
      show_root_full_path: false

```python
import asyncio

from prydwen import Prydwen

asyncio.run(Prydwen.clear_cache("star-rail", resource="character_builds"))
```
