"""Exercise the installed skill from fresh processes and isolated project directories."""

from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[1]


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "开发 项目"
        self.project.mkdir()
        self.rules = self.project / "AGENTS.md"
        self.previous_rules = "已有团队约定\r\n".encode("utf-8-sig")
        self.rules.write_bytes(self.previous_rules)
        self.install()
        self.skill = self.project / ".agents/skills/understanding-layer"
        self.cli = self.skill / "scripts/feature_record.py"
        self.initial = {
            "feature_id": "order-export", "change_id": "export-v1",
            "expected_version": "new", "name": "订单导出", "aliases": ["下载订单"],
            "issues": ["EXP-27"], "goal": "运营可以导出订单编号。",
            "summary": "增加订单导出", "current": "可以导出当前页。",
            "reason": "运营需要下载订单列表。",
            "evidence": [{"status": "unverified", "scenario": "跨页",
                          "result": "尚未运行跨页用例。"}],
        }

    def execute(self, *args, payload=None, code=0, cwd=None):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", *(str(x) for x in args)],
            input=json.dumps(payload, ensure_ascii=False) if payload is not None else None,
            text=True, encoding="utf-8", capture_output=True, cwd=cwd or self.project,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout.strip() if code == 0 else result.stderr

    def install(self, code=0):
        return self.execute(REPO / "install.py", self.project, code=code)

    def write(self, payload, code=0):
        value = self.execute(self.cli, "record", payload=payload, code=code)
        return json.loads(value) if code == 0 else value

    def read(self, query):
        return json.loads(self.execute(self.cli, "find", query))

    def run_probe(self, scenario, filename, *options):
        cmd = f'"{sys.executable}" -X utf8 "{filename}"'
        return json.loads(self.execute(self.cli, "--root", self.project, "run", "--scenario", scenario,
                                       "--cmd", cmd, "--files", filename, *options, cwd=self.project.parent))

    def git(self, *args, cwd=None):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
                       cwd=cwd or self.project, capture_output=True, check=True)

    def test_install_safe_to_repeat(self):
        first = self.rules.read_bytes()
        self.assertTrue((self.skill / "references/summary.md").is_file())
        self.install()
        self.assertEqual(first, self.rules.read_bytes())
        self.assertTrue(first.startswith(self.previous_rules))
        skill_text = self.skill / "SKILL.md"
        skill_text.write_text("local adaptation", encoding="utf-8")
        self.install(code=2)
        self.assertEqual(skill_text.read_text(), "local adaptation")
        self.assertEqual(self.rules.read_bytes(), first)

    def test_personal_install_works_across_projects_without_global_rules(self):
        import install
        personal = self.project.parent / "personal"
        personal.mkdir()
        with patch.object(Path, "home", return_value=personal), patch.object(sys, "argv", ["install.py", "--user"]):
            self.assertEqual(install.main(), 0)
            self.assertEqual(install.main(), 0)
        cli = personal / ".agents/skills/understanding-layer/scripts/feature_record.py"
        self.assertTrue((cli.parents[1] / "references/summary.md").is_file())
        self.execute(cli, "--root", self.project, "record", payload=self.initial)
        other = self.project.parent / "other-repo"
        other.mkdir()
        self.assertEqual(self.execute(cli, "--root", other, "find"), "[]")
        self.assertEqual(json.loads(self.execute(cli, "--root", self.project, "find", "下载订单"))[0]["id"], "order-export")
        self.assertFalse((personal / "AGENTS.md").exists())
        self.assertFalse((personal / ".understanding").exists())

    def test_legacy_host_is_opt_in(self):
        self.assertFalse((self.project / ".claude").exists())
        self.execute(REPO / "install.py", self.project, "--host", "claude")
        legacy = self.project / ".claude/skills/understanding-layer/scripts/feature_record.py"
        self.assertTrue((self.project / "CLAUDE.md").is_file())
        self.write(self.initial)
        self.assertEqual(json.loads(self.execute(legacy, "find", "订单导出"))[0]["id"], "order-export")

    def test_find_is_read_only_and_discovers_root(self):
        folder = self.project / "src"
        folder.mkdir()
        self.assertEqual(self.execute(self.cli, "find", cwd=folder), "[]")
        self.assertFalse((self.project / ".understanding").exists())
        self.write(self.initial)
        hit = json.loads(self.execute(self.cli, "find", "ｅｘｐ-２７", cwd=folder))[0]
        self.assertEqual(hit["id"], "order-export")

    def test_three_sessions_with_real_observations(self):
        # Each step changes a real export routine and runs a probe before recording its evidence.
        module = self.project / "probe_export.py"
        cases = [
            ("return [r[0] for r in pages[0]]", "[1, 2]", "当前页"),
            ("return [r[0] for page in pages for r in page]", "[1, 2, 3]", "跨页"),
            ("return [i for page in pages for i, active in page if active]", "[1, 3]", "过滤归档"),
        ]
        payloads = [copy.deepcopy(self.initial),
                    {**self.initial, "change_id": "export-all-pages", "current": "导出所有页。",
                     "summary": "修复跨页遗漏", "reason": "第二页曾缺少编号 3。"},
                    {**self.initial, "change_id": "export-filter", "current": "跨页导出活跃订单。",
                     "summary": "修复归档过滤", "reason": "导出的列表应遵守当前筛选。"}]
        versions = []
        for idx, (body, expected, scenario) in enumerate(cases):
            module.write_text("def export(pages):\n    " + body
                              + "\nprint(export([[(1, True), (2, False)], [(3, True)]]))\n",
                              encoding="utf-8")
            run = self.run_probe(scenario, module.name)
            observed = run["output"].strip()
            self.assertEqual(observed, expected)
            self.assertEqual(run["status"], "observed")
            data = payloads[idx]
            if idx:
                data["expected_version"] = self.read("下载订单")[0]["version"]
            versions.append(run["revision"])
            data["files"] = [module.name]
            data["evidence"] = [{"status": "observed", "scenario": scenario,
                                 "result": f"导出编号 {observed}", "run": run["run_id"]}]
            receipt = self.write(data)
            self.assertEqual(receipt["status"], "created" if idx == 0 else "updated")
            self.assertIn("#change-" + data["change_id"], receipt["detail"])
        hit, = self.read("订单导出")
        path = self.project / hit["path"]
        record = path.read_text(encoding="utf-8")
        snapshot, history = record.split("<!-- understanding-layer:history -->")
        self.assertIn("跨页导出活跃订单。", snapshot)
        self.assertNotIn("可以导出当前页。", snapshot)
        self.assertEqual(record.count('<a id="change-'), 3)
        for version, change in zip(versions, payloads):
            self.assertIn(version, history)
            self.assertIn(change["reason"], history)
        self.assertLess(history.index("export-filter"), history.index("export-all-pages"))
        self.assertEqual(self.write(payloads[0])["status"], "unchanged")
        self.assertEqual(path.read_text(encoding="utf-8"), record)

    def test_rejects_stale_changes_without_losing_concurrent_work(self):
        receipt = self.write(self.initial)
        later = [{**self.initial, "expected_version": receipt["version"], "change_id": key,
                  "current": key} for key in ("fix-first", "fix-second")]
        def attempt(data):
            return subprocess.run([sys.executable, str(self.cli), "record"], cwd=self.project,
                                  input=json.dumps(data).encode(), capture_output=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, later))
        self.assertEqual(sorted(p.returncode for p in results), [0, 3])
        retry = later[next(i for i, p in enumerate(results) if p.returncode == 3)].copy()
        retry["expected_version"] = self.read("下载订单")[0]["version"]
        retry["current"] = "两项修复均生效。"
        self.write(retry)
        doc = (self.project / receipt["path"]).read_text(encoding="utf-8")
        self.assertEqual(doc.count('<a id="change-'), 3)
        self.assertIn('id="change-fix-first"', doc)
        self.assertIn('id="change-fix-second"', doc)

    def test_same_id_cannot_change_the_past(self):
        receipt = self.write(self.initial)
        self.write({**self.initial, "reason": "另一理由"}, code=3)
        self.assertEqual(self.read("EXP-27")[0]["version"], receipt["version"])

    def test_evidence_failures_are_explicit(self):
        evidence = {"status": "observed", "scenario": "跨页", "result": "结果符合预期"}
        self.write({**self.initial, "evidence": [evidence]}, code=2)
        missing = {**evidence, "status": "reported", "ref": "missing.txt"}
        self.write({**self.initial, "evidence": [missing]}, code=2)
        self.assertEqual(self.read(""), [])
        probe = self.project / "failed.py"
        probe.write_text("import sys\nprint('FAIL expected 3, got 2', file=sys.stderr)\nsys.exit(7)")
        run = self.run_probe("跨页", probe.name)
        self.assertEqual((run["status"], run["exit_code"]), ("failed", 7))
        failed = {**evidence, "run": run["run_id"], "status": "failed", "result": "缺少第二页订单。"}
        receipt = self.write({**self.initial, "files": [probe.name], "evidence": [failed]})
        doc = (self.project / receipt["path"]).read_text(encoding="utf-8")
        self.assertIn("验证失败", doc)
        self.assertIn("FAIL expected 3, got 2", doc)

    def test_rejects_path_escape_and_invalid_input(self):
        for key in ("../other", "C:/out", "con", "a/b"):
            self.write({**self.initial, "feature_id": key}, code=2)
        self.write({**self.initial, "evidnce": []}, code=2)
        self.assertFalse((self.project / ".understanding").exists())

    def test_file_input_goal_history_and_renaming(self):
        path = self.project / "change.json"
        path.write_text(json.dumps(self.initial, ensure_ascii=False), encoding="utf-8-sig")
        created = json.loads(self.execute(self.cli, "--root", self.project, "record", "--input", path))
        edit = {**self.initial, "change_id": "new-scope", "expected_version": created["version"],
                "name": "订单下载", "goal": "导出筛选后的订单。"}
        self.write(edit)
        hit, = self.read("订单导出")
        self.assertEqual(hit["name"], "订单下载")
        doc = (self.project / hit["path"]).read_text(encoding="utf-8")
        self.assertIn(edit["goal"], doc)
        self.assertIn(self.initial["goal"], doc)

    def test_project_glossary_survives_new_sessions_and_default_changes(self):
        french = {
            "goal": "Critères d’acceptation", "current": "Comportement actuel", "history": "Historique",
            "change_revision": "Révision du code", "previous_goal": "Objectif à cette date",
            "change_behavior": "Effet du changement", "evidence": "Vérification", "details": "Choix techniques",
            "method": "Méthode", "revision": "Version testée", "ref": "Rapport", "output": "Sortie",
            "observed": "Vérifié", "failed": "Échec", "inferred": "Déduit du code", "unverified": "Non vérifié",
        }
        config = {"default": "fr-CA", "languages": {"fr-CA": french}}
        self.assertEqual(self.execute(self.cli, "language"), "null")
        self.assertFalse((self.project / ".understanding").exists())
        self.assertEqual(json.loads(self.execute(self.cli, "language", "--init", "-", payload=config)), config)
        (self.project / "export.py").write_text("print('件数=2\\n\\nOK')", encoding="utf-8")
        run = self.run_probe("Export", "export.py")
        evidence = {"status": "observed", "scenario": "Export", "result": "Deux commandes.", "run": run["run_id"]}
        data = {**self.initial, "language": "fr-CA", "name": "Commandes", "goal": "Exporter les commandes.",
                "current": "Deux commandes.", "summary": "Ajout de l’export", "reason": "Demande du client.",
                "aliases": [], "files": ["export.py"], "evidence": [evidence]}
        created = self.write(data)
        self.write({**data, "language": "en"}, code=3)
        path = self.project / created["path"]
        doc = path.read_text(encoding="utf-8")
        self.assertEqual(self.read("Commandes")[0]["language"], "fr-CA")
        for value in ("## Critères d’acceptation", "**Vérifié · Export**", "件数=2\n\n        OK", "## Historique"):
            self.assertIn(value, doc)
        self.assertNotIn("验收目标", doc)

        # Simulate a team renaming a heading, editing its goal, then changing the project default.
        doc = doc.replace("## Critères d’acceptation", "## Conditions").replace(
            "Exporter les commandes.", "Exporter les commandes payées.", 1)
        path.write_text(doc, encoding="utf-8")
        history = doc.split("<!-- understanding-layer:history -->", 1)[1].strip()
        english = json.loads((self.skill / "assets/language.json").read_text(encoding="utf-8"))
        english["languages"]["fr-CA"] = {**french, "current": "Fonctionnement actuel"}
        (self.project / ".understanding/language.json").write_text(
            json.dumps(english, ensure_ascii=False), encoding="utf-8")
        self.execute(self.cli, "language", "--init", "-", payload=config, code=3)
        self.assertEqual(json.loads(self.execute(self.cli, "language")), english)

        edit = {**data, "expected_version": self.read("Commandes")[0]["version"], "change_id": "paid-only"}
        del edit["goal"]
        self.write(edit)
        updated = path.read_text(encoding="utf-8")
        self.assertIn("## Fonctionnement actuel", updated)
        self.assertIn("Exporter les commandes payées.", updated)
        self.assertTrue(updated.strip().endswith(history))
        self.assertEqual(self.write(data)["status"], "unchanged")
        self.write({**data, "feature_id": "two"}, code=3)
        other = self.write({**data, "feature_id": "two", "language": "en", "name": "Orders", "goal": "Export orders",
                            "current": "Exports two orders", "summary": "First export", "reason": "Requested",
                            "evidence": [{"status": "unverified", "scenario": "Export", "result": "Pending"}]})
        self.assertEqual(self.read("Orders")[0]["language"], "en")
        self.assertIn("## Acceptance criteria", (self.project / other["path"]).read_text(encoding="utf-8"))

    def test_legacy_chinese_history_is_preserved_under_another_default(self):
        self.execute(self.cli, "language", "--init", self.skill / "assets/language.json")
        path = self.project / ".understanding/features/order-export.md"
        path.parent.mkdir()
        history = '<a id="change-first"></a>\n### 最初的导出\n\n从已有订单生成文件。'
        path.write_text('<!-- understanding-layer:v1 {"id":"order-export","name":"订单导出",'
                        '"aliases":[],"issues":[]} -->\n# 订单导出\n\n## 验收目标\n\n导出已付款订单。'
                        '\n\n## 现在怎么跑\n\n导出当前页。\n\n## 变更历史\n\n'
                        '<!-- understanding-layer:history -->\n' + history + '\n', encoding="utf-8")
        hit, = self.read("订单导出")
        self.assertIsNone(hit["language"])
        edit = {**self.initial, "language": "zh", "expected_version": hit["version"]}
        del edit["goal"]
        self.write(edit)
        updated = path.read_text(encoding="utf-8")
        self.assertIn("<!-- understanding-layer:goal -->\n导出已付款订单。", updated)
        self.assertIn("**未验证 · 跨页**", updated)
        self.assertTrue(updated.strip().endswith(history))
        self.assertEqual(self.read("订单导出")[0]["language"], "zh")

    def test_legacy_english_prose_moves_to_english_headings(self):
        self.execute(self.cli, "language", "--init", self.skill / "assets/language.json")
        path = self.project / ".understanding/features/export.md"
        path.parent.mkdir()
        history = '<a id="change-first"></a>\n### Original export\n\n**验证依据**\n\nExport was verified.'
        path.write_text('<!-- understanding-layer:v1 {"id":"export","name":"Export","aliases":[],"issues":[]} -->'
                        '\n# Export\n\n## 验收目标\n\nExport paid orders.\n\n## 现在怎么跑\n\nUses filters.\n\n'
                        '## 变更历史\n\n<!-- understanding-layer:history -->\n' + history + '\n', encoding="utf-8")
        hit, = self.read("Export")
        self.assertIsNone(hit["language"])
        receipt = self.write({"feature_id": "export", "language": "en", "expected_version": hit["version"],
                              "change_id": "all-pages", "current": "Exports all pages.", "summary": "Use all pages",
                              "reason": "The previous export omitted page two.", "evidence": [
                                  {"status": "unverified", "scenario": "Page two", "result": "Pending."}]})
        updated = path.read_text(encoding="utf-8")
        snapshot = updated.split("<!-- understanding-layer:history -->")[0]
        self.assertIn("## Acceptance criteria", snapshot)
        self.assertIn("Export paid orders.", snapshot)
        self.assertNotIn("验收目标", snapshot)
        self.assertTrue(updated.strip().endswith(history))
        self.assertEqual(self.read("Export")[0]["language"], "en")
        self.assertEqual(receipt["status"], "updated")

    def test_competing_glossaries_and_invalid_input(self):
        en = json.loads((self.skill / "assets/language.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(en)
        del invalid["languages"]["en"]["failed"]
        self.execute(self.cli, "language", "--init", "-", payload=invalid, code=2)
        self.assertEqual(self.execute(self.cli, "language"), "null")
        alternative = copy.deepcopy(en)
        alternative["languages"]["en"]["goal"] = "Acceptance goal"

        def initialize(config):
            return subprocess.run([sys.executable, str(self.cli), "language", "--init", "-"],
                                  cwd=self.project, input=json.dumps(config).encode(), capture_output=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(initialize, [en, alternative]))
        self.assertEqual(sorted(result.returncode for result in results), [0, 3],
                         [result.stderr.decode("utf-8") for result in results])
        winner = json.loads(next(result.stdout for result in results if result.returncode == 0))
        self.assertEqual(json.loads(self.execute(self.cli, "language", "--init", "-", payload=winner)), winner)
        self.assertEqual(json.loads(self.execute(self.cli, "language")), winner)

    def test_run_captures_and_redacts_before_truncation(self):
        probe = self.project / "output.py"
        probe.write_text("import sys\nprint('token=abc api-key: \"two words\"')\n"
                         "print('x' * 2300)\nprint('PASSWORD=value', file=sys.stderr)\n")
        run = self.run_probe("logging", probe.name)
        self.assertEqual((run["status"], run["exit_code"]), ("observed", 0))
        runs = self.project / ".understanding/.runs"
        self.assertEqual((runs / ".gitignore").read_text().strip(), "*")
        receipt = json.loads((runs / (run["run_id"] + ".json")).read_text(encoding="utf8"))
        checksum = receipt.pop("digest")
        self.assertEqual(hashlib.sha256(json.dumps(receipt, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                         checksum)
        self.assertEqual(checksum[:12], run["run_id"])
        self.assertGreaterEqual(receipt["duration_ms"], 0)
        self.assertTrue(receipt["started_at"])
        self.assertEqual(receipt["output"], run["output"])
        for value in ("abc", "two words", "PASSWORD=value"):
            self.assertNotIn(value, run["output"])
        self.assertIn("token=[REDACTED]", run["output"])
        self.assertIn("PASSWORD=[REDACTED]", run["output"])
        size = len("token=[REDACTED] api-key: [REDACTED]\n" + "x" * 2300 + "\nPASSWORD=[REDACTED]\n")
        head, tail = run["output"].split(f"\n[… 省略 {size - 2000} 字符 …]\n")
        self.assertEqual((len(head), len(tail)), (1000, 1000))

    def test_timeout_preserves_partial_output_and_is_a_failed_run(self):
        (self.project / "slow.py").write_text("import time\nprint('started', flush=True)\ntime.sleep(30)\n")
        run = self.run_probe("timeout", "slow.py", "--timeout", "1.0")
        self.assertEqual((run["status"], run["exit_code"]), ("failed", 124))
        self.assertIn("超时", run["output"])
        self.assertIn("started", run["output"])
        self.assertEqual(self.write({**self.initial, "files": ["slow.py"], "evidence": [
            {"scenario": "timeout", "status": "failed", "run": run["run_id"]}]})["status"], "created")

    def test_record_requires_matching_untampered_run(self):
        (self.project / "check.py").write_text("print('OK')")
        run = self.run_probe("check", "check.py")
        evidence = {"scenario": "check", "status": "observed", "run": run["run_id"]}
        data = {**self.initial, "files": ["check.py"], "evidence": [evidence]}
        for fields in ({"method": "made up"}, {"output": "made up"}, {"revision": "manual"}, {"ref": "AGENTS.md"},
                       {"status": "failed"}, {"scenario": "other"}, {"run": "000000000000"}):
            with self.subTest(fields=fields):
                self.write({**data, "evidence": [{**evidence, **fields}]}, code=2)
        self.write({**self.initial, "evidence": [{"status": "observed", "scenario": "check", "result": "OK",
                                                  "method": "manual", "revision": "v1", "output": "OK"}]}, code=2)
        self.write({**self.initial, "evidence": [{"status": "reported", "scenario": "manual", "result": "OK"}]}, code=2)
        path = self.project / ".understanding/.runs" / (run["run_id"] + ".json")
        original = json.loads(path.read_text(encoding="utf8"))
        self.assertEqual(self.read(""), [])
        created = self.write(data)
        for fields in ({"digest": "0" * 64}, {"output": "replaced"}):
            path.write_text(json.dumps({**original, **fields}), encoding="utf8")
            self.assertIn("digest", self.write({**data, "change_id": "next",
                                                "expected_version": created["version"]}, code=2))
            self.assertEqual(self.write(data)["status"], "unchanged")
        self.assertEqual(len(self.read("")), 1)

    def test_comparisons_and_latest_risk_status(self):
        (self.project / "probe.py").write_text("print('queue=1')")
        run = self.run_probe("gateway", "probe.py")
        row = {"scenario": "超时", "before": "A|B", "after": "排队\n等待", "evidence": "gateway"}
        risk = {"text": "先扣库存", "risk": "超卖"}
        evidence = [{"status": "observed", "scenario": "gateway", "run": run["run_id"]},
                    {"status": "reported", "scenario": "manual", "ref": "AGENTS.md"},
                    {"status": "reported", "scenario": "CI", "output": "2 passed"}]
        data = {**self.initial, "files": ["probe.py"], "evidence": evidence, "assumptions": [risk],
                "behavior": [row, {**row, "evidence": "manual"}, {"scenario": "退款", "before": "A", "after": "B"}]}
        self.write({**data, "behavior": [{**row, "evidence": "unrelated"}]}, code=2)
        self.write({**data, "assumptions": [{**risk, "status": "unknown"}]}, code=2)
        receipt = self.write(data)
        path = self.project / receipt["path"]
        doc = path.read_text(encoding="utf8")
        for expected in ("**行为变化**", "| 场景 | 之前 | 现在 | 证据状态 |",
                         r"| 超时 | A\|B | 排队<br>等待 | 已实测 |", "| 转述 · 脚本未执行 |", "| 未关联 |",
                         "**假设与风险**", "## 未决风险", "**[未决]** 先扣库存", run["revision"], "queue=1"):
            self.assertIn(expected, doc)
        self.assertEqual(self.write(data)["status"], "unchanged")
        later = {**self.initial, "expected_version": receipt["version"], "change_id": "needs-fix",
                 "assumptions": [{**risk, "risk": "库存出现负数", "status": "needs_fix"}]}
        receipt = self.write(later)
        snapshot = path.read_text(encoding="utf8").split("## 变更历史")[0]
        self.assertIn("**[需修复]** 先扣库存 — 库存出现负数", snapshot)
        self.assertNotIn("超卖", snapshot)
        self.write({**later, "expected_version": receipt["version"], "change_id": "accept-risk",
                    "assumptions": [{**risk, "status": "accepted"}]})
        doc = path.read_text(encoding="utf8")
        self.assertNotIn("## 未决风险", doc)
        self.assertIn("**[已接受]**", doc)
        self.assertIn("**[未决]**", doc)

    def test_file_lookup_staleness_deletions_and_merge(self):
        file = self.project / "order.py"
        file.write_bytes(b"A\r\nB\n")
        data = {**self.initial, "files": ["order.py", "removed.py"]}
        receipt = self.write(data)
        def lookup(*args):
            return json.loads(self.execute(self.cli, "find", *args))
        hit, = lookup("下载订单", "--file", "./order.py")
        self.assertEqual(hit["files"], {"order.py": hashlib.sha256(b"A\nB\n").hexdigest(), "removed.py": "deleted"})
        self.assertEqual(lookup("--file", "other.py"), [])
        self.assertEqual(lookup("no such feature", "--file", "order.py"), [])
        file.write_bytes(b"A\nB\r\n")
        self.assertEqual(lookup("--file", "order.py")[0]["stale"], [])
        file.write_bytes(b"B\n")
        self.assertEqual(self.read("")[0]["stale"], ["order.py"])
        file.unlink()
        self.assertEqual(self.read("")[0]["stale"], ["order.py"])
        self.assertEqual(self.write(data)["status"], "unchanged")
        later = {**self.initial, "change_id": "delete-order", "files": ["order.py"],
                 "expected_version": receipt["version"]}
        self.write(later)
        self.assertEqual(lookup("--file", "removed.py")[0]["stale"], [])
        (self.project / "removed.py").touch()
        self.assertEqual(self.read("")[0]["stale"], ["removed.py"])

    def test_revisions_and_file_path_validation(self):
        args = [self.cli, "run", "--scenario", "cwd", "--cmd", "echo ok"]
        self.assertIn("--files", self.execute(*args, code=2))
        for path in ("/tmp/out", "C:/out", "../out", "a/../b", "a\\b"):
            with self.subTest(path=path):
                self.write({**self.initial, "files": [path]}, code=2)
                self.execute(*args, "--files", path, code=2)
        if not shutil.which("git"):
            self.skipTest("The Git revision checks require Git")
        def git(*options):
            return subprocess.check_output(["git", *options], cwd=self.project, stderr=subprocess.PIPE).decode("ascii")
        git("init", "-q")
        git("add", ".")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "test")
        head = git("rev-parse", "HEAD").strip()[:7]
        # An ignored receipt must not make the next workspace revision dirty.
        self.assertEqual(json.loads(self.execute(*args))["revision"], "git " + head)
        self.assertEqual(json.loads(self.execute(*args))["revision"], "git " + head)
        file = self.project / "test.txt"
        file.write_bytes(b"A\r\n")
        def revision(*paths):
            return json.loads(self.execute(*args, "--files", *paths))["revision"]
        first = revision("test.txt", "other")
        self.assertRegex(first, rf"^git {head}\+dirty files sha256:[0-9a-f]{{12}}$")
        file.write_bytes(b"A\n")
        self.assertEqual(revision("other", "test.txt"), first)
        self.assertNotEqual(revision("test.txt", "different"), first)
        file.write_bytes(b"B\n")
        self.assertNotEqual(revision("test.txt", "other"), first)

    def test_repository_history_fixture_accepts_an_append(self):
        fixture = REPO / "tests/fixtures/feature-history.md"
        target = self.project / ".understanding/features/feature-history.md"
        target.parent.mkdir(parents=True)
        shutil.copyfile(fixture, target)
        original = fixture.read_text(encoding="utf8")
        hit, = self.read("交付摘要")
        self.assertEqual(hit["stale"], [])
        self.assertNotIn("files", hit)
        data = {**self.initial, "feature_id": "feature-history", "expected_version": hit["version"],
                "revision": "legacy build 7"}
        for key in ("name", "goal"):
            del data[key]
        self.assertEqual(self.write(data)["status"], "updated")
        updated = target.read_text(encoding="utf8")
        self.assertIn("legacy build 7", updated)
        self.assertTrue(updated.endswith(original.split("<!-- understanding-layer:history -->\n", 1)[1]))

    def test_every_run_requires_matching_files_and_contents(self):
        probe = self.project / "probe.py"
        probe.write_bytes(b"print('ok')\n")
        (self.project / "other.py").write_bytes(probe.read_bytes())
        run = self.run_probe("check", probe.name)
        evidence = {"status": run["status"], "scenario": "check", "run": run["run_id"]}
        data = {**self.initial, "evidence": [evidence]}
        for missing in ({}, {"files": []}, {"revision": run["revision"]}):
            self.assertIn("需要同时提供 files", self.write({**data, **missing}, code=2))
        for files in (["other.py"], [probe.name, "other.py"]):
            self.assertIn("重新执行 run", self.write({**data, "files": files}, code=2))
        data["files"] = [probe.name]
        probe.write_bytes(b"print('changed')\n")
        self.assertIn("重新执行 run", self.write(data, code=2))
        current = self.run_probe("changed", probe.name)
        different = {"status": "observed", "run": current["run_id"], "scenario": "changed"}
        self.assertIn("重新执行 run", self.write({**data, "evidence": [different, evidence]}, code=2))
        self.assertEqual(self.read(""), [])

        probe.write_bytes(b"print('ok')\r\n")
        self.assertNotIn("unlisted_changed_files", run)
        saved = self.write(data)
        self.assertEqual(saved["status"], "created")
        self.assertNotIn("unlisted_changed_files", saved)
        probe.unlink()
        (self.project / ".understanding/.runs" / (run["run_id"] + ".json")).unlink()
        self.assertEqual(self.write(data)["status"], "unchanged")

    @unittest.skipUnless(shutil.which("git"), "Requires Git")
    def test_run_requires_file_digest_but_allows_an_intervening_commit(self):
        self.git("init", "-q")
        args = [self.cli, "run", "--scenario", "check", "--cmd", "echo ok"]
        no_files = json.loads(self.execute(*args))
        data = {**self.initial, "files": ["AGENTS.md", "file.txt"],
                "evidence": [{"status": "observed", "scenario": "check", "run": no_files["run_id"]}]}
        self.assertIn("相同的 --files", self.write(data, code=2))
        (self.project / "file.txt").write_text("new file")
        run = json.loads(self.execute(*args, "--files", *reversed(data["files"])))
        self.git("add", ".")
        self.git("commit", "-qm", "Snapshot the checked files")
        data["evidence"][0]["run"] = run["run_id"]
        self.assertEqual(self.write(data)["status"], "created")

    @unittest.skipUnless(shutil.which("git"), "Requires Git")
    def test_unlisted_git_changes_are_response_only(self):
        self.git("init", "-q")
        self.git("config", "status.renames", "true")
        old, renamed = "old name", "新 name"
        (self.project / old).write_text("renamed")
        (self.project / "tracked").touch()
        self.git("add", ".")
        self.git("commit", "-qm", "Baseline")
        self.git("mv", old, renamed)
        (self.project / "tracked").write_text("changed")
        (self.project / ".understanding").mkdir()
        (self.project / ".understanding/scratch").touch()
        (self.project / "src").mkdir()
        (self.project / "src/untracked").touch()
        (self.project / "check.py").write_text("print('ok')")
        run = self.run_probe("check", "./check.py")
        expected = sorted([renamed, "tracked", "src/untracked"])
        data = {**self.initial, "files": ["check.py"], "evidence": [
            {"scenario": "check", "status": "observed", "run": run["run_id"]}]}
        saved = self.write(data)
        for response in (run, saved, self.write(data)):
            self.assertEqual(response["unlisted_changed_files"], expected)
            self.assertNotIn("more", response)
        doc = (self.project / saved["path"]).read_text(encoding="utf-8")
        for hint in ["unlisted_changed_files", *expected]:
            self.assertNotIn(hint, doc)
        self.assertEqual(list(self.read("")[0]["files"]), ["check.py"])

    @unittest.skipUnless(shutil.which("git"), "Requires Git")
    def test_unlisted_changes_are_limited_to_the_requested_project(self):
        self.git("init", "-q", cwd=self.project.parent)
        (self.project.parent / "sibling").touch()
        self.git("add", ".")
        self.git("commit", "-qm", "Baseline")
        names = [f"file-{i:02d}" for i in range(23)]
        for name in reversed(names):
            (self.project / name).touch()
        data = {**self.initial, "files": [names[-1]]}
        saved = self.write(data)
        self.assertEqual(saved["unlisted_changed_files"], names[:20])
        self.assertEqual(saved["more"], 2)
        # With no other paths, both optional fields disappear, even on an idempotent retry.
        for name in names[:-1]:
            (self.project / name).unlink()
        retry = self.write(data)
        self.assertNotIn("unlisted_changed_files", retry)
        self.assertNotIn("more", retry)

    def test_first_record_creates_a_builtin_glossary(self):
        for requested, expected, heading in ((None, "zh", "验收目标"), ("zh", "zh", "验收目标"),
                                             ("en", "en", "Acceptance criteria")):
            with self.subTest(language=requested):
                root = self.project.parent / str(requested)
                root.mkdir()
                data = self.initial.copy()
                if requested:
                    data["language"] = requested
                saved = json.loads(self.execute(self.cli, "--root", root, "record", payload=data))
                config = json.loads(self.execute(self.cli, "--root", root, "language"))
                self.assertEqual(config["default"], expected)
                self.assertEqual(config["languages"][expected]["goal"], heading)
                self.assertIn("## " + heading, (root / saved["path"]).read_text(encoding="utf-8"))
                other = "en" if expected == "zh" else "zh"
                self.execute(self.cli, "--root", root, "record", payload={**data, "language": other,
                             "feature_id": "second-feature"}, code=3)

    def test_first_glossary_is_created_only_for_a_valid_record(self):
        self.assertIn("language --init", self.write({**self.initial, "language": "es"}, code=2))
        missing_goal = self.initial.copy()
        del missing_goal["goal"]
        self.write(missing_goal, code=2)
        self.assertEqual(self.execute(self.cli, "language"), "null")
        glossary = ".understanding/language.json"
        run = json.loads(self.execute(self.cli, "run", "--scenario", "glossary", "--cmd", "echo ok",
                                      "--files", glossary))
        data = {**self.initial, "files": [glossary]}
        self.assertIn("language --init", self.write({**data, "evidence": [
            {"scenario": "glossary", "status": "observed", "run": run["run_id"]}]}, code=2))
        self.assertEqual(self.execute(self.cli, "language"), "null")
        self.write(data)
        self.assertEqual(self.read("")[0]["stale"], [])

    def test_explicit_glossary_update_keeps_other_languages(self):
        self.write(self.initial)
        original = json.loads(self.execute(self.cli, "language"))
        english = json.loads((self.skill / "assets/language.json").read_text(encoding="utf-8"))
        self.execute(self.cli, "language", "--init", "-", payload=english, code=3)
        def update():
            return json.loads(self.execute(self.cli, "language", "--init", "-", "--update", payload=english))
        self.assertEqual(update()["languages"]["zh"], original["languages"]["zh"])
        english["languages"]["en"]["goal"] = "Acceptance goal"
        self.assertEqual(update()["default"], "en")
        saved = self.write({**self.initial, "feature_id": "english"})
        self.assertIn("## Acceptance goal", (self.project / saved["path"]).read_text(encoding="utf-8"))

    def test_example_is_a_valid_new_feature_payload(self):
        data = json.loads(self.execute(self.cli, "record", "--example"))
        self.assertFalse((self.project / ".understanding").exists())
        evidence, = data["evidence"]
        self.assertEqual(evidence["run"], "000000000000")
        self.assertEqual((len(data["behavior"]), len(data["assumptions"])), (1, 1))
        self.assertIn("000000000000.json", self.write(data, code=2))
        path = self.project / data["files"][0]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("print('ok')")
        run = self.run_probe(evidence["scenario"], data["files"][0])
        evidence["run"] = run["run_id"]
        self.assertEqual(self.write(data)["status"], "created")


if __name__ == "__main__":
    unittest.main()
