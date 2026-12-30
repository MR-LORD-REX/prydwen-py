# Endfield tiers and teams

Character and team tier lists preserve Prydwen's editorial grouping and assumptions.
Use `tier_list()` for operator placements and `team_tier_list()` for ranked compositions.

## Read character placements

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as client:
    ranking = await client.tier_list()
    print(ranking.context)
    for tier in ranking.tiers:
        for role in tier.roles:
            for placement in role.placements:
                print(tier.tier, role.role, placement.character.name, placement.tags)
```

`total_count` counts placements. One operator may occur in multiple roles or forms.
Source tier labels, tags, movement marks, and empty role columns remain available; the SDK does not turn them into a numerical score.
Show `context` with a ranking when its assumptions affect interpretation.

## Preserve team alternatives

Inside an active Endfield client context:

```python
ranking = await client.team_tier_list()
for tier in ranking.tiers:
    for team in tier.teams:
        print(tier.tier, team.name)
        print("Core group:", [member.name for member in team.core])
        for slot in team.slots:
            print(slot.position, [candidate.name for candidate in slot.candidates])
```

Each `TeamSlot.candidates` list describes alternatives for one source-defined teammate group.
Those alternatives are not simultaneous additional party members.
`position` is one-based after the separate core group; it is not an in-game formation position.

`TeamTierList.total_count` counts compositions without expanding every candidate combination.
For a character's guide-specific roster, explanation, and rotations, use [`character_build()`](character-builds.md) instead.
See [tier and team models](../../../reference/endfield/models/tiers-and-teams.md) for field contracts.
