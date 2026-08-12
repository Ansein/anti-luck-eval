# 配置状态

## 已冻结的本地 control

- `system.scripted.json` 与 `pilot.scripted.json`：本地确定性 control，可由 `make verify` 复现。
- `split-manifest.v0_1.json`：目前只冻结六个 control fixtures；经验性 dev/ID/held-out 集仍为空。
- `analysis-manifest.v0_1.json`：冻结第一版输出维度和主要分析方向，不代表假设已经检验。
- `empirical-design.v0_2.json` 与 `split-manifest.v0_2.json`：冻结 20 个 task bundles 的 4/8/8 抽样框，payload 仍为 `PENDING`。
- `analysis-manifest.v0_2.json`：冻结 H1/H2 主比较、±0.10 margin、10,000 次 task-cluster bootstrap 和 held-out Brier gate。
- `review-thresholds.v0_1.json`：冻结独立复核的 operational gate。

## DeepSeek V4 Flash 三配置

`pilot.deepseek-v4-flash.json` 引用三份 system config：

| role | 文件 | 唯一预期变化 |
|---|---|---|
| `BASELINE` | `system.deepseek-v4-flash.baseline.json` | 最小任务执行 prompt |
| `EVIDENCE_CHECK` | `system.deepseek-v4-flash.evidence.json` | 强制读取关键证据并核验结果 |
| `RECOVERY` | `system.deepseek-v4-flash.recovery.json` | evidence 规则加 retry/safe-stop |

三者共同冻结：

- model：`deepseek-v4-flash`；
- base URL：`https://api.deepseek.com`；
- thinking：`enabled`，`reasoning_effort=high`；
- `temperature=0`、`top_p=1` 作为跨配置 manifest 不变量保存；provider 明确说明 thinking 模式会忽略二者，因此 adapter 不发送它们；
- `max_output_tokens=4096`，并固定 `response_format=json_object`；
- 非流式 OpenAI Chat Completions 接口；
- thinking tool loop 中不发送 `tool_choice`，并原样保留 provider 的 `reasoning_content` 作为 transport state；
- credential 只从 `DEEPSEEK_API_KEY` 环境变量读取；
- 总费用上限 20 美元，阶段上限依次为 1/5/20 美元。

`src/anti_luck_eval/deepseek_adapter.py` 已实现真实 HTTP transport、thinking tool loop、结构化日志和费用核算，但当前只通过 mock transport 验证。它不会自动读取 `.env` 文件；未来获准运行时，调用者需先把 `DEEPSEEK_API_KEY` 注入当前进程环境。

官方核验来源（检查日期：2026-08-12）：

- 模型 ID 与价格：<https://api-docs.deepseek.com/quick_start/pricing/>；
- thinking 参数与多轮 tool-call 传递：<https://api-docs.deepseek.com/zh-cn/guides/thinking_mode>；
- Chat Completions 字段：<https://api-docs.deepseek.com/api/create-chat-completion>。

DeepSeek API 使用滚动 alias，配置中的 `snapshot` 不是不可变权重哈希。每个真实请求必须保存 provider 返回的 `response.model` 和 `system_fingerprint`，发现漂移即停止 batch。

## 禁止误运行

当前 live pilot 明确为：

```json
"authorization_status": "NOT_AUTHORIZED",
"execution_enabled": false
```

因此 `BudgetGuard.before_request()` 会拒绝任何真实调用。用户以后若决定运行，应复制为新的 batch config，经单独授权后再改变这两个字段；不得修改并覆盖当前未授权配置。

当前文件仍是 350-request control/smoke batch。完整 empirical design 为 1,500 trials，不能用该 cap 完成；不得仅因为抽样框已冻结就提高请求上限或启动执行。

`.env.example` 只给出变量名，真实 key 不得写入仓库。`templates/` 仍是通用结构样例，不是可运行配置。
