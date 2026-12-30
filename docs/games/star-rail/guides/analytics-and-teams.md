# Analytics, tiers, and teams

Star Rail guides expose observed player data and source-authored recommendations separately.
Choose the collection that matches the question you are answering.

| Question | Data |
| --- | --- |
| What does the source recommend? | `build.editorial_teams`, `build.synergies`, and equipment recommendations. |
| What appeared in the source sample? | `build.analytics` and `build.teams`. |
| How does the source rank characters in a mode? | `moc_tierlist()`, `pf_tierlist()`, or `as_tierlist()`. |

## Read usage with its sample context

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    build = await client.character_build("acheron")
    analytics = build.analytics
    print(analytics.available, analytics.sample_size, analytics.sample_scope)
    if not analytics.available:
        print(analytics.unavailable_reason)
    for mode in analytics.modes:
        print(mode.label, mode.phase, mode.sample_size)
        if mode.partners is None:
            print("Partner data unavailable")
        else:
            for partner in mode.partners:
                print(partner.character.name, partner.usage.display)
```

The sample size describes the source snapshot, not an inferred count of the selected character's uses.
Equipment and Eidolon cards have combined scope; they do not inherit whichever partner mode is selected on the source page.
`partners=None` means unavailable data, while `partners=[]` means an explicitly published empty dataset.
An available analytics section does not guarantee that every subsection is published.

`ObservedValue` keeps display text, a parsed number where available, and a unit.
Percentage displays retain percentage points: `"78.88%"` becomes `78.88`, not `0.7888`.
An unavailable marker has `value=None`; a measured zero remains `0.0`.
Observed equipment shares describe complete options, including grouped mixed sets, without renormalizing the source.

## Separate editorial slots from observed lineups

For `editorial_teams`, prefer `team.slots`: every slot contains its alternative candidates.
The flattened `team.members` can exceed the party size because it includes alternatives.
Legacy and current source layouts use different member slot-number conventions, so the parent grouping is the reliable structure.

For sampled `build.teams`, use each mode's `variants` and their `measurements`.
Every measurement retains the exact investment heading and a nested value with `cycles` or `score` units.
A second metric column is not automatically E1: a source heading can specify E2 or another condition.
Legacy `raw_metrics` retain source nulls and sentinel values, so use the structured observations when available.

Analytics mode keys are `moc`, `pf`, `as`, and `aa`; the compatibility `TeamMode` collection uses `anomaly` for Anomaly Arbitration.

## Read mode-specific tiers

Inside an active Star Rail client context:

```python
ranking = await client.moc_tierlist()
for tier in ranking.tiers:
    for role in tier.roles:
        for character in role.characters:
            print(tier.name, role.name, character.name, character.eidolon)
```

The three public tier methods project one shared cached tier-list resource.
Forcing any mode refreshes that resource, rather than a separate page for each mode.
A missing source mode raises `UpstreamSchemaError`.
Tier groups, empty role columns, repeated character placements, investment labels, and source tags remain intact.

See [analytics and team models](../../../reference/star-rail/models/analytics-and-teams.md), [tier models](../../../reference/star-rail/models/tiers.md), and [provenance](../../../concepts/provenance-and-diagnostics.md).
