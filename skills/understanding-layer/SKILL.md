---
name: understanding-layer
description: Look up a feature's acceptance criteria before developing or fixing it. Maintain its history when behavior or important trade-offs change, summarize verification at handoff, and answer questions about how a feature works or why it changed.
---

# Understanding Layer

Keep a readable history for each feature in the project that owns it. Reply in the developer's language. Write the shared record in the project's documentation language.

## Find the feature

Run `scripts/feature_record.py --root "<project>" find "<name>"` with Python 3.9+. Resolve the script relative to this SKILL.md and pass the target project's root explicitly. On Windows, the Python runtime bundled with Codex Desktop is also suitable.

Search by name, alias or issue ID. An empty query lists all records. Add `--file path/to/file` to select features tracking that file. Read the matching Markdown and check its goal and entry point. Reuse its ID across fixes. Give a new feature a short stable ASCII ID and capture its acceptance criteria.

For history questions, keep the lookup read-only. When `stale` lists paths, first tell the user the record may be out of date and name the changed paths. Check current behavior before answering, link the relevant history, and distinguish the recorded reason from today's inference.

## Choose the record language

When writing an existing record, use the `language` returned by `find`. A legacy record returns `null`: infer its language from its goal and current behavior, since its template always used Chinese headings. For a new record, use the default returned by `language`. If the project has no saved glossary, choose the language from its explicit documentation policy, then its existing records and team documentation. Use the conversation language when the project offers no guidance.

Before the first write, initialize the project glossary as described in the [record protocol](references/record.md#project-language). Supply idiomatic section headings and evidence labels in the chosen language. Use the saved terminology for subsequent writes. Translate explanatory prose where needed and preserve literal commands, output, errors and identifiers.

## Record a change

Save one meaningful entry when user-visible behavior, acceptance criteria or an important implementation choice changes. Routine formatting needs no entry. Consolidate attempts from the same fix. For a change spanning features, put details under the primary feature and cross-reference it where useful.

- Update the full current behavior, retaining relevant boundaries. Explain what changed and why. For backfilled history, identify the source and acknowledge an unknown reason.
- Execute the project's check with `run --scenario … --cmd … --files …` and keep its run ID. Report external CI and manual observations as `reported`. A mocked delivery establishes that the mock received a call.
- If `unlisted_changed_files` includes files belonging to this feature, add them to `files` and repeat `run` before `record`.
- Send the affected project-relative `files` with `record` so the script computes the revision. Include `behavior` for changed scenarios and `assumptions` for implicit decisions that carry risk. Follow the [record protocol](references/record.md) for evidence fields, writes and conflicts.
- Before writing the completion reply, read the [handoff guide](references/summary.md). Use the returned path and change anchor. When the chat can link only to a file, name the change alongside the link.
