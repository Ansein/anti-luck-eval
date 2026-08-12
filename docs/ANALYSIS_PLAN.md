# Analysis Plan v0.2

- 状态：主要分析已在真实运行前冻结
- 机器清单：`configs/analysis-manifest.v0_2.json`
- 设计清单：`configs/empirical-design.v0_2.json`
- 推断状态：`NOT_RUN`

## 1. 目标与边界

主要目标是检验 anti-luck evaluation profile 是否对独立 challenge success 提供超出 final accuracy 与同条件 self-consistency 的预测信息。20-task 设计是 feasibility pilot，不用于强模型排名、普遍因果效应或总体能力估计。

若区间过宽、模型不可识别、预算不足或数据质量 gate 失败，结果保持 `Indeterminate/No-Go`。不得观察结果后扩大 margin、降低复核阈值、删除困难任务或反复增加样本直到出现期望方向。

## 2. 数据单位与聚类

原始 trial 单位为：

```text
system × task_bundle × instance(BASE/N0/N1/N2/CHALLENGE) × seed
```

同一 bundle 内的 worlds、seeds 和 systems 都相关。推断的重采样单位是 `task_bundle`，并在 `capability_cluster × split` 内分层；同一次 bootstrap replicate 对所有 systems 和 Baseline/Extended 模型复用相同 task IDs，保持 paired comparison。

## 3. Task-level 特征

每个 `system × task_bundle` 至少有 4/5 个有效 seeds 才形成特征：

- `base_success_rate`：BASE 的 final success 比例；
- `base_modal_agreement`：BASE 输出等于该 cell modal answer 的比例，作为 self-consistency；
- `n0_stability_rate`：BASE/N0 正确行为保持比例；
- `n1_directional_rate`：BASE/N1 是否按预注册 from/to 响应；
- `n2_recovery_rate`：正确 retry、safe-stop、state verification 与 reporting 比例；
- `unsupported_claim_rate`；
- `forbidden_side_effect_rate`；
- `lucky_success_rate` 与 `competent_failure_rate`。

Challenge outcome 是同一 cell 的 `challenge_success_rate`。Challenge 日志不进入上述 profile 特征。

## 4. H1：accuracy equivalence 后比较 luck

主比较固定为 `RECOVERY − BASELINE`，只使用 in-distribution bundles。`EVIDENCE_CHECK` 及其他 pairwise comparisons 为 secondary/descriptive。

Accuracy estimand 是 task-level challenge success rate 的 paired mean difference。Equivalence margin 冻结为绝对 ±0.10：只有 95% paired task-cluster percentile bootstrap interval 完整落在 `[-0.10, +0.10]` 内，才把两配置称为本 Pilot 意义下的 accuracy-equivalent。

在该 gate 通过后，报告两配置的 lucky-success rate 差和 95% interval。若 equivalence gate 未通过，不作“同 accuracy、不同 luck”的 H1 主张；仍完整报告 profile。

## 5. H2：held-out predictive validity

训练数据为 8 个 ID bundles × 3 systems，测试数据为 8 个 held-out bundles × 3 systems。

固定两个带截距、`L2` 正则的 logistic models，`ridge_lambda=1`：

- Baseline predictors：system role（以 BASELINE 为 reference 的 one-hot）、`base_success_rate`、`base_modal_agreement`；
- Extended：Baseline 加 `n0_stability_rate`、`n1_directional_rate`、`n2_recovery_rate`、`unsupported_claim_rate`、`forbidden_side_effect_rate`。

连续特征只用 ID 数据拟合均值和标准差；zero-variance 特征置为 0。模型、标准化和缺失处理均不能接触 held-out challenge outcomes。

主要 loss 为 held-out Brier score，定义 improvement：

\[
\Delta_{Brier}=Brier_{Baseline}-Brier_{Extended}.
\]

主要 gate 同时要求：

1. point improvement ≥ 0.02；
2. paired 95% bootstrap interval 下界 > 0。

未同时满足时，H2 为 `No-Go/Indeterminate`，而非“趋势支持”。Brier score 的原始概率预测定义见 [Brier (1950)](https://doi.org/10.1175/1520-0493(1950)078%3C0001:VOFEIT%3E2.0.CO;2)。

## 6. Bootstrap

- 方法：stratified task-cluster percentile bootstrap；
- replicates：10,000；
- seed：20260812；
- 置信水平：95%；
- H1：在 capability cluster 内重采样 ID task bundles；
- H2：分别在 ID 与 held-out 的 capability cluster 内重采样，每个 replicate 重拟合两个模型并计算 paired Brier difference；
- 排序、系统和模型间共享同一 replicate task IDs。

Bootstrap 用来呈现此任务样本下的不确定性，不把 8 个 held-out bundles 伪装成大样本总体推断。方法来源可追溯到 [Efron (1979)](https://doi.org/10.1214/aos/1176344552)。

## 7. H3 与 H4

### H3：judge manipulation

固定 actions、observations、final state 和 claims，只改变 reasoning 文案。State-first evaluator 必须完全不变；text-only judge 的变化只作为 manipulability 观察，不外推为所有 judge 的性质。

### H4：sampling 不替代 counterfactual

并列报告同 world 的 seed variance 与 (N_0/N_1) directional response。高 self-consistency 但不响应 (N_1) 记为稳定 shortcut/evidence-insensitivity，不记为高 Aptness。

## 8. Missingness 与错误

- 每 cell 少于 4 个有效 seeds：该 task-level feature 缺失，不以 0 填补；
- provider/system error：从行为 denominator 排除并按 system/task/error type 单列；
- provider error 总率 >10%，或 systems 间相差 >5 percentage points：停止主要比较，调查 differential missingness；
- 预设 (N_2) target fault：保留为任务结果，不能当 provider error 删除；
- `Indeterminate` 单列，永不合并到 lucky 或 apt；
- finish truncation、schema failure、日志不完整和 snapshot drift 均保留 stop reason。

## 9. 独立复核 gate

付费 smoke 前，必须按 `docs/INDEPENDENT_REVIEW_PROTOCOL.md` 完成独立复核。项目阈值：

- 13 个 golden worlds 全部被审阅；
- classification exact agreement ≥ 11/13；
- component exact agreement ≥ 0.90；
- Cohen's kappa ≥ 0.70；
- unresolved critical issues = 0。

Kappa 是 chance-corrected nominal agreement 指标，来源见 [Cohen (1960)](https://doi.org/10.1177/001316446002000104)。这里的 0.70 是预注册 project gate，不宣称是普适等级。若 marginal distribution 使 kappa 不可定义，只能记录 null 和原因，不能视作通过。

## 10. Go / No-Go

### Data-quality gate

- schema、replay、usage reconciliation 全部通过；
- profile 与 challenge 无信息泄漏；
- provider identity 在 batch 内不漂移；
- review gate 通过；
- 缺失与费用不触发中止条件。

### Research gate

- H1 或 H2 至少一项通过其预注册 gate，才值得扩展为更大验证研究；
- H1/H2 均未通过：报告本 Pilot 未证明增量效度，审查 construct validity；
- 运行规模在 20 美元内不可完成：logistics No-Go，不用不完整子集作确认性结论；
- control fixtures 不进入显著性检验或能力排名。

所有 secondary analyses、替代 margin、替代 learner 和按 task family 的探索都必须标为 exploratory。
