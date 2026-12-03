# Feature record protocol

Run the installed `scripts/feature_record.py` with Python 3.9+. Pass the target project as `--root` before the subcommand. Examples below use a project-scoped installation and run from the project root. For a personal install, substitute the script path relative to its SKILL.md. Input and output use UTF-8.

## Project language

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . language
```

This read-only command returns the project glossary or JSON `null`. Before the first write, start with [assets/language.json](../assets/language.json). For English, use that file directly. For another language, copy it to a temporary file, replace both occurrences of the `en` language tag with the chosen tag (for example `fr-CA`), and translate all 16 label values into the team's terminology. Keep the keys intact. Codex prepares the glossary as part of the task.

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . language --init glossary.json
```

Pass `--init -` to supply JSON on stdin. This saves `.understanding/language.json` in the target project. Identical initialization is repeatable. If another session chose different terms first, read the saved glossary and use its language for the draft. Commit the glossary alongside the records.

Teams can edit the saved labels. The next write uses the new wording for the snapshot and the new entry. Earlier entries keep their original wording. To change the language of **new** records, add a complete glossary under `languages` and set `default` to its tag. Keep glossaries still used by older records.

Include the selected language tag in the change payload. For a legacy record, `find` returns `language: null`. Read the existing prose to identify its language. If needed, add its glossary under `languages`, keeping the project default. The original Chinese terms are built in for `zh`. The first substantive update saves the tag and adds hidden section markers while preserving historical entries. Keep those markers when manually editing Markdown.

## Find and write

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . find "payment"
python .agents/skills/understanding-layer/scripts/feature_record.py --root . record --input change.json
```

Omit `--input` to supply JSON on stdin. Use actual task facts in place of this illustrative example.

```json
{
  "feature_id": "order-payment",
  "language": "en",
  "name": "Order payment",
  "aliases": ["payment timeout"],
  "issues": ["PAY-42"],
  "change_id": "pay-42-first-retry",
  "expected_version": "new",
  "goal": "An order can still be paid after the first gateway timeout.",
  "current": "The order stays pending and the payment request enters the retry queue.",
  "summary": "Queue the first retry after a timeout",
  "reason": "A single gateway timeout used to end the payment attempt.",
  "evidence": [
    {
      "status": "observed",
      "scenario": "First timeout from a simulated gateway",
      "method": "test_first_timeout_queues_order",
      "revision": "payment module blob 4ed017f (example)",
      "result": "The order stayed pending and one retry entered the queue.",
      "output": "status=pending, queue_size=1"
    },
    {
      "status": "unverified",
      "scenario": "Retries exhausted",
      "result": "The first-timeout test did not exercise the notification."
    }
  ]
}
```

- Use lowercase ASCII letters, digits and single separating hyphens for `feature_id` and `change_id`. New records require `name`, `goal` and `expected_version: "new"`. For updates, use the version from `find`. Omitting `goal` preserves the saved goal, including direct edits. Renaming a feature retains its old name as an alias.
- Supply `current`, `summary`, `reason` and at least one evidence item on every write. Update `goal` when acceptance criteria change and explain why. Optional `details` can hold trade-offs, code references or links to related records. Optional `date` uses YYYY-MM-DD and defaults to the local date. Identify backfilled entries.
- Each evidence item needs `scenario`, `status` and `result`. For `observed` and `failed`, supply `method`, the tested `revision` and an actual `output` excerpt or a report `ref`. Use `inferred` for code inspection and `unverified` for outstanding checks. Preserve these status keys in every language.
- Use a tested commit, CI build or relevant workspace file hash for evidence. Preserve the original revision when citing an earlier result. An optional top-level `revision` identifies the code change itself. A report `ref` can point to an existing project-relative file or an HTTPS URL. Check that its contents support the conclusion.

## Receipts and retries

Successful writes return `path`, the change anchor in `detail`, the new `version` and a `status`. Repeating the same change ID and facts returns `unchanged` without duplicating the entry.

Exit code 3 indicates a conflict. Reread the record, preserve the other session's changes and merge the current behavior before retrying. Correct an already recorded fact with a new change ID. Exit code 2 reports input or filesystem errors. Link the change as saved only after a successful write.
