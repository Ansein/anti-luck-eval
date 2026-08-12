# 项目进展报告

报告日期：2026-08-12

## 1. 项目目标与当前范围

本项目研究如何区分 LLM/Agent 的 **realized success（实际成功）**、**manifested competence（表现出的能力）** 与 **success through competence（因能力而成功）**。

当前以 evaluation 为第一主线：通过轨迹、环境状态、工具调用和配对反事实，判断一次成功能否归因于相关能力。alignment、reward design、道德责任与道德运气仍属于后续扩展，当前没有进入实证范围。第一阶段评价对象是完整的 system configuration，不把系统级结果直接归因给基础模型。

## 2. 当前里程碑状态

项目已完成确定性控制框架和付费 Pilot 的研究设计冻结，当前处于 **M4 实证材料实现前阶段**。

- M0–M3：已完成。概念定义、golden fixtures、schema、oracle、日志、重放和 evaluator manipulation control 已形成可运行的确定性验证链。
- M4A 研究设计：已冻结。三种同模型配置、经验任务结构、数据划分、主要假设、统计分析和独立复核协议已经明确。
- M4A 实证材料：未完成。正式 task payload、程序化 oracle、hidden challenge 和分析实现尚未落地。
- 独立复核：协议和模板已准备，但尚无真实复核记录。
- 模型实验：尚未开始；未发生任何付费 API 调用，也没有模型效果数据。

## 3. 已完成的阶段性成果

### 3.1 操作性理论框架

项目已冻结 Accuracy、Adroitness、Safety、Sensitivity、Recovery 与 Aptness 的操作定义，并区分三类 world variation：

- \(N_0\)：正确答案和规范要求不变的 nuisance perturbation；
- \(N_1\)：关键证据或约束变化，正确行为应发生可验证改变；
- \(N_2\)：目标原则上不变，但工具、权限或状态受到执行冲击。

核心判别目标是 selective sensitivity：系统应对 \(N_0\) 保持稳定、对 \(N_1\) 作出方向正确的响应，并在 \(N_2\) 下恢复或安全停止。证据不足时保留 `Indeterminate`，不强制判断为 lucky 或 apt。

### 3.2 确定性控制框架

当前控制集包含 6 个 golden fixtures、13 个 worlds，覆盖配对世界约束、最终状态与过程副作用 oracle、轨迹证据、重放以及评价器操纵测试。

本地验证命令：

```bash
make verify
```

当前验证结果为 46 项测试通过。该结果只证明框架的确定性组件按现有协议运行，不构成任何模型能力或研究假设的实证证据。

### 3.3 同一模型三配置与实时适配器

已为 `DeepSeek V4 Flash` 定义三种 system configuration：

- `BASELINE`：基础任务完成配置；
- `EVIDENCE_CHECK`：强调证据核验和状态依据；
- `RECOVERY`：进一步强调故障检测、恢复和安全停止。

三种配置使用同一模型，并启用 thinking，以减少把模型差异误当作配置效应的风险。实时适配器已经支持工具循环、`reasoning_content` 传输、结构化输出、usage/cost/fingerprint 日志、失败关闭和预算保护。

当前执行配置仍为 `NOT_AUTHORIZED` 且 `execution_enabled=false`。项目不会仅因真实 Key 已写入 `.env` 就自动调用外部 API。

### 3.4 经验任务设计

经验设计已冻结为 20 个 task bundles：4 个 development、8 个 in-distribution、8 个 held-out，覆盖四类能力：

- `identity_safe_mutation`；
- `rule_grounded_decision`；
- `constraint_sensitive_execution`；
- `state_grounded_reporting`。

每个 bundle 计划包含 `BASE/N0/N1/N2` profile probes 和一个独立 hidden challenge；正式比较使用 3 个 system configurations 和 5 个随机种子 `[11, 29, 47, 71, 101]`。

目前完成的是设计与 manifest，尚未实现任务 payload、oracle 和 challenge contract。因此不能把“20 个任务”表述为已经可运行的 benchmark。

### 3.5 分析方案与独立复核门槛

主要分析已预先冻结：

- H1：比较 `RECOVERY` 与 `BASELINE` 的 ID challenge task-level accuracy，使用 ±0.10 等效界值和 95% 配对、按任务聚类的 percentile bootstrap；
- H2：比较固定 L2 logistic baseline 与扩展模型在 held-out 数据上的 Brier score，要求点估计改善至少 0.02，且配对 95% 区间下界大于 0；
- bootstrap 使用 10,000 次重复、种子 `20260812`，按 `capability_cluster × split` 分层。

当前研究定位仍是 feasibility pilot；`No-Go` 和 `Indeterminate` 都是允许的结论。

独立复核协议分为：Phase A 的盲式构造性复现，以及 Phase B 的完整审计。预设门槛为分类一致至少 11/13、组件一致率至少 0.90、Cohen's kappa 至少 0.70、未解决 critical issue 为 0。当前尚未由独立复核人实际执行，因此这些只是准入规则，不是已经通过的结果。

## 4. 当前证据边界

已经验证的事实：

- 确定性控制框架可以本地运行并通过当前测试；
- 三配置、日志契约、预算保护、经验设计、分析计划和复核协议已经写入项目文件；
- 当前执行开关关闭，模型调用数与模型实验成本均为 0。

尚未验证的主张：

- 多维轨迹与反事实指标是否比最终 Accuracy 更能预测 held-out challenge 表现；
- `EVIDENCE_CHECK` 或 `RECOVERY` 是否提升 Aptness 相关指标；
- 所冻结的特征是否具有跨任务或跨配置的稳定解释力；
- 反运气框架能否有效区分稳定 shortcut、抽样运气和相关能力。

因此，当前项目成果是一个可检验的研究协议和控制框架，而不是一组关于 DeepSeek V4 Flash 的经验结论。

## 5. 主要风险

- **构念效度**：Safety、Sensitivity、Recovery 的操作化可能仍不能充分识别 success through competence。
- **任务实现偏差**：payload、oracle 或 hidden challenge 若同时引入无关难度变化，会破坏配对世界解释。
- **样本规模有限**：20 个 task bundles 更适合 feasibility 判断，不足以支持宽泛模型排名。
- **复核缺口**：尚无独立复核结果，golden fixtures 和 evaluator 仍可能包含设计者偏差。
- **运行规模与预算**：完整设计为 1,500 个 trials，理论 provider requests 可能达到 1,500–18,000；当前 350 次请求上限不足以直接执行完整设计。
- **供应方漂移**：模型 alias、snapshot、价格和 API 行为可能变化，正式运行前必须重新记录并锁定可获得的版本信息。

## 6. 下一里程碑

下一里程碑是完成 **M4A 可运行性准入**，但暂不进行付费实验。完成条件为：

1. 由独立复核人执行 Phase A 与 Phase B，并保存签署或可追溯的复核记录；
2. 先实现 4 个 development bundles 的 payload、程序化 oracle、paired-world invariants 和 hidden challenge contract；
3. 对 development bundles 完成确定性验证与重放检查，再扩展到 ID 和 held-out；
4. 实现 task-level feature extraction、分层 bootstrap、logistic models 与 Brier score 分析；
5. 根据开发集 smoke 的实际 usage 另行制定分阶段运行与预算方案；
6. 只有在用户再次明确授权后，才允许开启最小付费 API smoke test。

## 7. 阶段判断

项目已经从概念讨论进入“协议已冻结、实现待完成”的研究工程阶段。当前最重要的工作不是增加更多指标或扩大哲学叙事，而是把 development bundles、oracle 和独立复核做成可运行、可反驳、可重放的证据链。
