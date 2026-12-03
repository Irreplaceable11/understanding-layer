"""Capture a shell check and bind its evidence to a content-addressed receipt."""

from datetime import datetime, timezone
import json
import math
import os
import re
import signal
import subprocess
import tempfile
import time

from records import digest, plain


SECRET = re.compile(
    r"""((?:token|secret|password|api[_-]?key)["']?[ \t]*[=:][ \t]*)"""
    r"""(?:"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|[^\s,;&}\]]+)""", re.I)


def redact(text):
    return SECRET.sub(r"\1[REDACTED]", text)


def excerpt(output):
    output = redact(output)
    if len(output) <= 2000:
        return output
    return f"{output[:1000]}\n[… 省略 {len(output) - 2000} 字符 …]\n{output[-1000:]}"


def run_digest(facts):
    return digest(json.dumps(facts, sort_keys=True, ensure_ascii=False).encode("utf-8"))


def capture(root, scenario, cmd, timeout, revision):
    scenario = plain(scenario, "scenario", single_line=True)
    if not cmd.strip() or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Supply a nonempty --cmd and a positive --timeout in seconds")
    started_at = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    timed_out = False
    with tempfile.TemporaryFile() as log:
        with subprocess.Popen(cmd, shell=True, cwd=root, stdin=subprocess.DEVNULL,
                              stdout=log, stderr=subprocess.STDOUT,
                              start_new_session=os.name != "nt") as process:
            try:
                code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                                   capture_output=True)
                    process.kill()
                else:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                code = 124
        duration = round((time.monotonic() - start) * 1000)
        log.seek(0)
        output = log.read().decode("utf-8", errors="replace").replace("\r\n", "\n")
    if timed_out:
        output += f"\n[超时 / timeout: {timeout:g}s]"
    facts = {"scenario": scenario, "cmd": redact(cmd), "exit_code": code, "output": excerpt(output),
             "revision": revision, "started_at": started_at, "duration_ms": duration}
    return {**facts, "digest": run_digest(facts)}


def evidence_from_run(item, receipt, revision):
    if not isinstance(receipt, dict):
        raise ValueError("Invalid run receipt")
    facts = {key: value for key, value in receipt.items() if key != "digest"}
    checksum = run_digest(facts)
    if checksum != receipt.get("digest") or checksum[:12] != item["run"]:
        raise ValueError("Run digest or run ID does not match the stored evidence")
    if (facts.keys() != {"cmd", "scenario", "exit_code", "output", "revision", "started_at", "duration_ms"}
            or type(facts["exit_code"]) is not int
            or not all(isinstance(facts[k], str) for k in ("cmd", "scenario", "output", "revision"))):
        raise ValueError("Invalid fields in the run receipt")
    if facts["scenario"] != item["scenario"]:
        raise ValueError("Evidence scenario differs from the run scenario")
    status = "observed" if facts["exit_code"] == 0 else "failed"
    if item["status"] != status:
        raise ValueError("Evidence status differs from the run exit code")
    tested = re.search(r"(?:^| )(files sha256:[0-9a-f]{12})\Z", facts["revision"])
    if not tested:
        raise ValueError("run 时需要用与 record 相同的 --files")
    if not revision.endswith(tested[1]):
        raise ValueError("run 之后文件又变了，或 run 与 record 使用的 files 不同，请重新执行 run")
    return {**item, "method": facts["cmd"], "revision": facts["revision"], "output": facts["output"]}
