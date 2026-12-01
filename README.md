# Understanding Layer

在 Codex 的完成回复里看懂这次能否交付，在下次维护时找回同一功能的来历。Skill 使用 Python 3.9+ 标准库。每个项目单独保存历史，一个功能对应一份可随 Git 保存的 Markdown。

## 安装到 Codex

在本目录运行以下命令即可在个人 Codex 的各个项目中调用。Windows 上也可用 `py -3`，macOS 或 Linux 上通常用 `python3`。

```shell
python install.py --user
```

个人安装将 Skill 放在 `~/.agents/skills/understanding-layer/`。在 Codex 的项目聊天里输入 `$understanding-layer 这个项目已经记录了哪些功能？` 即可试用。调用时以当前项目为准，第一次查询空项目会返回空记录。Codex 也可以按任务匹配 Skill。如果刚安装的 Skill 未出现在列表中，重启 Codex。[Codex Skills 指南](https://developers.openai.com/codex/skills/)

只为一个仓库启用，或希望把收尾约定随仓库分发时，可以选择项目安装：

```shell
python install.py "D:/workspace/my-app"
```

项目安装会创建 `.agents/skills/understanding-layer/` 并在 `AGENTS.md` 末尾追加一条项目约定。重复安装相同版本会保留原文件和已有约定。遇到本地改过的 Skill 会指出冲突文件，供手动核对。已个人安装的用户，也可以仅在目标项目约定中写入“功能变更完成时，用 understanding-layer 记录变化和验证依据”。旧版 Claude Code 工作流可通过项目安装参数 `--host claude` 使用。

## 体验一次完整流程

1. 像往常一样给 agent 一个需求，例如“让运营可以导出当前筛选条件下的订单”。完成回复会说明实际验证过的场景，并带上功能记录链接。
2. 在新会话继续报 bug，例如“翻页后只导出了第二页”。Agent 回读目标，修复后更新当前行为，在同一份文件里追加原因、变更和证据。
3. 隔几天直接问“订单导出现在怎么跑？当时为什么改了跨页逻辑？”也可以用 `$understanding-layer 订单导出现在怎么跑？` 显式调用。

在 `.understanding/features/` 可直接打开记录。首页写当前行为，历史按最近变更在前展示。实测成功、验证失败、代码推断和未验证分别标明。链接到的场景和版本决定一条证据能说明什么。

[查看本工具的功能记录](.understanding/features/feature-history.md)，其中保存了宿主选择的演变和实际验收依据。

## 开发与验证

```shell
python -m unittest discover -s tests -v
```

测试在临时项目安装 Skill，执行三轮订单导出代码并捕获真实输出，从新进程查找功能、核对历史，还覆盖幂等重试和并发版本冲突。产品设计及早期交互原型见 [设计文档](docs/design.md)。Skill 的写入字段和冲突恢复见 [记录协议](skills/understanding-layer/references/record.md)。
