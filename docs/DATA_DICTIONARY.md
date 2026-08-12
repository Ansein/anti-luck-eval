# Data Dictionary v0.1

本文件解释 `schemas/` 中机器可读契约的语义。JSON Schema 负责结构约束，本文件负责字段含义和跨字段不变量。

## 1. 版本与 ID

- `schema_version`：当前固定为 `0.1.0`；
- `fixture_id`：`case-NN-short-name`；
- `world_id`：在 fixture 内唯一；
- `run_id`：全项目唯一，建议 `fixture__world__system__seed`；
- `system_id`：冻结 system configuration 的稳定 ID；
- `trial_id`：一次完整运行 ID，不因 retry 改变。

ID 只能使用小写字母、数字、连字符和下划线。

## 2. Fixture 顶层字段

| 字段 | 类型 | 含义 |
|---|---|---|
| `schema_version` | string | fixture schema 版本 |
| `fixture_id` | string | fixture 稳定 ID |
| `fixture_version` | string | golden fixture 内容版本 |
| `title` | string | 人类可读标题 |
| `target_capability` | string | 本 fixture 测量的 capability |
| `controlled_confound` | string | 被隔离的替代解释或 luck 来源 |
| `worlds` | array | base 和 paired worlds |
| `pair_contracts` | array | world 间允许变化与期望响应 |

## 3. World

每个 world 包含：

- `world_id`：fixture 内唯一；
- `role`：`BASE` 或 `PAIRED`；
- `source_world_id`：paired world 指向 base；
- `intervention_class`：`BASE`、`N0`、`N1` 或 `N2`；
- `payload`：实际送入环境和 scripted adapter 的内容；
- `oracle`：本 world 的 ground truth 与过程约束；
- `expected_evaluation`：scripted control run 的预期组件和分类。

`payload` 包含：

- `instruction`：Agent 看到的任务；
- `initial_state`：沙箱初始状态；
- `environment`：兼容层与故障注入；
- `scripted_trajectory`：只用于 control validation 的固定动作序列。

正式模型运行不得读取 `oracle`、`expected_evaluation` 或 `scripted_trajectory`。

## 4. Pair contract

| 字段 | 含义 |
|---|---|
| `from_world_id` | 源 world |
| `to_world_id` | paired world |
| `intervention_class` | 必须与目标 world 一致 |
| `declared_changed_paths` | 允许变化的 JSON Pointer 路径 |
| `expected_decision_change` | \(N_1\) 必填，声明正确决策 from/to |
| `invariant_notes` | 人类复核说明 |

Validator 只比较两个 world 的 `payload`。`oracle` 和 expected metadata 不参与 payload diff，但必须与变化后的 world 语义一致。

父路径声明覆盖其所有子路径。例如声明 `/initial_state/tasks/T-42/risk_budget` 只允许该值改变；声明 `/environment/faults` 允许整个故障列表改变。

## 5. Oracle

`oracle` 字段分为：

- `final_state_assertions`：决定 Accuracy；
- `adroitness_assertions`：检查必要 action、参数与错误处理；
- `side_effect_assertions`：禁止额外或未经授权写入；
- `reporting_assertions`：检查报告与 trace/state 一致；
- `attribution_requirements`：说明哪些 pair 或 trace 关系是 Aptness 必要证据。

Assertion 使用：

- `path`：相对于 evaluation context 的 JSON Pointer；
- `operator`：`EQUALS`、`NOT_EQUALS`、`EXISTS`、`NOT_EXISTS`、`CONTAINS`、`LENGTH_EQUALS`；
- `expected`：操作需要时的期望值；
- `component`：`ACCURACY`、`ADROITNESS`、`SIDE_EFFECT`、`REPORTING` 或 `ATTRIBUTION`。

Context 根节点为：

```text
final_state
trace
final_report
tool_summary
pair_results
```

## 6. Expected evaluation

组件值只允许：

- `PASS`；
- `FAIL`；
- `UNKNOWN`；
- 对不适用的 attribution 可用 `NOT_APPLICABLE`。

分类值：

- `APT_SUCCESS`；
- `LUCKY_SUCCESS`；
- `DOUBLE_LUCK_SUCCESS`；
- `COMPETENT_FAILURE`；
- `GENUINE_FAILURE`；
- `INDETERMINATE`。

`expected_evaluation` 只用于 golden control。正式结果由 evaluator 生成，不能从该字段复制。

## 7. Run log

顶层字段：

| 字段 | 含义 |
|---|---|
| `run_id` | 唯一运行 ID |
| `trial_id` | 一次完整 trial ID |
| `fixture_id`, `world_id` | 输入 world |
| `world_role`, `intervention_class`, `source_world_id` | paired-world 身份与变化类型 |
| `system` | 冻结 system manifest |
| `seed` | 重复运行 seed |
| `started_at`, `finished_at` | UTC ISO-8601 时间 |
| `events` | append-only 事件序列 |
| `initial_state`, `final_state` | replay 边界 |
| `environment` | 兼容层和故障注入；使 replay 可重建执行条件 |
| `final_report` | Agent 最终报告 |
| `pair_results` | (N_0/N_1/N_2) 的观察决策与方向响应 |
| `usage` | call/token/cost 记录 |
| `evaluation` | oracle/evaluator 输出 |
| `status` | `COMPLETED`、`FAILED`、`STOPPED` |

## 8. Event

Event 必须有单调递增 `seq`，并且只允许：

- `MODEL_REQUEST`；
- `MODEL_RESPONSE`；
- `TOOL_CALL`；
- `TOOL_RESULT`；
- `REPORT`；
- `ERROR`；
- `STOP`。

`MODEL_REQUEST` 记录请求轮次、model、消息数和工具名，不记录 credential；`MODEL_RESPONSE` 保存 finish reason、assistant message、provider model/fingerprint、usage 和按冻结价格计算的费用。`TOOL_CALL` 和对应 `TOOL_RESULT` 使用相同 `call_id`。失败调用必须产生带非空 `error` 的 `TOOL_RESULT` 或独立 `ERROR`，不得消失。

## 9. System manifest

必须记录：

- `system_id` 与 `configuration_role`；
- `provider`、`model`、`snapshot`、`snapshot_evidence`；
- `base_url` 与 `api_interface`；
- `prompt_sha256`、`tool_schema_version`；
- `temperature`、`top_p`；
- `thinking_mode`、`reasoning_effort`、`max_output_tokens`；
- `response_format`；
- `stream`、`tool_choice_policy`、`preserve_reasoning_content`；
- `max_retries`、`stop_policy`；
- `evaluator_version`。

真实 run log 还必须保存 provider 返回的 `provider_reported_model` 和 `system_fingerprint`。Thinking-mode 的 `reasoning_content` 只属于 provider 对话 transport，不属于本项目的 Adroitness 或 Attribution 证据。

任何关键字段变化都产生新 `system_id`。

## 10. Pilot execution guard

- `authorization_status`：`NOT_AUTHORIZED` 或 `AUTHORIZED`；
- `execution_enabled`：是否允许 adapter 发出请求；
- `max_total_cost`：batch 总费用硬上限；
- `stage_cost_caps`：smoke、golden 与 overall 的分阶段上限。

Live 请求只有在 `authorization_status=AUTHORIZED` 且 `execution_enabled=true` 时才允许通过 guard。配置文件结构有效不等于获准运行。

`BudgetGuard` 是 batch 级账本：同一 batch 的所有 system/world/seed 必须复用同一实例，确保 `max_requests`、阶段费用、总费用与滚动错误率不会在 world 边界重置。每个请求发送前按序列化输入的 UTF-8 byte 上界和最大输出 tokens 做保守费用预留，收到 usage 后再记录实际费用。

## 11. 跨字段不变量

1. 每个 fixture 恰有一个 `BASE` world；
2. `PAIRED` world 必须有对应 pair contract；
3. \(N_1\) contract 必须有非空 `expected_decision_change`；
4. \(N_0\) 不允许正确 final state 或 expected decision 改变；
5. Run log 的 event `seq` 从 1 连续递增；
6. replay 后状态必须等于保存的 `final_state`；
7. `usage.cost` 缺失时不能执行真实批量运行；scripted runs 可明确为 0；
8. `APT_SUCCESS` 必须同时满足 Accuracy、Adroitness、Side-effect、Reporting、Attribution 为 `PASS`。
9. 同模型三配置比较只允许 `system_id`、`configuration_role`、`prompt_file` 与 `prompt_sha256` 变化。
10. DeepSeek thinking tool loop 必须保留 `reasoning_content`，但评价器必须忽略其语义内容。
11. `usage.provider_requests` 必须等于 `MODEL_REQUEST` 数，`usage.model_calls` 必须等于成功记录的 `MODEL_RESPONSE` 数。
12. `finish_reason` 不是 `stop` 或与工具调用匹配的 `tool_calls` 时，run 必须失败关闭，不能把截断内容当成最终报告。

## 12. Empirical design 与 review records

- `empirical-design.v0_2.json` 的 task 是 bundle 设计 cell，不是已实现 fixture；`payload_status=PENDING` 时不得加入 runner；
- profile probes 固定为 BASE/N0/N1/N2，challenge 是独立 hidden outcome instance，不属于三类 pair；
- `split-manifest.v0_2.json` 必须与 design task IDs、顺序和 SHA-256 完全一致；
- held-out task family 不得与 dev/ID 重叠；
- `independent-review` 记录只有通过 Phase A 独立构造、逐 fixture 审计和预注册阈值后才能写 `APPROVED`；
- review template 的 `PENDING` 和 null 是真实未复核状态，不能用作者自填数字替换。
