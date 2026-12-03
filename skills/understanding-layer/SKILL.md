---
name: understanding-layer
description: Look up acceptance criteria before development, record evidence when delivering a feature or fix, and answer questions about how a feature works or why it changed.
---

# Understanding Layer

Use Python 3.9+ to run `scripts/feature_record.py --root "<project>"` with the subcommands below. Resolve the script relative to this SKILL.md.

1. Run `find "<name>"` by name, alias or issue ID, optionally adding `--file path/to/file`. Read the matching record's goal and current behavior and reuse its ID and version.
2. Develop the feature or fix against its acceptance criteria. Give a new feature a short, stable ASCII ID.
3. Run the project's check with `run --scenario … --cmd … --files …` and keep the run ID. If `unlisted_changed_files` includes paths belonging to the feature, add them to `files` and repeat `run` before recording.
4. When behavior, acceptance criteria or an important trade-off changes, use `record` with the same files and run ID to save the current behavior, reason, scenario changes and assumptions. Use `record --example` for a starting payload or consult the [record protocol](references/record.md) for other evidence types and conflicts.
5. Read the [handoff guide](references/summary.md), then reply in the developer's language with the verification result and a link to the saved change.

For history questions, stop after lookup. If `stale` lists paths, name them, check current behavior, and distinguish the recorded reason from today's inference.

## Choose the record language

Use the `language` returned by `find` for an existing record, inferring it from the prose for a legacy record. For a new record, follow the project default or choose the documentation language, using the developer's language when the project gives no guidance.
The first Chinese or English record creates its glossary automatically. For additional languages, see [project language](references/record.md#project-language).
