# {{ project_title }}

{{ project_summary }}

## Working languages

| Role | Language |
|---|---|
| Source | {{ source_language }} |
| Target | {{ target_language }} |

## Works and translation units

| Work | Translation-unit structure | Location |
|---|---|---|
| {{ work_title }} | {{ chapter_section_scene_or_other }} | `{{ work_path }}` |

## File map

| Role | Path | Notes |
|---|---|---|
| Source material | `{{ source_path }}` | {{ source_note }} |

Add a row for the working translation when it exists. As each unit progresses, record the actual paths of its source-preparation handoff, drafting notes, preserved initial draft, and finalization notes. The working translation is the file being edited; the initial draft is its unchanged copy from before finalization. Drafting notes record the AI's work, while finalization notes record the user's decisions and stated reasons. Do not list or create files merely to fill this map.

## Project references

Link only the reference documents that currently exist, such as:

- glossary;
- character or speaker profiles;
- background notes;
- translator style;
- source inventory.

## Translation workflow

Source preparation → Translation → User-led finalization

Use the detailed stage instructions supplied by novel translation workbench. Cross-unit distillation uses the separate `translation-distillation` skill only when the user starts it; it is not the next stage after each unit.

## Continue work

Use the saved files above to continue in the current conversation or start a new one.

```text
Use $novel-translation-workbench. Read this README and perform the translation stage for {{ translation_unit }}.
```

## Project conventions and constraints

Record only durable constraints that affect later translation decisions.
