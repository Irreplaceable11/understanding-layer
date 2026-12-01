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
HEAD = PREFIX + "v1 "
ID_PATTERN = r"[a-z0-9]+(?:-[a-z0-9]+)*"
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "feature.md"
STATES = {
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
        raise ValueError(f"{field} 需使用可作文件名的小写字母、数字和连字符（最多 80 字符）")
    return value


def plain(value, field, single_line=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} 需要非空文本")
    value = value.strip().replace("\r\n", "\n")
    if (PREFIX in value or '<a id="change-' in value or "\x00" in value
            or "\r" in value or (single_line and "\n" in value)):
        raise ValueError(f"{field} 含有不支持的换行、控制字符或记录标记")
    return value


def only_keys(obj, keys, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} 需要 JSON 对象")
    unexpected = set(obj) - set(keys.split())
    if unexpected:
        raise ValueError(f"{where} 有未知字段：{', '.join(sorted(unexpected))}")


def labels(values, field):
    if not isinstance(values, list):
        raise ValueError(f"{field} 需要文本数组")
    return list(dict.fromkeys(plain(v, field, single_line=True) for v in values))


def validate_ref(value, root):
    if value.startswith("https://") and urlsplit(value).hostname:
        return
    path = (root / value).resolve()
    if (PureWindowsPath(value).drive or Path(value).is_absolute()
            or not path.is_relative_to(root) or not path.is_file()):
        raise ValueError(f"ref 需要 HTTPS 链接或项目内已存在的文件：{value}")


def validate_evidence(item):
    only_keys(item, "scenario status result method revision output ref", "evidence[]")
    checked = {k: plain(v, k, single_line=(k != "output")) for k, v in item.items()}
    for field in ("status", "scenario", "result"):
        if field not in checked:
            raise ValueError(f"evidence 缺少 {field}")
    state = checked["status"]
    if state not in STATES:
        raise ValueError(f"不支持的证据状态：{state}")
    if state in ("observed", "failed"):
        if not {"method", "revision"} <= checked.keys() or not ({"ref", "output"} & checked.keys()):
            raise ValueError("实测和失败记录需要 method、revision，以及真实输出 output 或报告 ref")
    return checked


def validate_change(data):
    only_keys(data, "feature_id change_id expected_version name goal current summary reason "
              "aliases issues evidence details date revision", "record")
    clean = {k: identifier(data.get(k), k) for k in ("feature_id", "change_id")}
    version = data.get("expected_version")
    if not isinstance(version, str) or not re.fullmatch(r"new|[0-9a-f]{64}", version):
        raise ValueError("expected_version 使用 find 返回的 version；首次建档填 new")
    clean["expected_version"] = version
    for key in ("current", "summary", "reason"):
        clean[key] = plain(data.get(key), key, single_line=(key == "summary"))
    for key in ("name", "goal", "details", "revision"):
        if key in data:
            clean[key] = plain(data[key], key, single_line=(key in ("name", "revision")))
    for key in ("aliases", "issues"):
        clean[key] = labels(data.get(key, []), key)
    if not isinstance(data.get("evidence"), list) or not data["evidence"]:
        raise ValueError("至少描述一个场景的证据或未验证原因")
    clean["evidence"] = [validate_evidence(item) for item in data["evidence"]]
    if "date" in data:
        day = plain(data["date"], "date")
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("date 使用 YYYY-MM-DD")
        clean["date"] = date.fromisoformat(day).isoformat()
    return clean


def fingerprint(change):
    facts = {k: v for k, v in change.items() if k != "expected_version"}
    return digest(json.dumps(facts, sort_keys=True, ensure_ascii=False).encode())


def metadata(line, feature_id):
    if not line.startswith(HEAD) or not line.endswith(" -->"):
        raise ValueError(f"{feature_id} 的记录头无法识别")
    meta = json.loads(line[len(HEAD):-4])
    only_keys(meta, "id name aliases issues", "功能记录头")
    if meta.get("id") != feature_id:
        raise ValueError(f"{feature_id} 的文件名与记录 ID 不符")
    plain(meta.get("name"), "name", single_line=True)
    for key in ("aliases", "issues"):
        labels(meta.get(key), key)
    return meta


def read_sections(document):
    top, separator, history = document.partition("\n" + HISTORY + "\n")
    if not separator or document.count(HISTORY) != 1:
        raise ValueError("记录的历史标记缺失或重复，请恢复标记后重新读取")
    # The goal can be edited directly in Markdown and persists across later writes.
    goal_marker = "\n## 验收目标\n"
    current_marker = "\n## 现在怎么跑\n"
    if top.count(goal_marker) != 1 or top.count(current_marker) != 1:
        raise ValueError("记录的目标或当前行为标题缺失或重复")
    goal = top.split(goal_marker, 1)[1].split(current_marker, 1)[0].strip()
    return goal, history.strip()


def evidence_lines(item):
    lines = [f"- **{STATES[item['status']]} · {item['scenario']}**　{item['result']}"]
    for key, label in (("method", "方法"), ("revision", "被测版本"), ("ref", "依据")):
        if key in item:
            lines.append(f"  - {label}：{item[key]}")
    if "output" in item:
        lines.append("  - 运行输出摘录")
        lines.append("")
        lines.extend("        " + line for line in item["output"].splitlines())
        lines.append("")
    return lines


def render(change, previous, old_text):
    previous_goal, history = read_sections(old_text) if old_text else ("", "")
    name = change.get("name", previous.get("name"))
    goal = change.get("goal", previous_goal)
    if not name or not goal:
        raise ValueError("首次建档需要功能 name 和验收 goal")
    meta = {"id": change["feature_id"], "name": name}
    for key in ("aliases", "issues"):
        meta[key] = list(dict.fromkeys(previous.get(key, []) + change[key]))
    if previous.get("name") and previous["name"] != name and previous["name"] not in meta["aliases"]:
        meta["aliases"].append(previous["name"])
    safe_meta = json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    cid = change["change_id"]
    entry = [f'<a id="change-{cid}"></a>', f"{PREFIX}change {cid} {fingerprint(change)} -->",
             f"### {change.get('date', date.today().isoformat())} · {change['summary']}",
             "", change["reason"], ""]
    if "revision" in change:
        entry.extend(["**关联代码版本**　" + change["revision"], ""])
    if goal != previous_goal:
        entry.extend(["**当时的验收目标**", "", goal, ""])
    entry.extend(["**这次变更后的行为**", "", change["current"], "", "**验证依据**", ""])
    for item in change["evidence"]:
        entry.extend(evidence_lines(item))
    if "details" in change:
        entry.extend(["", "**修法与取舍**", "", change["details"]])
    if history:
        entry.extend(["", history])
    template = Template(TEMPLATE.read_text(encoding="utf-8"))
    result = template.substitute(metadata=HEAD + safe_meta + " -->", name=name, goal=goal,
                                 current=change["current"], history="\n".join(entry).rstrip())
    read_sections(result)  # A heading inside a supplied snapshot must not break the next update.
    return result.rstrip() + "\n"
