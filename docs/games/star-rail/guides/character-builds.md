# Star Rail character builds

`character_build()` returns a guide for one character form, combining the source profile, equipment recommendations, stat priorities, investment advice, and teams.
It preserves the distinction between editorial advice and observed player data.

## Read recommendations

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    build = await client.character_build("acheron")
    for cone in build.light_cones:
        print(cone.name, cone.superimposition, cone.score_text, cone.reason)
    for choice in build.main_stats:
        print(choice.slot, choice.values, choice.operators, choice.note)
    for target in build.stat_targets:
        print(target.stat, target.target, target.notes)
```

| Field | Meaning |
| --- | --- |
| `profile` | Profile facts, base stats, ascension steps, upgrade materials, conditional skills, and gallery references. |
| `light_cones`, `relic_sets` | Source equipment recommendations, performance labels, and qualifying conditions. |
| `main_stats`, `substat_priority`, `stat_targets` | Source priorities and target expressions without applying them to a character. |
| `trace_priority`, `investment` | Skill, major-Trace, Eidolon, and Light Cone investment advice. |
| `review_ratings`, `review_sections` | Source editorial ratings and prose. |
| `review` | [Locally maintained review metadata](review-metadata.md). |
| `editorial_teams`, `synergies` | Source-authored teams and recommended partners. |
| `analytics`, `teams` | [Observed usage and team measurements](analytics-and-teams.md). |
| `page_sections` | Ordered recursive content from extracted source tabs. |

## Preserve equipment conditions

`score` is a parsed relative-performance percentage in percentage points; `score_text` keeps its displayed qualifiers.
A recommendation score differs from a usage share.
Keep `superimposition`, source headings, recommendation categories, and `reason` together when displaying Light Cones.

A mixed two-plus-two relic setup can contain several `RelicRecommendation` records sharing a `combination_id`.
Render those components as one option within the source recommendation group.
`StatChoice.operators` preserves distinctions such as `>`, `>=`, and `/`; the flattened `values` list alone loses that relationship.
Likewise, stat targets retain source strings and conditions rather than calculated equipment totals.

## Request compact output

```python
# Inside an active Star Rail client context.
compact = await client.character_build("acheron", detailed=False)
print(compact.detailed)  # False
```

The full guide is cached before producing this projection.
Compact output removes narrative and kit descriptions while retaining structured options, numerical observations, parameters, equipment conditions, and maintainer review metadata.

| Affected content | Compact behavior |
| --- | --- |
| `page_sections`, `review_sections`, `review_notes`, `calculations`, `team_comments` | Cleared. |
| Nested `content` collections | Cleared. |
| Character, flattened skill, and extra-effect descriptions | Set to `None`. |
| Profile overview and structured skill/upgrade descriptions | Cleared. |
| Skill description templates | Set to `None`; level parameter records remain. |
| Synergy note, snippet, and introduction | Note becomes empty; snippet and introduction become `None`. |

Other qualifying text, including recommendation reasons, stat notes, and investment conditions, remains.
`sections` retains the original extraction flags even when compact output has removed associated narrative.
Choose detailed output when a renderer needs skill prose or parameter templates.

## Check availability and provenance

Empty content can reflect an unpublished section or an upstream layout without that data.
Inspect `warnings`, `diagnostics`, `sections`, and section-specific availability fields rather than inventing a missing recommendation.
`source_meta` carries supplemental source revision labels; primary fetch provenance remains in `source`, with separate `nanoka` enrichment provenance.

`force_new=True` refreshes the selected guide and its enrichment. Refresh the character index separately when discovering new forms.
See [build models](../../../reference/star-rail/models/builds-and-recommendations.md), [profiles and skills](profiles-and-skills.md), and the [client reference](../../../reference/star-rail/client.md).
