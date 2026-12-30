# Star Rail banners and codes

Retrieve character and Light Cone Warp banners by source group and region, and read source-listed active redeem codes with official redemption links.

## Filter banners by region and category

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    current = await client.current_banners("character", region="asia")
    upcoming = await client.upcoming_banners("light_cone", region="na")
    for banner in current.banners:
        print(banner.name, banner.section, banner.patch)
    print("Upcoming Light Cone banners:", upcoming.total_count)
```

`banner_type` accepts `"character"`, `"light_cone"`, or `"both"`.
Regions are `"asia"`, `"eu"`, and `"na"`; Asia is the default.
`banners()` retains all source groups, while current and upcoming methods apply the selected regional schedule to the corresponding declared groups.
Upcoming results include teased entries.

`banner.section` remains the source's declaration. Unknown or invalid dates do not silently move a banner to a different section.
Each schedule retains raw timestamps, parsed aware bounds, chronology validity, and whether an end was unannounced.
`schedule.status(aware_datetime)` returns `"current"`, `"upcoming"`, `"ended"`, or `"unknown"` without making a request.
Invalid or insufficiently bounded schedules can remain unknown; inspect diagnostics when explaining these entries.

Featured links describe the entities explicitly linked on the source card, not the entire Warp pool.
Their official IDs remain optional when enrichment cannot resolve a unique match.

## Read codes and redemption links

Inside an active Star Rail client context:

```python
codes = await client.redeem_codes()
for code in codes.codes:
    print(code.code, code.redeem_url, code.expires_at)
    for reward in code.rewards:
        print(reward.name, reward.quantity)
```

`redeem_url` is a computed link to HoYoverse's official Star Rail gift page with the exact code safely encoded.
The SDK does not submit a redemption request.
The listing excludes manual expiry, known elapsed expiry, and source records that are not active.
An unknown expiry or quantity remains unknown and does not guarantee acceptance by the game.

All banner variants share one resource; codes use their own resource.
Both reapply time-dependent filters at every read, including cache hits.
Pass `force_new=True` when you need newly published source entries; `source.fetched_at` still distinguishes a cache snapshot from a fresh fetch.

See [banner and code models](../../../reference/star-rail/models/banners-and-codes.md), [provenance and diagnostics](../../../concepts/provenance-and-diagnostics.md), and [caching](../../../concepts/caching-and-refresh.md).
