# Understanding Layer

[English](README.md) · 简体中文

在 Codex 的完成回复里看懂这次能否交付，在下次维护时找回同一功能的来历。Skill 使用 Python 3.9+ 标准库。每个项目单独保存历史，一个功能对应一份可随 Git 保存的 Markdown。

## 安装到 Codex

在 Codex 聊天框里发送这一句，即可将 Skill 安装到个人环境，供各项目使用。

```text
$skill-installer 请安装 https://github.com/Irreplaceable11/understanding-layer/tree/main/skills/understanding-layer
```

安装后，在你要维护的项目里发 `$understanding-layer 这个项目已经记录了哪些功能？`。首次查询没有记录的项目会得到空列表。Codex 也可以按任务描述选用这个 Skill。如果安装后列表尚未刷新，重启 Codex。[Codex Skills 指南](https://developers.openai.com/codex/skills/)

### 从本地副本安装

完整的 Skill 在 [skills/understanding-layer](skills/understanding-layer/) 中，包含 `SKILL.md`、脚本、模板和记录协议。只给一个项目使用时，把整个 `understanding-layer` 文件夹复制到该项目的 `.agents/skills/` 即可。

仓库也保留了可选的安装脚本。在本仓库根目录运行 `python install.py --user` 可以从本地副本安装到 `~/.agents/skills/understanding-layer/`。如果团队希望把“功能变更完成时记录变化和验证依据”写入项目约定，运行 `python install.py "D:/workspace/my-app"` 会同时复制 Skill 并把约定追加到目标项目的 `AGENTS.md`。Claude Code 项目可加 `--host claude`。

## 体验一次完整流程

1. 像往常一样给 agent 一个需求，例如“让运营可以导出当前筛选条件下的订单”。完成回复会说明实际验证过的场景，并带上功能记录链接。
2. 在新会话继续报 bug，例如“翻页后只导出了第二页”。Agent 回读目标，修复后更新当前行为，在同一份文件里追加原因、变更和证据。
3. 隔几天直接问“订单导出现在怎么跑？当时为什么改了跨页逻辑？”也可以用 `$understanding-layer 订单导出现在怎么跑？` 显式调用。

在 `.understanding/features/` 可直接打开记录。首页写当前行为和未决风险，变更按时间倒序展示。`run` 和 `record` 使用同一组文件，文件改动后要重新验证。两个命令都会提示 Git 中其他有改动的路径，记录中仍区分实测、失败、转述、推断和未验证。

## 聊天和记录用什么语言

Codex 用开发者的语言回复，功能记录沿用项目文档的语言。比如，开发者用韩语询问一个法语项目，聊天可以用韩语，记录里的标题、正文和验证状态则使用法语。命令、错误和测试输出保留原文。

首次写入时，Codex 优先采用项目文档的语言，没有线索时用当前对话的语言。首条中文或英文记录会自动生成 `.understanding/language.json`，可随记录一起提交。其他语言可通过 `language --init` 提供术语，更新已有术语表时加 `--update`。

已有记录继续使用建档时的语言。旧模板的标题统一为中文，首次更新时，Codex 会根据原有正文的语言调整当前标题并写入新条目。此前的历史条目保留原文和链接。

[查看本工具的功能记录](.understanding/features/feature-history.md)，其中保存了宿主选择的演变和实际验收依据。

## 开发与验证

直接运行测试用 `python -m unittest discover -s tests -v`。如果这次改动的是测试文件，下面的命令会为它保存证据，从返回的 `status` 可判断测试结果。用 `record --example` 可以取得写入所需的 JSON 骨架。

```shell
python skills/understanding-layer/scripts/feature_record.py --root . run --scenario "完整测试套件" --cmd "python -m unittest discover -s tests -v" --files tests/test_delivery.py
```

测试在临时项目安装 Skill，执行三轮订单导出代码并捕获真实输出，从新进程查找功能、核对历史，还覆盖幂等重试和并发版本冲突。产品设计及早期交互原型见 [设计文档](docs/design.md)。Skill 的写入字段和冲突恢复见 [记录协议](skills/understanding-layer/references/record.md)。
