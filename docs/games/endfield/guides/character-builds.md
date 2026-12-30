# Endfield character builds

`character_build()` returns an operator guide with recommendations, source review ratings, teams, rotations, and calculation records.
Choose the operator with an exact identifier from `list_characters()`.

## Navigate the guide

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as client:
    build = await client.character_build("si")
    for option in build.weapons:
        print(option.rank, option.weapon.name, option.potential)
        print(option.performance.solo_percent, option.performance.team_percent)

    for option in build.gear_sets:
        print(option.name, [piece.name for piece in option.pieces])
        for alternative in option.alternatives:
            print("Replacement group:", [piece.name for piece in alternative.pieces])
```

| Field | Use |
| --- | --- |
| `review` | Source ratings, strengths, weaknesses, and ordered review content. |
| `weapons` | Ranked weapon options and their displayed Potential levels. |
| `gear_sets`, `gear_pieces` | Complete loadouts, grouped replacements, and individual-slot comparisons. |
| `potentials`, `skill_priority` | Operator-copy upgrades and source skill-priority expressions. |
| `synergies`, `teams` | Partner recommendations and named teams with guides and rotations. |
| `calculations` | Published reference setups, assumptions, and damage distributions. |
| `availability`, `updates` | Section publication states and independent source revision labels. |

## Keep comparisons and alternatives together

`solo_percent` and `team_percent` use percentage points relative to the source's comparison baseline: `110` means 110% of that baseline.
They are separate from damage-pie shares, which describe contributions to a total.
The SDK retains published values and assumptions; it does not run a combat simulation.

A `GearAlternative.pieces` list is one grouped replacement suggestion. Repeated equipment slots in a loadout remain separate records.
A `gear_set` value of `None` can represent a source-defined setless option.
Likewise, `GearPieceComparison.piece is None` can identify a displayed unequipped baseline.

## Render teams and rotations

`team.members` contains the complete roster represented by the guide. `displayed_members` preserves the members explicitly shown upstream.
When the source displays three partners and omits the guide owner, `owner_implicit` records that the owner was prepended.

Each `team.rotations` entry has one of two forms:

- `kind="sequence"` provides ordered `steps` without invented action durations.
- `kind="timeline"` provides actor `rows` and actions with `start_seconds`, `duration_seconds`, and computed `end_seconds`.

Timeline times describe the source visualization calibrated to its second markers.
`GuideBlock` records with `kind="rotation"` refer to the containing team's rotations by zero-based `rotation_index`.
Damage-chart `total_percent` sums the published slices without renormalizing source rounding.

## Handle unpublished sections

Inspect `build.availability` before deciding how to label an empty section:

```python
# Inside an existing async function, after loading build.
for section, state in build.availability.items():
    if state.status != "available":
        print(section, state.status, state.message)
```

`pending` indicates an explicit coming-soon placeholder. `unavailable` describes other empty content.
Keep the accompanying source message and [diagnostics](../../../concepts/provenance-and-diagnostics.md) available to consumers.

## Request shorter prose

`detailed=False` shortens paragraph/callout text, list-item descriptions, and review strengths and weaknesses.
It retains every structural recommendation, comparison, highlight, link, team, chart, and rotation record and marks `build.detailed` as `False`.
The full guide is cached before this projection, so a later detailed read can reuse it.

`force_new=True` refreshes the selected guide. Refresh `characters(force_new=True)` separately when a new operator is missing from discovery.
See the [build models](../../../reference/endfield/models/builds.md) and [client reference](../../../reference/endfield/client.md) for the complete contract.
