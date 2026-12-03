# Feature record protocol

Run the installed `scripts/feature_record.py` with Python 3.9+. Pass the target project as `--root` before the subcommand. Examples below use a project-scoped installation and run from the project root. For a personal install, substitute the script path relative to its SKILL.md. Input and output use UTF-8.

## Project language

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . language
```

This read-only command returns the project glossary or JSON `null`. A first `record` with `language` set to `zh` or `en` saves the built-in terms and sets the project default. Omitting the language selects Chinese in a new project. For another language, copy [assets/language.json](../assets/language.json), change the default and language tag (for example `fr-CA`), and translate the label values. Older glossaries remain valid. Missing optional labels use Chinese for zh language tags and English otherwise.

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . language --init glossary.json
```

Pass `--init -` to supply JSON on stdin. This saves `.understanding/language.json` in the target project. Identical initialization is repeatable. If another session chose different terms first, read the saved glossary and use its language for the draft. To deliberately add a language or override a glossary, pass `--init glossary.json --update`. The supplied default and complete glossaries for the supplied language tags take effect, and other languages stay available. Commit the glossary alongside the records.

Teams can edit the saved labels. The next write uses the new wording for the snapshot and the new entry. Earlier entries keep their original wording. To change the language of **new** records, add a complete glossary under `languages` and set `default` to its tag. Keep glossaries still used by older records.

Include the selected language tag in the change payload. For a legacy record, `find` returns `language: null`. Read the existing prose to identify its language. If needed, add its glossary under `languages`, keeping the project default. The original Chinese terms are built in for `zh`. The first substantive update saves the tag and adds hidden section markers while preserving historical entries. Keep those markers when manually editing Markdown.

## Run a check

From the project root, run the same shell command you would use to verify the scenario.

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . run --scenario "First gateway timeout" --cmd "python -m unittest tests.test_retry -v" --files src/order.py src/retry.py
```

The shell runs in the target project. Its combined stdout and stderr are captured. The JSON result gives the `run_id`, `status`, child `exit_code`, `revision` and output excerpt. The default timeout is 300 seconds. Override it with `--timeout SECONDS`. A timeout records a failure with code 124 and a timeout message. A captured failure still returns CLI exit code 0. Inspect the JSON status when using the wrapper in CI.

The revision is sampled before execution. It includes the Git HEAD prefix and `+dirty` for workspace changes. An unborn HEAD is labeled `git unborn`. Supply relevant files to include a digest over sorted paths and their CRLF-normalized contents. Outside Git, `run` requires `--files`. The command and captured output redact assignments to token, secret, password and API-key names. The excerpt retains the first and last 1,000 characters of longer output and gives the omitted character count.

For observed or failed evidence, pass exactly the same set of paths to `run --files` and the change's `files` array. If a listed file changes after the check, run it again before recording. A commit between the two commands is fine when the file digest still matches. If the check tracks the project glossary itself, initialize that file before running the check.

In Git projects, `run` and `record` may return `unlisted_changed_files`, a sorted list of up to 20 other changed paths. A rename uses its destination. The optional sibling field `more` counts additional paths. These hints appear only in the command response. If a suggested file belongs to the feature, include it and repeat the check.

The ignored local directory `.understanding/.runs/` stores the timestamp, duration, command, revision, exit code, excerpt and SHA-256 digest for each run. The run ID is the first 12 hex digits of its digest. The agent can write to this directory. This mechanism guards against accidental misreporting. Someone who controls the workspace can deliberately fabricate a receipt.

## Find and write

```shell
python .agents/skills/understanding-layer/scripts/feature_record.py --root . find "payment"
python .agents/skills/understanding-layer/scripts/feature_record.py --root . find "payment" --file src/retry.py
python .agents/skills/understanding-layer/scripts/feature_record.py --root . record --input change.json
```

Omit `--input` to supply JSON on stdin. Use `record --example` for a minimal new-feature payload and replace its placeholder run ID with the ID from your check. The example below illustrates the `reported` status and can be written to a fresh project.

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
  "files": ["src/order.py", "src/retry.py"],
  "behavior": [
    {"scenario": "First timeout", "before": "The payment attempt ended.", "after": "The order enters the retry queue.", "evidence": "Manual gateway check"}
  ],
  "assumptions": [
    {"text": "The gateway deduplicates retry requests.", "risk": "A second charge could be issued.", "status": "open"}
  ],
  "evidence": [
    {
      "status": "reported",
      "scenario": "Manual gateway check",
      "result": "A tester reported one queued retry.",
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
- `files` accepts project-relative POSIX file paths, including deleted files. Absolute paths and `..` components are invalid. With files, the script computes the change revision and stores each supplied file's hash (or `deleted`). Previous files stay tracked. Existing calls can still supply a top-level `revision` without files.
- `find --file` matches a tracked path, intersecting any name query. Each hit lists files whose contents or presence changed under `stale`. A legacy record without file hashes returns an empty list. An empty list only covers tracked paths.
- Each `behavior` row has `scenario`, `before` and `after`. Its optional `evidence` names an evidence scenario from the same change. The comparison shows the associated evidence status. When multiple checks share the scenario it shows each distinct status. Describe the source for the earlier behavior if only the new version was run.
- Each assumption needs `text` and `risk`. Reuse the same text to update its risk or status. The snapshot lists the latest `open` (default) and `needs_fix` items. An `accepted` decision stays in history and leaves the outstanding list.

## Evidence

| Status | What to supply | What it establishes |
| --- | --- | --- |
| `observed` | The run's exact `scenario` and `run` ID, plus optional `result` | The command exited 0. Check its assertions before claiming acceptance. |
| `failed` | The same fields as `observed` | The command failed or timed out. Explain the failing observation. |
| `reported` | A `scenario` and an output excerpt or `ref`, optionally a `result` | A person or CI reported the result. External reports alone cannot establish acceptance. |
| `inferred` | A `scenario` and a `result` | Code inspection supports the conclusion. |
| `unverified` | A `scenario` and a `result` | The stated scenario still needs verification. |

To use the run above, set an evidence item's status to the returned status, its scenario to `First gateway timeout`, and its `run` to the returned ID. Link any behavior row to that scenario. The writer verifies the receipt digest, ID, scenario and exit status, then fills in the method, tested revision and output. A report reference must be an HTTPS URL or an existing file inside the project. Preserve literal commands and original observations.

## Receipts and retries

Successful writes return `path`, the change anchor in `detail`, the new `version` and a `status`. Repeating the same change ID and facts returns `unchanged` without duplicating the entry.

Exit code 3 indicates a conflict. Reread the record, preserve the other session's changes and merge the current behavior before retrying. Correct an already recorded fact with a new change ID. Exit code 2 reports input or filesystem errors. Link the change as saved only after a successful write.
