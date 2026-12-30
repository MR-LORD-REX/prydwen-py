# Star Rail identities and forms

Each source character form remains a distinct record. Use a discovered source slug or official ID when a name could refer to more than one form.

## Discover identities

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    choices = await client.list_characters()
    for choice in choices:
        print(choice.identifier, choice.name, choice.official_id, choice.alternate_ids)

    character = await client.get_character("acheron")
    print(character.identifier, character.official_id)
```

`get_character()` resolves the character index without requesting that character's guide page.
Choose `character_build()` for kit details, recommendations, editorial teams, or analytics.

## Choose a lookup value

| Value | Meaning |
| --- | --- |
| Source slug, such as `"acheron"` | Prydwen page identity for a specific form. |
| Unambiguous source or resolved alias name | A matching name accepted only when it selects one indexed record. |
| Positive integer official ID | Identity resolved from the live game catalog. |
| String containing an official ID | The same official-ID lookup. |

`official_id` can be `None` when the live join is unresolved.
`source_id` and `source_unit_id` are Prydwen record keys; do not substitute them for an official game ID.
`identifier` is the Python alias of `slug`, while `page_url` aliases `source_url`.
See [serialization](../../../concepts/models-and-serialization.md) for the distinction between those properties and serialized computed fields.

Trailblazer Paths and March 7th forms are separate entries. `alternate_ids` can contain another official ID for the same source form, such as the other protagonist gender; it does not merge different Paths.

## Handle ambiguity and missing entries

Inside an active Star Rail client context:

```python
from prydwen.exceptions import NotFoundError

try:
    character = await client.get_character("March 7th")
except ValueError:
    # Display the discovered form slugs so the caller can choose precisely.
    for choice in await client.list_characters():
        print(choice.identifier, choice.name)
except NotFoundError as error:
    print("No indexed character:", error.url)
```

Invalid values or names matching multiple records raise `ValueError`; unmatched valid values raise `NotFoundError`.
Use `list_characters(force_new=True)` when a newly published form may be missing from a cached index.
Forcing a guide refresh can still resolve its initial identity from that cached index.

Equipment lookups use the same principle within their own catalogs; see [Light Cones and relics](light-cones-and-relics.md).
Full identity fields are in the [model reference](../../../reference/star-rail/models/identities-and-assets.md).
