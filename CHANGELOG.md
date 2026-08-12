# Changelog

本文件记录项目从开始至今实际发生、并改变项目可用状态的更改。

## 记录规则

- 记录代码、数据、schema、可执行 protocol、正式定义和可复用研究资产的新增、修改与删除。
- 不记录尚未实施的计划、讨论过程、普通测试运行或测试结果。
- 不记录对 `TODO.md`、`PROGRESS.md`、`CHANGELOG.md` 等项目维护文档本身的更新。
- 按时间倒序追加历史；不得为了反映“当前状态”而删除已经实际发生的旧更改。

## [Unreleased]

暂无未发布的实际项目更改。

## [2026-08-12]

### Added

- 新增 DeepSeek V4 Flash 的 `BASELINE`、`EVIDENCE_CHECK`、`RECOVERY` 三份 system configs 与对应 prompts，固定 thinking/high 和共同解码参数。
- 新增未授权的 DeepSeek live pilot config，写入 20 美元总上限、1/5/20 美元阶段上限和五个预定 seeds。
- 新增零凭据、零网络的 thinking tool-loop example、`.env.example` 与敏感文件/live artifacts 忽略规则。
- 新增 DeepSeek 配置不变量、未授权执行 guard 和 example dry-run 的自动化测试。
- 新增 DeepSeek V4 Flash live HTTP adapter、thinking tool-call 循环、冻结价格核算和 mock adapter 测试。
- 新增 20 个 empirical task bundles 的 v0.2 抽样框与 4/8/8 split manifests，冻结 capability cluster、变化轴、seeds、随机化和 hidden challenge 边界。
- 新增 v0.2 analysis manifest，固定 H1 主比较、±0.10 equivalence margin、10,000 次分层 task-cluster bootstrap、H2 L2 logistic models 与 held-out Brier gate。
- 新增独立复核协议、复核阈值、13-world 原始标注模板、issue records 和 review-stats 复算入口。
- 新增 empirical design、split、analysis、independent review 与 review-threshold schemas 及对应语义验证。

### Changed

- 扩展 system-config、pilot-config 与 run-log schema，记录 configuration role、thinking、API interface、provider fingerprint policy 和执行授权状态。
- 更新预算 guard：live config 未同时满足 `AUTHORIZED` 与 `execution_enabled=true` 时在请求前停止。
- 扩展 run-log schema 与语义检查，记录并核对 model request/response、cache/reasoning token、provider identity 和费用。
- 将三配置最终输出固定为 JSON object，启用 provider JSON Output；thinking 模式不再发送 provider 明确忽略的 `temperature/top_p`。
- 对模型截断、内容过滤、资源不足、非法 tool call 与 batch 内 provider identity 漂移实施失败关闭。
- 更新未授权 DeepSeek pilot 为 v0.2 manifest hashes，并明确 350-request control/smoke cap 不足以执行 1,500-trial empirical design。
- 扩展项目验证器，检查 held-out task-family 泄漏、split/hash 对齐、analysis 不变量、未获复核即批准以及 review summary 与原始标签不一致。
- 更新 Pilot Protocol 与数据字典，冻结 DeepSeek 三配置设计，并明确 `reasoning_content` 只作为 transport state、不能作为评价证据。
- 更新项目维护规则：`PROGRESS.md` 仅在用户明确要求时完全重写，不再由普通进度或里程碑变化自动触发。

## [2026-08-11]

### Added

- 新增根目录 `AGENTS.md`，建立适用于整个项目的开发、研究证据、实验、测试、日志和文档维护规则。
- 新增 `docs/PILOT_PROTOCOL.md`、`docs/DATA_DICTIONARY.md`、`docs/ANALYSIS_PLAN.md` 和 `docs/MODEL_PILOT_RUNBOOK.md`，冻结 Pilot 领域、数据语义、首版分析契约和受控运行边界。
- 新增 fixture、run-log、system-config 和 pilot-config 四份 JSON Schema，以及有效/无效 schema 样例。
- 新增 `fixtures/control/` 下六个版本化 golden control fixtures，共 13 个 base/paired worlds。
- 新增 `src/anti_luck_eval/` 确定性评价 Harness，包含 schema/语义验证、paired-world 检查、内存沙箱、故障注入、oracle、日志、replay、manipulation control、分析汇总和预算中止控制。
- 新增 `tests/`、`Makefile` 与 `pyproject.toml`，提供零网络、零第三方运行依赖的本地验收入口。
- 新增冻结的 scripted system/pilot 配置、真实模型无密钥模板、control split/analysis manifests 与 Agent prompt。
- 新增 13 份 scripted control run logs 和一份可复现汇总 artifact。

### Changed

- 更新 `docs/DEFINITIONS.md`，把已由 Pilot Protocol 冻结的领域、分析单位、Aptness 最小组件和 held-out 边界从未决项移入正式定义。

## [2026-08-09]

### Added

- 新增 `docs/DEFINITIONS.md`，建立第一版 Accuracy、Adroitness、Safety、Sensitivity、Recovery、Aptness、实验变化类型、结果分类和证据等级定义。
- 新增 `docs/GETTIER_CASES.md`，建立六个可进一步程序化的 Agent Gettier control fixtures，并写明反事实干预、oracle 与预期分类。
