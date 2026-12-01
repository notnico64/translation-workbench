---
name: novel-translation-workbench
description: Translate novels and serialized fiction through source preparation, terminology alignment, drafting, and user-led finalization. Use for chapter-by-chapter or batch translation, and for producing reflowable Chinese and bilingual EPUB editions when requested.
license: MIT
metadata:
  version: "1.1.0"
  upstream_version: "0.2.0"
  upstream_url: "https://github.com/notnico64/translation-workbench/commit/b90a766a4ea92be02f6f1e9f543fa89b24e3415e"
---

# novel translation workbench

Guide a novel or serialized-fiction project from source material to a user-approved final translation. Use the project's languages, chapter boundaries, existing files, and established structure. The workflow can continue through EPUB production when requested.

## User interaction

- Follow the user's request. Do not force a setup questionnaire, a fixed opening message, or a particular next stage.
- Inspect the current request and available project files before asking questions. Ask only for missing information that materially changes the work.
- When a decision has a small, clear set of options, prefer a structured user-input tool exposed by the current runtime. Examples include Claude Code's `AskUserQuestion`, Codex's `request_user_input`, or an equivalent tool.
- Use ordinary conversation for paths, document uploads, long explanations, terminology evidence, translation choices, and other open-ended answers.
- If no structured user-input tool is available, ask a concise plain-text question.
- Never treat a tool-selection response as authorization for a different file mutation, external action, or publication.

## Start from the user's situation

1. Read a project-level `README.md` when one exists and appears to describe the translation project.
2. Determine whether the user is creating a new project, adopting existing material, starting a new translation unit, or continuing a named stage.
3. Accept any user-specified work, section, chapter, scene, or other translation unit. Never assume the user starts with the first unit.
4. Preserve the user's existing directory structure when it is workable. For a new project, use the recommended structure in [project initialization](references/project-initialization.md).
5. Treat user-supplied source files and reference documents as read-only inputs. Create derived working documents from the templates without overwriting the originals.
6. Create glossary, character, background, source, or style documents only when real content exists for them. Do not create empty project files merely because templates are available.
7. After initialization, continue only as far as the user's request requires.

For initialization, adoption of existing material, or recovery from an incomplete setup, read [project-initialization.md](references/project-initialization.md).

## Route the requested stage

- **Explain or plan:** Explain the relevant part of the workflow without creating files unless the user asks.
- **Prepare source material:** Read [sourcing.md](references/sourcing.md).
- **Draft a translation:** Read [translation.md](references/translation.md).
- **Merge decisions and finalize:** Read [finalization.md](references/finalization.md).

For novel-specific workflows, read the corresponding reference alongside the relevant stage above:

- Use [exploratory translation](references/exploratory-translation.md) when building a glossary and establishing character voices from early chapters.
- Use [batch translation](references/batch-pipeline.md) when the user requests batch work across chapters. Use the available subagent tool when parallel delegation is authorized.
- Use [centralized review](references/centralized-review.md) to prepare a combined list of chapter decisions and to resume review records from the earlier workflow.
- Use [EPUB production](references/epub-production.md) when asked to publish reflowable Chinese and English–Chinese editions. Run the [EPUB builder](scripts/build_epubs.py) with the novel's `--project-root`. Read the production reference for chapter pairing, book metadata, and optional covers.

When the user starts a cross-unit review of completed translations, use the separate `translation-distillation` skill if available. Keep cross-unit distillation outside each chapter's finalization.

If a requested stage lacks its required inputs, report the missing input and stop that stage. Do not silently reconstruct an earlier stage from guesses.

## Continue across stages

Continue in the current conversation or in a new one, as the user prefers. Record completed work and the next pending decision in the project README and stage artifacts so another conversation can resume from disk.

## Deterministic checks

Use the bundled read-only checkers when their inputs are available.

- `scripts/check_translation_context.py` validates a unit's JSON handoff, checks durable terminology against the glossary, verifies selected Markdown sections, and returns the exact context to read.
- `scripts/check_stage.py` checks stage prerequisites, protects an existing finalization record, and confirms that a new finalization begins from the saved initial draft. It also checks the draft hashes in existing independent-review records.

Resolve `<skill-dir>` from this skill's installed location. Resolve project files from the explicit project root or paths recorded in the project README.

```text
python <skill-dir>/scripts/check_translation_context.py --project-root <project-root> --handoff <handoff.json>
python <skill-dir>/scripts/check_stage.py <stage> --project-root <project-root> [stage-specific paths]
```

Treat `status: ready` with an empty `warnings` array as a passed context gate. `material_incomplete`, `terms_pending`, or `blocked` means stop the requested stage and report what remains. `error` means the input or checker invocation must be corrected.

## Invariants

- Keep source meaning, order, scope, and uncertainty intact. Do not add background information to the translation merely because it appears in reference material.
- Distinguish source text and verified facts, user-confirmed choices, and AI-written work notes. An AI note records what was considered; it does not establish that the choice was correct.
- Search existing project terminology before proposing a new durable term.
- Add or change durable glossary, character, background, or translator-style guidance only after the user has approved the underlying judgment.
- Keep chapter- or passage-specific choices in drafting or review notes instead of turning them into universal project rules.
- During finalization, apply non-mechanical changes only after recording the user's decision.
- Never overwrite an existing finalization record, initial-draft snapshot, or user-supplied source file without explicit authorization.
- Preserve the initial draft before finalization changes it. Record where the snapshot can be retrieved for a later, user-started distillation.
- Run EPUB production only when requested and use the exact editions and layout the user asks for.
- Do not claim that behavior or translation quality has been validated for an untested model or language pair.

## Templates

Templates are under `assets/templates/`. Adapt their language and headings to the user's working language while preserving their information roles.

- `project-readme.md`: project entry point and file map
- `glossary.md`: durable, user-approved terminology
- `character-profiles.md`: character and voice guidance
- `background-notes.md`: background facts and provenance
- `translator-style.md`: durable translation style decisions
- `sources.md`: source and research inventory
- `sourcing-handoff.json`: machine-readable source-preparation handoff
- `drafting-notes.md`: passage-level translation choices
- `review-notes.md`: paragraph-by-paragraph finalization decisions and reasons
