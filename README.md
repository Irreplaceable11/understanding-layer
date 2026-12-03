# Understanding Layer

English · [简体中文](README.zh-CN.md)

Understanding Layer is a Codex skill for teams that want to know what changed, what was verified and why a feature works the way it does. Each project keeps one Markdown file per feature. The bundled scripts use the Python 3.9+ standard library.

## Install in Codex

Send this in a Codex chat to install the skill for your projects.

```text
$skill-installer Install https://github.com/Irreplaceable11/understanding-layer/tree/main/skills/understanding-layer
```

In a project, try `$understanding-layer Which features have been recorded here?` A project with no records returns an empty list. Codex can also select the skill when a task matches its description. If the skill list has not refreshed after installation, restart Codex. [Codex skills guide](https://developers.openai.com/codex/skills/)

### Install from a local checkout

For one project, copy the entire [understanding-layer](skills/understanding-layer/) folder into that project's `.agents/skills/`. It contains the skill instructions, scripts, templates and record protocol.

From this repository, `python install.py --user` installs the local copy into `~/.agents/skills/understanding-layer/`. If your team wants a reminder to record feature changes, `python install.py "path/to/project"` installs the skill and appends the convention to the project's `AGENTS.md`. Add `--host claude` to use the project installer with Claude Code.

## Try a feature across sessions

1. Ask Codex to export the orders matching the current filters. The handoff identifies the scenarios it checked and links the feature record.
2. In another chat, report that only the current page was exported. Codex can recover the original goal and add the fix, reason and evidence to the same file.
3. Later, ask “How does order export work now, and why did we change pagination?” or invoke `$understanding-layer` explicitly.

Open `.understanding/features/` to see current behavior, outstanding risks and changes, newest first. Use the same files for `run` and `record`, and repeat the check if any of them change. Both commands flag other changed Git paths for review. Records label external reports, code inference and unverified scenarios separately. See the [history of this feature](.understanding/features/feature-history.md) for an example in Chinese.

## Chat and record languages

Codex replies in the developer's language and writes shared records in the project's documentation language. A Korean-speaking contributor to a French project can discuss a fix in Korean while the record uses French headings, prose and evidence labels. Commands, errors and output keep their original text.

On the first write, Codex follows the project's documentation language or uses the conversation language when the project gives no guidance. The first Chinese or English record automatically saves its glossary in `.understanding/language.json`. Commit this file with the records. Use `language --init` to supply another language and add `--update` to customize an existing glossary.

Existing records keep their language. On the next update to a record made with the original Chinese template, Codex uses the language of its prose for the current headings and the new entry. Earlier entries keep their original wording and links.

## Development

Run the suite directly with `python -m unittest discover -s tests -v`. To save evidence for a change to the test file, use the wrapper below and check the returned status. `record --example` prints a starting payload.

```shell
python skills/understanding-layer/scripts/feature_record.py --root . run --scenario "Full suite" --cmd "python -m unittest discover -s tests -v" --files tests/test_delivery.py
```

The tests install the skill in temporary projects and exercise cross-session history, evidence, retries, concurrent updates and project glossaries. See the [record protocol](skills/understanding-layer/references/record.md) for the write format and the [design notes](docs/design.md) for the original product design (in Chinese).
