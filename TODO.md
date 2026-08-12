# TODO

最近更新：2026-08-12

## 维护规则

本文件只保留最近一小段时间的已完成工作、当前状态和接下来可执行的计划。项目全历史不在这里累积；已完成项必须有文件或命令证据。

## 近期已完成

- 2026-08-12：实现 DeepSeek V4 Flash live adapter、thinking tool loop、JSON Output、usage/费用/fingerprint 日志和失败关闭；配置仍未授权，没有真实调用。
- 2026-08-12：冻结 20 个 empirical task bundles 的 4 dev / 8 ID / 8 held-out 抽样框；每个 bundle 规划 BASE/N0/N1/N2 probes 与独立 hidden challenge。
- 2026-08-12：冻结 H1 `RECOVERY vs BASELINE`、±0.10 equivalence margin、10,000 次 task-cluster bootstrap 和 H2 held-out Brier gate。
- 2026-08-12：建立独立复核协议、13-world 原始标注表、issue records、复核阈值和可复算 agreement/kappa 的 CLI。
- 2026-08-11：完成 6 个 golden fixtures/13 worlds、确定性沙箱、oracle、replay、分析汇总和 scripted control artifacts。

## 当前状态

| 工作面 | 当前状态 | 证据 |
|---|---|---|
| M0 Protocol | v0.1 已冻结；复核协议可交付，尚无真实复核记录 | `docs/PILOT_PROTOCOL.md`、`docs/INDEPENDENT_REVIEW_PROTOCOL.md` |
| M1 Contracts | control、run、system、pilot、empirical design、split、analysis 和 review contracts 已接入验证 | `schemas/`、`make verify` |
| M2 Golden controls | 6 fixtures/13 worlds 已冻结；第二研究者仍为 `PENDING` | `fixtures/control/` |
| M3 Harness | 离线 control 与 adapter guard 已完成 | `src/anti_luck_eval/`、46 项测试 |
| M4A Study design | 20-bundle 抽样框和主要统计已冻结；payload/oracle 尚未实现 | `configs/empirical-design.v0_2.json`、`docs/ANALYSIS_PLAN.md` |
| M4B Execution | live 禁用；350-request cap 只够 control/smoke，不足完整 1,500-trial design | `configs/pilot.deepseek-v4-flash.json` |
| 实证结果 | 尚无 | 当前 artifacts 仍只有 scripted controls |

## 待实施

### 独立复核

- [ ] 由真实复核人按 Phase A 只依据 protocol 独立构造 BASE/N0/N1/N2；封存前不得查看 golden cases。
- [ ] 复核人填写 13 个 `world_reviews` 原始标签、issues 和 fixture decisions。
- [ ] 用 `review-stats` 复算 summary；处理所有 `CHANGES_REQUESTED`，不得由作者代签 `APPROVED`。

### Empirical payloads

- [x] 冻结 4 capability clusters、20 bundle IDs、4/8/8 split、五个 seeds 与随机化规则。
- [ ] 先实现 4 个 dev profile fixtures 和 4 个独立 challenge instances；全部使用程序化 oracle。
- [ ] 通过 dev 检查后实现 8 个 ID bundles，冻结 feature code 和 analysis code。
- [ ] 最后实现并封存 8 个 held-out bundles；challenge outcome 在冻结前不可见。
- [ ] 将所有 payload/oracle 文件和 SHA-256 写入下一版 split manifest，再把 design status 改为 `PAYLOADS_FROZEN`。

### Statistics 与执行

- [x] 冻结 H1/H2 主比较、margin、bootstrap、seed、missingness、review gate 和 Go/No-Go。
- [ ] 实现 task-level feature extraction、stratified cluster bootstrap、L2 logistic models 和 paired Brier comparison。
- [ ] 独立复核和 dev payload gate 通过后，再由用户决定是否授权一个 base world × 三配置的付费 smoke。
- [ ] 用 smoke usage 对完整设计作盲化 calls/tokens/cost 投影；若 20 美元内不可完成，记录 logistics `No-Go`，不得静默删减确认性设计。

## 下一步

1. 把 `reviews/README.md` 和 `docs/INDEPENDENT_REVIEW_PROTOCOL.md` 交给独立复核人。
2. 本地实现 `emp-dev-01` 至 `emp-dev-04` 的 draft payload/oracle 与 challenge contract，不启动 API。
3. 在 review 与 dev gate 都通过前，保持 `NOT_AUTHORIZED`、`execution_enabled=false`。
