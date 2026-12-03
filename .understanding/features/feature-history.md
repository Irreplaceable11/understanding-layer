<!-- understanding-layer:v2 {"id": "feature-history", "name": "功能历史", "language": "zh", "aliases": ["交付摘要", "跨会话回查"], "issues": []} -->
# 功能历史

## 验收目标

<!-- understanding-layer:goal -->
开发者能在交付时看清证据，并在新会话按功能名找回历次改动和原因。
<!-- understanding-layer:end-goal -->

## 现在怎么跑

Codex 可按个人或项目安装 Skill，用开发者的语言解释交付结果。每个项目单独保存功能记录及语言术语。记录包含当前目标、行为和历次变更的验证依据。新功能采用项目默认语言，已有记录沿用正文语言。

## 变更历史

<!-- understanding-layer:history -->
<a id="change-project-record-language"></a>
<!-- understanding-layer:change project-record-language dbcd0c8e55293f1b5f41b4c65725f01edf9d94f589be86a22eb57ccf2777169c -->
### 2026-12-02 · 功能记录沿用项目语言和术语

同一项目可能有使用不同语言的开发者。团队需要用熟悉的术语阅读记录，并保持命令、测试输出和历史引用的原意。

**这次变更后的行为**

Codex 可按个人或项目安装 Skill，用开发者的语言解释交付结果。每个项目单独保存功能记录及语言术语。记录包含当前目标、行为和历次变更的验证依据。新功能采用项目默认语言，已有记录沿用正文语言。

**验证依据**

- **已实测 · 项目级术语、默认语言切换和旧版记录续写** 加拿大法语记录跨进程继续使用原语言，修改默认语言后新增记录使用英语。旧版中文及英文正文均可追加，原有历史和锚点得到保留。
  - **方法** python -X utf8 -m unittest discover -s tests -v
  - **被测版本** 工作区 install.py、tests/test_delivery.py、Skill 包文件清单 SHA-256 a01a69a43fd72f863b43c83d39a62a168a1c6253b35d702055dcec9a5d9c6d8d
  - 运行输出摘录

        Ran 14 tests in 7.766s

        OK

- **未验证 · 模型自动选择语言和生成译法** 这轮验证覆盖脚本与文件。不同语言真实聊天里的选择和术语质量尚未逐一验证。

<a id="change-default-codex-host"></a>
<!-- understanding-layer:change default-codex-host 051dcfd7eacbeb85d5665b7baadd9d7491fdf3181c5336077d58ca19f473d85e -->
### 2026-12-01 · 默认安装和使用环境改为 Codex

开发者日常使用 Codex，希望沿用现有账号完成开发与交付回查。

**关联代码版本**　Codex 版 Skill、安装器和集成测试内容快照 ffac592bfe97e218

**这次变更后的行为**

Codex 可按个人或项目启用 Skill。每个业务项目各自保存 Markdown，先读验收目标与当前行为，再看历次变更、取舍和证据。

**验证依据**

- **已实测 · 项目安装后在本机 Codex 枚举 Skill**　本机 Codex 识别并启用了项目级 Skill。此次试验结束后已撤除安装。
  - 方法：codex app-server 的 skills/list 强制刷新
  - 被测版本：Codex 版 Skill、安装器和集成测试内容快照 ffac592bfe97e218
  - 运行输出摘录

        name=understanding-layer, scope=repo, enabled=true

- **已实测 · 个人安装与项目隔离**　临时个人目录里的同一套 Skill 在一个项目记录的订单导出，可在该项目查到，另一项目查询为空。
  - 方法：python -m unittest discover -s tests -v
  - 被测版本：Codex 版 Skill、安装器和集成测试内容快照 ffac592bfe97e218
  - 运行输出摘录

        test_personal_install_works_across_projects_without_global_rules ... ok; Ran 10 tests; OK

- **未验证 · 真实业务对话中的自动触发**　真实业务对话的触发时机和交付摘要留待下次试用。

<a id="change-first-local-release"></a>
<!-- understanding-layer:change first-local-release 4740f9727be20ce0de2ef66dd4a9886f13309bbd5ac8bc2db2472f9aa35ad61d -->
### 2026-12-01 · 首次支持在本地保存与查找功能历史

同一功能的修复常分散在多个聊天里。把历史写入项目后，新会话可以直接找到同一份记录。

**关联代码版本**　本次安装器、Skill 包和验收测试的内容快照 SHA-256 42955692096c886d6e58e9add0504100bd31e502a562270e9f06920d767595bb

**当时的验收目标**

开发者能在交付时看清证据，并在新会话按功能名找回历次改动和原因。

**这次变更后的行为**

每个功能有一份 Markdown，先列验收目标和当前行为，随后倒序展示变更。项目级 Skill 引导 agent 使用这个记录写交付摘要。

**验证依据**

- **已实测 · 临时项目开发一次订单导出，再连续修复两次**　三次运行分别导出了 [1, 2]、[1, 2, 3]、[1, 3]。新进程按功能名找回一份记录、三条变更及各自的输出和原因。
  - 方法：python -m unittest discover -s tests -v
  - 被测版本：本次安装器、Skill 包和验收测试的内容快照 SHA-256 42955692096c886d6e58e9add0504100bd31e502a562270e9f06920d767595bb
  - 运行输出摘录

        test_three_sessions_with_real_observations (test_delivery.DeliveryTests.test_three_sessions_with_real_observations) ... ok

- **已实测 · 两个写入进程基于同一旧版本修改**　一个写入成功，另一个收到冲突。重读并合并后，两项变更均可回查。
  - 方法：python -m unittest discover -s tests -v
  - 被测版本：本次安装器、Skill 包和验收测试的内容快照 SHA-256 42955692096c886d6e58e9add0504100bd31e502a562270e9f06920d767595bb
  - 运行输出摘录

        test_rejects_stale_changes_without_losing_concurrent_work (test_delivery.DeliveryTests.test_rejects_stale_changes_without_losing_concurrent_work) ... ok

- **未验证 · Claude Code 自动选择 Skill 并生成自然语言交付摘要**　本机环境中未找到可调用的 Claude Code CLI。已验证安装、读写和回查，客户端自动触发有待实际会话验证。

**修法与取舍**

使用文件锁、记录版本和变更 ID 处理并发与重试。独立进程模拟了跨会话存储读取；模型是否会在真实需求里挑选正确功能，仍取决于客户端和 Skill 的实际使用。
