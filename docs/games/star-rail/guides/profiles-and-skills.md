# Profiles and skills

Use `build.profile` for structured character facts, source-level stats, material totals, and the complete kit.
Flattened `build.skills`, `major_traces`, and `eidolons` are convenient summaries; the profile retains richer conditional groups and scaling records.

## Walk the complete kit

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    build = await client.character_build("acheron")
    for group in build.profile.skill_groups:
        print(group.title)
        if group.ally is not None:
            print("Requires ally:", group.ally.name)
        for skill in group.skills:
            print(skill.kind, skill.name, skill.default_level, skill.max_level)
            for level in skill.levels:
                print(level.level, level.parameters)
```

Base, enhanced, memosprite, Elation, and ally-specific skills remain separate source records.
The group's `ally` identifies an explicit condition when one is published; it should not be inferred from nearby character names.

`SkillLevel.parameters` is an ordered substitution vector for the associated `description_template`.
Its entries are not uniformly percentages or final damage values.
The structured `description` reflects the source's displayed level, while `default_level` and `max_level` describe available source controls where known.

## Keep source units visible

`toughness_damage` uses Prydwen's displayed units. The embedded source value is divided by three and rounded to an integer for this field.
`source_toughness_damage` preserves the unscaled embedded text.
`"-"` denotes an unavailable embedded value, while `None` can remain when only a rendered fallback is available.
Unknown energy cost does not establish that a skill is free or uses ordinary Energy.

## Read stats and material costs

`profile.stats` describes the displayed character level without equipped Light Cones, relics, or team buffs.
`profile.levels` preserves slider steps on both sides of an ascension cap; use `label` and `ascended` when distinguishing records at the same numerical level.
An empty level list can mean no reliable scaling data was available.

Material groups have their own scope notes. Ascension and Trace totals remain separate; do not combine them without considering those scopes.
Use `quantity_text` when `quantity` cannot be parsed into an integer.
Special Eidolon entries retain their published labels and are not forced into six numbered records.

## Choose detailed output for kit prose

`detailed=False` removes profile overview, skill and upgrade descriptions, extra-effect descriptions, and skill templates.
It retains level parameters and structured kit records.
Use detailed output to render full abilities or interpret parameters alongside their templates.

See [profile and skill models](../../../reference/star-rail/models/profiles-and-skills.md), [source content models](../../../reference/star-rail/models/content.md), and [character builds](character-builds.md).
