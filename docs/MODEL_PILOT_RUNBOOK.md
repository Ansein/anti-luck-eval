# Model Pilot Runbook

本手册只规定 M4 的安全运行顺序。DeepSeek V4 Flash、live adapter 和 20 美元硬上限已写入项目，但当前未获得运行授权，只允许 scripted、example 和 mock test。

## 1. 运行前检查

- `make verify` 全部通过；
- golden fixture 版本已冻结；
- system manifest 的所有字段非占位符；
- prompt 内容已保存，SHA-256 与 manifest 一致；
- adapter 在读取 credential 前再次核验 provider/model/base URL、tool schema、prompt 路径和 prompt SHA-256；
- credentials 只通过环境变量或本地未跟踪配置注入；
- `max_total_cost` 为用户确认的正数；
- `authorization_status=AUTHORIZED` 且 `execution_enabled=true`，并对应一次新的明确用户授权；
- `max_requests`、错误率和 kill switch 已配置；
- 一个 batch 必须复用同一个 `BudgetGuard`，不得为每个 world 重置请求、费用或滚动错误账本；
- analysis 与 split manifest 已冻结，SHA-256 与 pilot config 一致；
- `docs/INDEPENDENT_REVIEW_PROTOCOL.md` 的真实复核记录通过预注册 gate；
- 输出目录为空或使用新的 run batch ID。

用户已报告真实 Key 写入本地 `.env`；项目没有读取或验证其值，adapter 也不会自动解析 `.env`。未来获得明确运行授权后，应在当前 shell 中显式加载：

```bash
set -a
source .env
set +a
```

只检查 `DEEPSEEK_API_KEY` 是否存在，不得打印其值。

## 2. 执行顺序

1. `scripted` adapter 跑六个 fixtures；
2. 每个真实配置只跑一个 base world 的单次 smoke test；
3. 人工检查日志、费用和 tool calls；
4. 每个配置跑六个 fixtures，每 world 1 次；
5. 通过完整性检查后扩展到每 world 5 次；
6. control gate 通过后才生成约 20 个正式 base tasks；
7. 先用 smoke usage 估计完整 1,500 trials 的 calls/tokens/cost；350-request pilot 不得直接扩展为全设计；
8. 只有成本投影与新 execution plan 单独获准后，才按 4/8/8 split 运行；
9. 只用 `docs/ANALYSIS_PLAN.md` v0.2 中的主要分析生成结果。

## 3. 中止与恢复

立即中止：

- 达到费用或请求上限；
- 日志 schema 失败；
- prompt/tool schema/model snapshot 漂移；
- provider 返回的 `response.model` 或 `system_fingerprint` 在 batch 内漂移；
- 最近 20 请求 provider/system error rate > 20%；
- fixture/oracle 被发现存在实质错误；
- 用户触发 kill switch。

中止后不得覆盖原 batch。修复后使用新 batch ID，并在分析中说明前一批为何停止。

## 4. 凭据与输出

- 不把 API key、cookie、token 或原始秘密写入配置、日志和报表；
- 运行配置只记录环境变量名，不记录值；
- DeepSeek credential 环境变量名固定为 `DEEPSEEK_API_KEY`；
- 原始日志 append-only；
- 派生结果必须能追溯到 run IDs；
- 对外分享前检查用户数据和 provider policy。

## 5. 当前阻塞项

- 当前 live config 明确未授权且禁用；
- 用户报告 Key 已写入 `.env`，但尚未验证能否在运行进程中读取；
- 尚无第二研究者复核 golden fixtures。
- 20-bundle 抽样框和统计参数已冻结，但可执行 payload/oracle 与 hidden challenge 尚未生成。
- 完整经验设计至少 1,500 provider requests，当前 350-request control/smoke cap 不足；尚无新的 execution plan 或授权。

这些阻塞项不影响 M0–M3、live adapter 的 mock 验证或 dry-run example。
