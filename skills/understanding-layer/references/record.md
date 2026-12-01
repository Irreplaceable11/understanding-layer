# 写入功能记录

以下是 Codex 项目级安装的示例，在目标项目根目录运行。个人安装时，把脚本路径换成本 Skill 所在目录中的实际路径，继续用 `--root` 指向目标项目。返回 JSON，文本与输入文件均为 UTF-8。

```text
python .agents/skills/understanding-layer/scripts/feature_record.py --root . find 支付
python .agents/skills/understanding-layer/scripts/feature_record.py --root . record --input change.json
```

输入文件可以放在临时目录，也可通过标准输入传入 JSON。这里的文件名、日期、版本和结果仅演示格式，实际写入时使用本次任务的事实。

```json
{
  "feature_id": "order-payment",
  "name": "订单支付",
  "aliases": ["支付超时", "重试耗尽"],
  "issues": ["PAY-42"],
  "change_id": "pay-42-first-retry",
  "expected_version": "new",
  "goal": "首次网关超时后，订单仍可继续支付。",
  "current": "首次超时会保留订单并将支付请求放入重试队列。",
  "summary": "首次超时后保留订单并入队",
  "reason": "避免一次网关超时就结束支付。",
  "evidence": [
    {
      "status": "observed",
      "scenario": "模拟网关首次超时",
      "method": "运行 test_first_timeout_queues_order",
      "revision": "工作区，支付模块 blob 4ed017f（示例）",
      "result": "订单仍在等待支付，队列中有一项。",
      "output": "status=pending, queue_size=1"
    },
    {
      "status": "unverified",
      "scenario": "重试耗尽",
      "result": "本次用例只观察首次超时，未验证是否发送通知。"
    }
  ]
}
```

## 字段与证据

- `feature_id` 和 `change_id` 使用小写字母、数字、单连字符。先 `find`，记录返回的 `version` 供 `expected_version` 使用。首次建档填 `new` 并提供 `name` 和 `goal`。改名后旧名称成为别名。后续省略 `goal` 会保留原文。
- 每次提供 `current`、`summary`、`reason` 和至少一个 `evidence`。用户改变目标时更新 `goal` 并解释原因。`details` 可放实现取舍、代码定位、数据走读或相关功能的 Markdown 链接。可选的 `date` 用 YYYY-MM-DD，缺省为本地记录日；补录要说明何时补的。
- 顶层可用 `revision` 关联本次改动的提交或工作区快照。每条实测证据另存自己的被测版本，以便区分改动和验证的时间。
- 每条证据都需要场景 `scenario`、状态 `status`、结果或边界 `result`。`observed`（实测成功）和 `failed`（验证失败）还需要方法 `method`、被测版本 `revision`，以及真实输出摘录 `output` 或可追溯报告 `ref`。`inferred` 用于代码推断，`unverified` 用于未验证；二者都不能用来宣称验收通过。
- `revision` 取自测试执行时的提交、CI 构建号或工作区快照。工作区有未提交改动时可以记录相关文件路径及内容哈希，说明覆盖范围；不要用旧 HEAD 代表测试内容。缺乏可归属版本的证据时，可说明上次观察及本次未验证。引用旧测试要带原版本。
- `ref` 接受项目内已存在的相对文件路径或 HTTPS 报告地址。脚本检查本地引用是否存在、远程引用的格式；结论与断言的对应关系由 agent 对照实际输出确认。测试代码本身不能证明测试执行过。

## 写入结果

成功返回 `path`、本次 `detail` 锚点、写入后的 `version` 和 `status`。同一任务重试时复用 `change_id` 和同一份事实。完全相同的写入返回 `unchanged`，不会增加历史条目。

退出码 3 表示版本冲突或 ID 已有其他内容。重新 `find` 并读取最新文件，保留对方的变化，合并当前描述后重试。对已经记下的错误事实，用新的变更 ID 追加更正。退出码 2 表示输入或文件错误，按具体提示修正。只在脚本返回成功后告诉用户“已写入记录”。
