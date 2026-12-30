# Endfield banners and codes

Read declared banner groups and source-listed redeem codes with filters evaluated at the time of each read.
Cached source data keeps its original provenance while these time-sensitive projections are recomputed.

## Select banners

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as client:
    current = await client.current_banners("character", region="asia")
    upcoming = await client.upcoming_banners("weapon", region="eu")
    for banner in current.banners:
        print(banner.name, banner.section, banner.patch)
    print("Upcoming weapon banners:", upcoming.total_count)
```

`banner_type` accepts `"character"`, `"weapon"`, or `"both"`.
Regions are `"asia"`, `"eu"`, and `"na"`; Asia is the default.
`banners()` returns all declared source sections. Current and upcoming methods select source groups and exclude schedules known to contradict that grouping in the requested region.
Upcoming results include the source's teased entries.

## Inspect uncertain dates

`banner.section` records the source grouping. Each regional schedule independently preserves raw timestamps, parsed bounds, validity, and whether an end was unannounced.
Unknown or invalid dates retain the declared group and can carry diagnostics.

For an explicit evaluation, use an aware timestamp:

```python
from datetime import datetime, timezone

# After loading a banner; this does not make a request.
for schedule in banner.schedules:
    print(schedule.region, schedule.status(datetime.now(timezone.utc)))
```

`status()` returns `"current"`, `"upcoming"`, `"ended"`, or `"unknown"`.
An unannounced end does not establish an active interval by itself.
See [provenance and diagnostics](../../../concepts/provenance-and-diagnostics.md) when a source date is inconsistent.

## Read active code listings

Inside an active Endfield client context:

```python
codes = await client.redeem_codes()
for code in codes.codes:
    print(code.code, code.expires_at)
    for reward in code.rewards:
        print(reward.name, reward.quantity)
```

The client removes codes marked expired, those past a known expiry instant, and records whose source state is not active.
An unknown expiry stays unknown and does not guarantee the game will accept a code.
Reward quantities can also be unknown. The SDK returns source data and does not redeem a code.

All banner filters share the banner resource; code reads use a separate resource.
Pass `force_new=True` to refresh the relevant source page.
See [banner and code models](../../../reference/endfield/models/banners-and-codes.md) for details.
