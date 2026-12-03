<!-- understanding-layer:v2 {"id": "feature-history", "name": "功能历史", "language": "zh", "files": {".understanding/language.json": "30c59adf9e4d0cb701f225b6c2ee670e8b4cb128a2fe2a4fedf49d9bfac854e2", "README.md": "b7691ad0c3754dffcffed85795e81f771b937830b668493fe3b9746abeeef2c2", "README.zh-CN.md": "889605143029eb0c9781c3cd6785c92e91dc421c2f73a84d16fbcc2385c0109d", "install.py": "a1e8e21cb3efcbc43edef3a8408d9afb3a43e3d1167e803704ca9025938896d8", "skills/understanding-layer/SKILL.md": "056e8a3cf22cfcf415b908be07c7b3536d3225ec1e1b9a6c6d6473f5768ca08c", "skills/understanding-layer/assets/feature.md": "b2d3688ad9f837c9805ef67923055f2c5020a083efc22f9ca5d0a83785d74811", "skills/understanding-layer/assets/language.json": "2b087456f2a3de08a19848ea39f73ccb5918095f6c4785f12fd214a08db6a694", "skills/understanding-layer/references/record.md": "3261742d08bf17bb0a406771009b7fd1864fa388e4c467b05ecb8772f14c0522", "skills/understanding-layer/references/summary.md": "b86ae77225d507ac8b4c76521f3be48f8614d4ee932fb66330a43aca56681414", "skills/understanding-layer/scripts/feature_record.py": "9f114144feb8cbd0168880ae2f96666af3d3c5eee34f64d23fa4850ca9c023bc", "skills/understanding-layer/scripts/records.py": "e9844385f3faf2fce62897f987ee0b544663933484fcc29b38e9699d0b73ed3b", "skills/understanding-layer/scripts/runs.py": "61de49c56ab244db00eff7756c88ac254894fe571cf75cfdc813b1bb59454452", "tests/fixtures/feature-history.md": "e5af67121dde94f0edea5caf8fcdecb2aa29da3fc2a5488908272f8ecaad607c", "tests/test_delivery.py": "1b5a7bfcf4f7cf1bd34c20db9ac351aba1091ce5abd7c423c3d2ebe4ab946528"}, "aliases": ["交付摘要", "跨会话回查"], "issues": [], "assumptions": [{"text": "记录的 files 覆盖了影响该功能行为的源文件和配置。", "risk": "Git 会提示漏列的工作区改动。已提交、被忽略或位于项目外的依赖仍需开发者判断，团队接受这一范围。", "status": "accepted"}, {"text": "提交本地运行回执的人会如实使用工具。", "risk": "能写入工作区的人可以伪造整份回执并重新计算摘要。", "status": "accepted"}, {"text": "检查命令的断言覆盖了所声明的验收场景。", "risk": "即使文件摘要和退出码都匹配，断言不足仍可能漏掉行为回归。", "status": "open"}]} -->
# 功能历史

## 验收目标

<!-- understanding-layer:goal -->
开发者能在交付时看清证据，并在新会话按功能名找回历次改动和原因。
<!-- understanding-layer:end-goal -->

## 现在怎么跑

Codex 可按项目或个人安装，按项目术语保存功能历史，用开发者的语言回复。find 按名称或文件查询，返回已过期的跟踪路径。run 在项目根目录执行检查，record 用同一文件集合的内容摘要核对实测、失败与超时回执，重复提交相同事实返回 unchanged。两个命令都会提示 Git 中漏列的改动路径。首次中英文记录自动保存术语表，其他语言可自定义。当前快照汇总未决风险，历史保留行为对照以及转述、推断和未验证的场景。

## 未决风险

- **[未决]** 检查命令的断言覆盖了所声明的验收场景。 — 即使文件摘要和退出码都匹配，断言不足仍可能漏掉行为回归。

## 变更历史

<!-- understanding-layer:history -->
<a id="change-bind-run-files-and-simplify-first-write"></a>
<!-- understanding-layer:change bind-run-files-and-simplify-first-write d938d7aa4d84d947a4f0715a8aa9e8bc016d6eeee6cb2488ddc73520d281fde8 -->
### 2026-12-03 · 实测回执绑定文件，首次中英文记录自动建表

旧版分别计算运行与记录的版本，写入时没有核对两次的文件摘要。首次写入流程还要求单独初始化术语表。

**关联代码版本** git 85d3c48+dirty files sha256:95449628f728

**这次变更后的行为**

Codex 可按项目或个人安装，按项目术语保存功能历史，用开发者的语言回复。find 按名称或文件查询，返回已过期的跟踪路径。run 在项目根目录执行检查，record 用同一文件集合的内容摘要核对实测、失败与超时回执，重复提交相同事实返回 unchanged。两个命令都会提示 Git 中漏列的改动路径。首次中英文记录自动保存术语表，其他语言可自定义。当前快照汇总未决风险，历史保留行为对照以及转述、推断和未验证的场景。

**行为变化**

| 场景 | 之前 | 现在 | 证据状态 |
| --- | --- | --- | --- |
| 检查结束后再次修改列出的文件 | 据旧版写入逻辑，仍能用原回执创建实测记录。 | 新写入返回退出码 2，重新检查后可记录。仅改变换行风格或 Git 提交仍可通过。 | 已实测 |
| 新项目首次写中英文记录 | 旧指南要求先建术语表。旧脚本可直接写中文，英文需要先初始化。 | 直接 record 即可创建所选语言的记录和项目术语表，省略语言时默认中文。 | 已实测 |
| Git 工作区有漏列的改动文件 | 旧版不会提示补充文件。 | run 和 record 返回最多 20 个候选路径及超出数量，提示只出现在命令响应中。 | 已实测 |

**假设与风险**

- **[已接受]** 记录的 files 覆盖了影响该功能行为的源文件和配置。 — Git 会提示漏列的工作区改动。已提交、被忽略或位于项目外的依赖仍需开发者判断，团队接受这一范围。
- **[未决]** 检查命令的断言覆盖了所声明的验收场景。 — 即使文件摘要和退出码都匹配，断言不足仍可能漏掉行为回归。

**验证依据**

- **已实测 · 第二轮完整测试套件** Windows 完整套件 29 项通过，包含原有 21 项和 8 项新增回归，旧格式夹具可读取并追加。
  - run `c3f6647b9e18`
  - **方法** python -X utf8 -m unittest discover -s tests -v
  - **被测版本** git 85d3c48+dirty files sha256:95449628f728
  - 运行输出摘录

        test_comparisons_and_latest_risk_status (test_delivery.DeliveryTests.test_comparisons_and_latest_risk_status) ... ok
        test_competing_glossaries_and_invalid_input (test_delivery.DeliveryTests.test_competing_glossaries_and_invalid_input) ... ok
        test_every_run_requires_matching_files_and_contents (test_delivery.DeliveryTests.test_every_run_requires_matching_files_and_contents) ... ok
        test_evidence_failures_are_explicit (test_delivery.DeliveryTests.test_evidence_failures_are_explicit) ... ok
        test_example_is_a_valid_new_feature_payload (test_delivery.DeliveryTests.test_example_is_a_valid_new_feature_payload) ... ok
        test_explicit_glossary_update_keeps_other_languages (test_delivery.DeliveryTests.test_explicit_glossary_update_keeps_other_languages) ... ok
        test_file_input_goal_history_and_renaming (test_delivery.DeliveryTests.test_file_input_goal_history_and_renaming) ... ok
        test_file_lookup_staleness_deletions_and_merge (test_delivery.DeliveryTests.test_file_lookup_staleness_deletions_and_merg
        [… 省略 2149 字符 …]
        y.DeliveryTests.test_run_captures_and_redacts_before_truncation) ... ok
        test_run_requires_file_digest_but_allows_an_intervening_commit (test_delivery.DeliveryTests.test_run_requires_file_digest_but_allows_an_intervening_commit) ... ok
        test_same_id_cannot_change_the_past (test_delivery.DeliveryTests.test_same_id_cannot_change_the_past) ... ok
        test_three_sessions_with_real_observations (test_delivery.DeliveryTests.test_three_sessions_with_real_observations) ... ok
        test_timeout_preserves_partial_output_and_is_a_failed_run (test_delivery.DeliveryTests.test_timeout_preserves_partial_output_and_is_a_failed_run) ... ok
        test_unlisted_changes_are_limited_to_the_requested_project (test_delivery.DeliveryTests.test_unlisted_changes_are_limited_to_the_requested_project) ... ok
        test_unlisted_git_changes_are_response_only (test_delivery.DeliveryTests.test_unlisted_git_changes_are_response_only) ... ok

        ----------------------------------------------------------------------
        Ran 29 tests in 27.317s

        OK


**修法与取舍**

文件集合按项目相对路径排序并规范化 CRLF。重命名提示列目标路径，more 表示额外路径数。普通 language --init 继续检测冲突，显式 --update 可以合并语言或替换术语。标准记录流程用 find、run、record 三次 CLI 调用，可选的 record --example 再增加一次。

<a id="change-run-evidence-and-stale-history"></a>
<!-- understanding-layer:change run-evidence-and-stale-history 9c4d802035a3598a2da25259c9ee88db9856e2ed54661fba281fadd986a99256 -->
### 2026-12-03 · 实测引用命令回执，回查显示过期文件和未决风险

手填的命令和输出容易把转述写成实测。开发者还需要知道旧结论依赖哪些文件，以及哪些风险仍待处理。

**关联代码版本** git c205469+dirty files sha256:6d602b6eea86

**这次变更后的行为**

Codex 可按项目或个人安装，按项目术语保存功能历史，用开发者的语言回复。run 在项目根目录执行检查，record 依据回执保存实测、失败或超时的证据，并区分转述、推断和未验证。当前快照汇总未决风险，历史保留行为对照；find 可以按文件查找并列出内容已变化的路径。

**行为变化**

| 场景 | 之前 | 现在 | 证据状态 |
| --- | --- | --- | --- |
| 手写已实测的命令和输出 | 基线的三轮订单导出测试手填方法、版本和输出，均可写入。 | 写入被拒绝；提供匹配场景和退出状态的有效 run 回执可写入。 | 已实测 |
| 按源文件回查功能 | 旧 CLI 仅支持名称、别名和需求编号查询。 | find --file 可与查询词取交集；改内容或删除文件会提示过期，仅切换 CRLF/LF 仍匹配原哈希。 | 已实测 |
| 已接受的风险 | 旧格式没有结构化风险状态。 | 同一假设标为已接受后会移出未决风险，早先的决定仍可在历史中查到。 | 已实测 |

**假设与风险**

- **[未决]** 记录的 files 覆盖了影响该功能行为的源文件和配置。 — 漏列的依赖发生变化时，回查仍可能返回空的 stale。
- **[已接受]** 提交本地运行回执的人会如实使用工具。 — 能写入工作区的人可以伪造整份回执并重新计算摘要。

**验证依据**

- **已实测 · 本轮完整测试套件** Windows 上 21 项通过，覆盖运行证据校验、转述、风险状态更新、文件过期与旧记录追加，以及两种安装方式。
  - run `6067ad84d73a`
  - **方法** python -X utf8 -m unittest discover -s tests -v
  - **被测版本** git c205469+dirty files sha256:6d602b6eea86
  - 运行输出摘录

        test_comparisons_and_latest_risk_status (test_delivery.DeliveryTests.test_comparisons_and_latest_risk_status) ... ok
        test_competing_glossaries_and_invalid_input (test_delivery.DeliveryTests.test_competing_glossaries_and_invalid_input) ... ok
        test_evidence_failures_are_explicit (test_delivery.DeliveryTests.test_evidence_failures_are_explicit) ... ok
        test_file_input_goal_history_and_renaming (test_delivery.DeliveryTests.test_file_input_goal_history_and_renaming) ... ok
        test_file_lookup_staleness_deletions_and_merge (test_delivery.DeliveryTests.test_file_lookup_staleness_deletions_and_merge) ... ok
        test_find_is_read_only_and_discovers_root (test_delivery.DeliveryTests.test_find_is_read_only_and_discovers_root) ... ok
        test_install_safe_to_repeat (test_delivery.DeliveryTests.test_install_safe_to_repeat) ... ok
        test_legacy_chinese_history_is_preserved_under_another_default (test_delivery.DeliveryTests.test_legacy_chinese_history_is_preserved_under_another_default) ... ok
        test_legacy_english_
        [… 省略 1025 字符 …]
        s_without_losing_concurrent_work (test_delivery.DeliveryTests.test_rejects_stale_changes_without_losing_concurrent_work) ... ok
        test_repository_history_fixture_accepts_an_append (test_delivery.DeliveryTests.test_repository_history_fixture_accepts_an_append) ... ok
        test_revisions_and_file_path_validation (test_delivery.DeliveryTests.test_revisions_and_file_path_validation) ... ok
        test_run_captures_and_redacts_before_truncation (test_delivery.DeliveryTests.test_run_captures_and_redacts_before_truncation) ... ok
        test_same_id_cannot_change_the_past (test_delivery.DeliveryTests.test_same_id_cannot_change_the_past) ... ok
        test_three_sessions_with_real_observations (test_delivery.DeliveryTests.test_three_sessions_with_real_observations) ... ok
        test_timeout_preserves_partial_output_and_is_a_failed_run (test_delivery.DeliveryTests.test_timeout_preserves_partial_output_and_is_a_failed_run) ... ok

        ----------------------------------------------------------------------
        Ran 21 tests in 16.602s

        OK


**修法与取舍**

旧行为来自基线代码和原有 14 项测试。实测回执采样于本轮测试和夹具提交前，文件摘要标识被测内容。跟踪测试、实现与说明文件；功能记录本身写入时会改变，所以未将它列入自己的 files。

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
