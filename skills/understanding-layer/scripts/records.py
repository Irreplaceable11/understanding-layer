"""Validate change facts and render the human-readable feature record."""

import hashlib
import json
import re
from datetime import date
from pathlib import Path, PureWindowsPath
from string import Template
from urllib.parse import urlsplit


PREFIX = "<!-- understanding-layer:"
HISTORY = PREFIX + "history -->"
LEGACY_HEAD = PREFIX + "v1 "
HEAD = PREFIX + "v2 "
GOAL_START = PREFIX + "goal -->"
GOAL_END = PREFIX + "end-goal -->"
ID_PATTERN = r"[a-z0-9]+(?:-[a-z0-9]+)*"
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "feature.md"
STATES = ("observed", "failed", "reported", "inferred", "unverified")
EXTRA_LABELS = {
    "zh": {"reported": "转述 · 脚本未执行", "behavior": "行为变化", "scenario": "场景",
           "before": "之前", "after": "现在", "evidence_status": "证据状态", "unlinked": "未关联",
           "assumptions": "假设与风险", "risks": "未决风险", "open": "未决",
           "accepted": "已接受", "needs_fix": "需修复"},
    "en": {"reported": "Reported · not executed by the script", "behavior": "Behavior changes",
           "scenario": "Scenario", "before": "Before", "after": "After", "evidence_status": "Evidence status",
           "unlinked": "Unlinked", "assumptions": "Assumptions and risks", "risks": "Outstanding risks",
           "open": "Open", "accepted": "Accepted", "needs_fix": "Needs fix"},
}
LEGACY_LABELS = {
    "goal": "验收目标", "current": "现在怎么跑", "history": "变更历史",
    "change_revision": "关联代码版本", "previous_goal": "当时的验收目标",
    "change_behavior": "这次变更后的行为", "evidence": "验证依据", "details": "修法与取舍",
    "method": "方法", "revision": "被测版本", "ref": "依据", "output": "运行输出摘录",
    "observed": "已实测",
    "failed": "验证失败",
    "inferred": "代码推断",
    "unverified": "未验证",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identifier(value, field):
    if (not isinstance(value, str) or len(value) > 80
            or not re.fullmatch(ID_PATTERN, value)
            or re.fullmatch(r"con|prn|aux|nul|(?:com|lpt)[1-9]", value)):
        raise ValueError(f"{field} must be a filename-safe lowercase ASCII ID (up to 80 characters)")
    return value


def plain(value, field, single_line=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} requires nonempty text")
    value = value.strip().replace("\r\n", "\n")
    if (PREFIX in value or '<a id="change-' in value or "\x00" in value
            or "\r" in value or (single_line and "\n" in value)):
        raise ValueError(f"{field} contains a reserved marker or an unsupported line break or control character")
    return value


def only_keys(obj, keys, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} must be a JSON object")
    unexpected = set(obj) - set(keys.split())
    if unexpected:
        raise ValueError(f"Unknown fields in {where}: {', '.join(sorted(unexpected))}")


def labels(values, field):
    if not isinstance(values, list):
        raise ValueError(f"{field} must be an array of strings")
    return list(dict.fromkeys(plain(v, field, single_line=True) for v in values))


def file_name(value):
    value = plain(value, "files", single_line=True)
    if ("\\" in value or PureWindowsPath(value).drive or value.startswith("/")
            or ".." in value.split("/") or Path(value) == Path(".")):
        raise ValueError(f"Use a project-relative POSIX file path without '..': {value}")
    return Path(value).as_posix()


def validate_languages(config):
    only_keys(config, "default languages", "language.json")
    default = plain(config.get("default"), "default", single_line=True)
    languages = config.get("languages")
    if not isinstance(languages, dict) or default not in languages:
        raise ValueError("language.json needs a complete glossary for the default language")
    for key, terms in languages.items():
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", key):
            raise ValueError("Use a language tag such as fr, pt-BR or zh-Hant")
        if (not isinstance(terms, dict) or not LEGACY_LABELS.keys() <= terms.keys()
                or terms.keys() - LEGACY_LABELS.keys() - EXTRA_LABELS["en"].keys()):
            raise ValueError(f"The glossary for {key} must define these labels: {', '.join(LEGACY_LABELS)}")
        for field, value in terms.items():
            terms[field] = plain(value, field, single_line=True)
    return {"default": default, "languages": languages}


def validate_ref(value, root):
    if value.startswith("https://") and urlsplit(value).hostname:
        return
    path = (root / value).resolve()
    if (PureWindowsPath(value).drive or Path(value).is_absolute()
            or not path.is_relative_to(root) or not path.is_file()):
        raise ValueError(f"ref requires an HTTPS URL or an existing file inside the project: {value}")


def validate_evidence(item):
    only_keys(item, "scenario status result method revision output ref run", "evidence[]")
    checked = {k: plain(v, k, single_line=(k != "output")) for k, v in item.items()}
    for field in ("status", "scenario"):
        if field not in checked:
            raise ValueError(f"Evidence is missing {field}")
    state = checked["status"]
    if state not in STATES:
        raise ValueError(f"Unknown evidence status: {state}")
    if state in ("observed", "failed"):
        only_keys(checked, "scenario status result run", "run evidence")
        if not re.fullmatch(r"[a-f0-9]{12}", checked.get("run", "")):
            raise ValueError("Supply the run ID returned by run")
    elif "run" in checked:
        raise ValueError("Only observed and failed evidence reference runs")
    elif state == "reported" and not ({"ref", "output"} & checked.keys()):
        raise ValueError("Reported evidence requires ref or output")
    elif state in ("inferred", "unverified") and "result" not in checked:
        raise ValueError("Evidence is missing result")
    return checked


def objects(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} requires an array of objects")
    return value


def check_assumptions(items):
    checked = []
    for item in objects(items, "assumptions"):
        only_keys(item, "text risk status", "assumptions[]")
        state = item.get("status", "open")
        if state not in ("open", "accepted", "needs_fix"):
            raise ValueError("Unknown assumption status")
        checked.append({"text": plain(item.get("text"), "text", single_line=True),
                        "risk": plain(item.get("risk"), "risk"), "status": state})
    return checked


def validate_change(data):
    only_keys(data, "feature_id change_id expected_version language name goal current summary reason "
              "aliases issues evidence details date revision files behavior assumptions", "record")
    clean = {k: identifier(data.get(k), k) for k in ("feature_id", "change_id")}
    version = data.get("expected_version")
    if not isinstance(version, str) or not re.fullmatch(r"new|[0-9a-f]{64}", version):
        raise ValueError("Use the version from find for expected_version, or new for a new record")
    clean["expected_version"] = version
    if "language" in data:
        clean["language"] = plain(data["language"], "language", single_line=True)
    for key in ("current", "summary", "reason"):
        clean[key] = plain(data.get(key), key, single_line=(key == "summary"))
    for key in ("name", "goal", "details", "revision"):
        if key in data:
            clean[key] = plain(data[key], key, single_line=(key in ("name", "revision")))
    for key in ("aliases", "issues"):
        clean[key] = labels(data.get(key, []), key)
    if "files" in data:
        clean["files"] = sorted({file_name(v) for v in labels(data["files"], "files")})
    if not isinstance(data.get("evidence"), list) or not data["evidence"]:
        raise ValueError("Include evidence or an unverified result for at least one scenario")
    clean["evidence"] = [validate_evidence(item) for item in data["evidence"]]
    if "behavior" in data:
        scenarios = {item["scenario"] for item in clean["evidence"]}
        clean["behavior"] = []
        for item in objects(data["behavior"], "behavior"):
            only_keys(item, "scenario before after evidence", "behavior[]")
            row = {k: plain(item.get(k), k, single_line=(k == "scenario")) for k in ("scenario", "before", "after")}
            if "evidence" in item:
                row["evidence"] = plain(item["evidence"], "evidence", single_line=True)
                if row["evidence"] not in scenarios:
                    raise ValueError("behavior.evidence must match a scenario in this change's evidence")
            clean["behavior"].append(row)
    if "assumptions" in data:
        clean["assumptions"] = check_assumptions(data["assumptions"])
    if "date" in data:
        day = plain(data["date"], "date")
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("Use YYYY-MM-DD for date")
        clean["date"] = date.fromisoformat(day).isoformat()
    return clean


def fingerprint(change):
    # Language selects the presentation. Old receipts hashed only the change facts.
    facts = {k: v for k, v in change.items() if k not in ("expected_version", "language")}
    return digest(json.dumps(facts, sort_keys=True, ensure_ascii=False).encode())


def metadata(line, feature_id):
    legacy = line.startswith(LEGACY_HEAD)
    prefix = LEGACY_HEAD if legacy else HEAD
    if not line.startswith(prefix) or not line.endswith(" -->"):
        raise ValueError(f"Unrecognized record header for {feature_id}")
    meta = json.loads(line[len(prefix):-4])
    fields = "id name aliases issues"
    only_keys(meta, fields if legacy else fields + " language files assumptions", "record header")
    meta["language"] = None if legacy else plain(meta.get("language"), "language", single_line=True)
    if meta.get("id") != feature_id:
        raise ValueError(f"Record ID does not match filename: {feature_id}")
    plain(meta.get("name"), "name", single_line=True)
    for key in ("aliases", "issues"):
        labels(meta.get(key), key)
    if "assumptions" in meta:
        meta["assumptions"] = check_assumptions(meta["assumptions"])
    if "files" in meta:
        if not isinstance(meta["files"], dict):
            raise ValueError("Expected a mapping of tracked files to hashes in the record header")
        for name, checksum in meta["files"].items():
            if (file_name(name) != name or not isinstance(checksum, str)
                    or not re.fullmatch(r"deleted|[a-f0-9]{64}", checksum)):
                raise ValueError(f"Invalid tracked file or hash in the record header: {name}")
    return meta


def read_sections(document):
    top, separator, history = document.partition("\n" + HISTORY + "\n")
    if not separator or document.count(HISTORY) != 1:
        raise ValueError("Restore the missing or duplicated history marker before updating")
    if document.startswith(LEGACY_HEAD):
        start, end = "\n## 验收目标\n", "\n## 现在怎么跑\n"
    else:
        start, end = f"\n{GOAL_START}\n", f"\n{GOAL_END}\n"
    if top.count(start) != 1 or top.count(end) != 1 or top.index(start) >= top.index(end):
        raise ValueError("Restore the missing, duplicated or misplaced goal boundaries before updating")
    goal = top.split(start, 1)[1].split(end, 1)[0].strip()
    return goal, history.strip()


def evidence_lines(item, terms):
    heading = f"- **{terms[item['status']]} · {item['scenario']}**"
    lines = [(heading + " " + item.get("result", "")).rstrip()]
    if "run" in item:
        lines.append(f"  - run `{item['run']}`")
        # A command may print a copy of the Markdown record itself.
        item = item.copy()
        for key in ("method", "output"):
            item[key] = item[key].replace(PREFIX, "&lt;!-- understanding-layer:").replace('<a id="change-', '&lt;a id="change-')
    for key in ("method", "revision", "ref"):
        if key in item:
            lines.append(f"  - **{terms[key]}** {item[key]}")
    if "output" in item:
        lines.append(f"  - {terms['output']}")
        lines.append("")
        lines.extend("        " + line if line else "" for line in item["output"].splitlines())
        lines.append("")
    return lines


def table_row(cells):
    cells = [cell.replace("\\", "\\\\").replace("|", "\\|").replace("\n", "<br>") for cell in cells]
    return "| " + " | ".join(cells) + " |"


def behavior_table(change, terms):
    lines = [f"**{terms['behavior']}**", "",
             table_row(terms[k] for k in ("scenario", "before", "after", "evidence_status")),
             "| --- | --- | --- | --- |"]
    for row in change["behavior"]:
        states = dict.fromkeys(terms[e["status"]] for e in change["evidence"] if e["scenario"] == row.get("evidence"))
        lines.append(table_row([row["scenario"], row["before"], row["after"],
                                " / ".join(states) or terms["unlinked"]]))
    return lines + [""]


def risk_line(item, terms):
    risk = item["risk"].replace("\n", "\n  ")
    return f"- **[{terms[item['status']]}]** {item['text']} — {risk}"


def render(change, previous, old_text, language, terms, fact_hash, file_hashes):
    defaults = EXTRA_LABELS["zh" if language.lower().split("-")[0] == "zh" else "en"]
    terms = {**defaults, **terms}
    previous_goal, history = read_sections(old_text) if old_text else ("", "")
    name = change.get("name", previous.get("name"))
    goal = change.get("goal", previous_goal)
    if not name or not goal:
        raise ValueError("A new record requires name and goal")
    meta = {"id": change["feature_id"], "name": name, "language": language}
    if file_hashes:
        meta["files"] = file_hashes
    for key in ("aliases", "issues"):
        meta[key] = list(dict.fromkeys(previous.get(key, []) + change[key]))
    if previous.get("name") and previous["name"] != name and previous["name"] not in meta["aliases"]:
        meta["aliases"].append(previous["name"])
    latest = {item["text"]: item for item in previous.get("assumptions", [])}
    latest.update((item["text"], item) for item in change.get("assumptions", []))
    if latest:
        meta["assumptions"] = list(latest.values())
    current = change["current"]
    outstanding = [risk_line(item, terms) for item in latest.values() if item["status"] in ("open", "needs_fix")]
    if outstanding:
        current += f"\n\n## {terms['risks']}\n\n" + "\n".join(outstanding)
    safe_meta = json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    cid = change["change_id"]
    entry = [f'<a id="change-{cid}"></a>', f"{PREFIX}change {cid} {fact_hash} -->",
             f"### {change.get('date', date.today().isoformat())} · {change['summary']}",
             "", change["reason"], ""]
    if "revision" in change:
        entry.extend([f"**{terms['change_revision']}** {change['revision']}", ""])
    if goal != previous_goal:
        entry.extend([f"**{terms['previous_goal']}**", "", goal, ""])
    entry.extend([f"**{terms['change_behavior']}**", "", change["current"], ""])
    if change.get("behavior"):
        entry.extend(behavior_table(change, terms))
    if change.get("assumptions"):
        entry.extend([f"**{terms['assumptions']}**", ""])
        entry.extend(risk_line(item, terms) for item in change["assumptions"])
        entry.append("")
    entry.extend([f"**{terms['evidence']}**", ""])
    for item in change["evidence"]:
        entry.extend(evidence_lines(item, terms))
    if "details" in change:
        entry.extend(["", f"**{terms['details']}**", "", change["details"]])
    if history:
        entry.extend(["", history])
    template = Template(TEMPLATE.read_text(encoding="utf-8"))
    result = template.substitute(metadata=HEAD + safe_meta + " -->", name=name, goal=goal,
                                 current=current, history="\n".join(entry).rstrip(),
                                 goal_label=terms["goal"], current_label=terms["current"],
                                 history_label=terms["history"])
    read_sections(result)
    return result.rstrip() + "\n"
