# Endfield identifiers

Use the exact `identifier` from the discovery method for the resource you want.
An identifier selects a source record; a display name is for presentation.

## Discover, then select

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as client:
    choices = await client.list_gears()
    if choices:
        selected = choices[0]
        piece = await client.gear(selected.identifier)
        print(piece.name, piece.identifier, piece.slot)
```

| Resource | Discovery | Lookup |
| --- | --- | --- |
| Operator guide | `list_characters()` | `character_build(identifier)` |
| Gear piece | `list_gears()` | `gear(identifier)` |
| Named gear set | `list_gear_sets()` | `gear_set(identifier)` |
| Weapon identity | `list_weapons()` | Identity discovery; there is no public weapon-detail method. |

The discovery methods return name/identifier pairs in source order.
`characters()` supplies richer operator summaries when you need assets, release flags, or source ratings.

## Preserve distinct records

Different gear records can share a name while having different levels, stats, or identifiers.
Keep the returned identifier as the selection value in a UI or stored application record.
Some gear identities use a marked `local-` fallback when source metadata cannot establish a normal source identity.

`character_build()` requires a safe lowercase source slug containing letters, digits, and internal hyphens.
It checks membership in the character index before requesting the guide.
A valid-looking slug absent from that index raises `NotFoundError`.

## Refresh discovery separately

Refresh the relevant list when looking for a newly published record:

```python
# Inside an active Endfield client context.
choices = await client.list_characters(force_new=True)
```

Forcing a character-guide refresh refreshes the selected guide; its initial character-index lookup can still use cache.
See [caching and refresh](../../../concepts/caching-and-refresh.md) for resource-level behavior and [the client reference](../../../reference/endfield/client.md) for exact arguments.
