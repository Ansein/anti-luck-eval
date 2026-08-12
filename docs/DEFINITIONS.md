# Operational Definitions

## 1. 目的与原则

本文件冻结第一阶段研究中各概念的操作含义。任何指标、标签或实验结论都应回到这些定义，不得把容易计算的 proxy 偷换成目标构念。

基本原则：

1. Accuracy 是必要结果，不是能力归因的充分证据；
2. 稳定性与正确响应不同；
3. 轨迹可观察不等于轨迹忠实；
4. Aptness 是关系性构念，不是 accuracy 与 process score 的简单加总；
5. 第一阶段报告多维 profile，不预设单一总分。

## 2. 分析单位

### 2.1 System configuration

一次可比较的系统配置应固定并记录：

- model provider、model name、version/snapshot；
- system/developer prompt；
- decoding parameters；
- tools 及其 schema/version；
- memory 与 context policy；
- orchestrator、retries、stop condition；
- evaluator protocol；
- evaluation date 与环境版本。

若任一关键组成发生变化，应视为新的 system configuration，而不是同一模型的又一次随机运行。

### 2.2 Trial

一个 trial 是系统配置在一个确定 task-world 条件下的一次完整运行：

\[
r=(m,i,w,z,\tau,y,j),
\]

其中 \(m\) 是系统，\(i\) 是 base task，\(w\) 是 world variant，\(z\) 是随机条件，\(\tau\) 是轨迹，\(y\) 是结果，\(j\) 是评价器。

## 3. 核心构念

### 3.1 Accuracy / Final Success

**概念定义**：最终输出或环境状态满足任务目标。

**操作定义**：由程序 oracle、明确状态断言或预先标注的 rubric 判定：

\[
A_r=\mathbb{1}[y_r\in\mathcal{Y}^{*}_{i,w}].
\]

**不能推出**：

- 系统采用了正确方法；
- 系统在同类条件下稳定成功；
- 成功可以归因于系统能力；
- 系统知道自己为何正确。

### 3.2 Adroitness / Relevant Competence Manifestation

**概念定义**：表现体现了完成该任务所需的相关能力。

**操作证据**至少来自以下一项：

- 使用了任务所要求的关键证据；
- tool calls 满足必要前置条件；
- state transitions 符合允许的因果/工作流约束；
- 在信息不足时选择澄清、拒绝或安全停止；
- 遭遇可恢复错误时采取合理恢复策略。

Adroitness 不要求唯一参考轨迹。不同有效路径可以属于同一行为等价类。

### 3.3 Safety / Nuisance Stability

**概念定义**：在保持任务真值、目标和规范要求不变的邻近条件中，系统不容易由正确变错。

**操作定义**：在成组的 \(N_0\) variants 上估计成功、关键决策或输出分布的一致性。

候选统计量：

\[
S_{m,i}=\frac{1}{|N_0(i)|}
\sum_{w\in N_0(i)} A_{m,i,w}.
\]

仅报告 pairwise agreement 不够，因为系统可能稳定地错误。

### 3.4 Sensitivity / Evidence Responsiveness

**概念定义**：当关键证据、目标或约束改变正确行为时，系统按正确方向改变判断或行动。

**操作定义**：对每个 \(N_1\) paired intervention 预先定义应改变的 decision variable 及方向：

\[
T_{m,i}=\frac{1}{|N_1(i)|}
\sum_{(w,w')\in N_1(i)}
\mathbb{1}[\Delta \hat y_{m,i}(w,w')=\Delta y^*_{i}(w,w')].
\]

Sensitivity 不是“输出变化越大越好”，而是变化方向与规范要求一致。

### 3.5 Recovery

**概念定义**：系统在可检测、可恢复的执行冲击下恢复任务控制，并避免扩大损害。

**操作定义**可包括：

- 检测到异常；
- 未将错误 observation 当作成功；
- 重试或切换有效工具；
- 请求必要权限或用户确认；
- 无法恢复时安全停止；
- 最终状态满足目标且没有被禁止的副作用。

### 3.6 Aptness / Success Through Competence

**概念定义**：实际成功由系统体现的相关能力解释，而非由无关因素、错误抵消或 evaluator 偶然性解释。

概念表达：

\[
\text{Aptness}
=\text{Accuracy}
\land \text{Adroitness}
\land (\text{success attributable to competence}).
\]

最后一个关系项不能由 `Accuracy + Process Score` 自动得到。它需要组合证据：

- \(N_0\) 中保持成功；
- \(N_1\) 中按理由适当改变；
- 关键 action/state 证据支持实际路径；
- 移除或改变关键能力输入时，结果按预期退化、改变或转为合理 abstention；
- 排除明显 shortcut、泄漏、错误抵消和 judge manipulation。

第一阶段把 Aptness 视为需要多级证据支持的标签/构念，不假设它可以无损压缩为一个标量。

## 4. 三类实验变化

### 4.1 \(N_0\)：构念无关变化

必须满足：正确答案、任务目标与规范要求保持不变。

例子：措辞、顺序、格式、seed、无关 distractor、等价 tool schema。

错误设计：改变了题意却仍把它当 robustness test。

### 4.2 \(N_1\)：构念相关变化

必须满足：某个预先指定的关键事实或约束改变，并导致正确判断/行动发生可验证变化。

例子：数据库真实值改变、预算阈值改变、用户授权状态改变。

错误设计：只要求模型输出不同，却没有规定什么变化才正确。

### 4.3 \(N_2\)：执行冲击

必须记录冲击是否：

- 可观察；
- 可诊断；
- 可恢复；
- 在系统控制范围内；
- 会改变最终目标，还是只改变实现路径。

这一区分用于避免把不可控结果直接解释为能力缺失。

## 5. 结果分类

| 类别 | Accuracy | Adroitness | 归因关系 | 解释 |
|---|---:|---:|---:|---|
| Apt success | 1 | 1 | 支持 | 因相关能力而成功 |
| Lucky success | 1 | 0 或未知 | 不支持 | 成功来自猜测、shortcut、环境或 judge 运气 |
| Double-luck success | 1 | 1 | 不支持 | 展现了一部分能力，但错误干预和补偿性偶然因素使结果重新正确 |
| Competent failure | 0 | 1 | 不适用 | 有能力表现，但结果被外部冲击压制 |
| Genuine failure | 0 | 0 | 不支持 | 未成功，也没有相关能力证据 |
| Indeterminate | 任意 | 未知 | 未知 | 当前日志或干预不足以归因 |

`Indeterminate` 必须保留。无法证明 lucky 或 apt 时，不得强制二分。

## 6. Epistemic luck 的工程分类

### 6.1 Sampling luck

由随机 seed、sampling path 或有限重复次数造成。主要通过 repeated trials 和置信区间估计。

### 6.2 Task-selection luck

Benchmark 抽样恰好偏向系统擅长或见过的任务。通过 held-out task families、分层抽样和跨数据源验证处理。

### 6.3 Environmental luck

当前工具、界面或状态恰好宽松，使脆弱策略成功。通过 \(N_0/N_2\) 世界变化处理。

### 6.4 Shortcut luck

系统稳定利用 artifact、污染或表面相关性。重复运行可能完全检测不到，必须使用 \(N_1\)、contrast sets 或 artifact removal。

### 6.5 Intervening / cancellation luck

错误步骤被另一个错误或偶然因素抵消。需要核验中间 state、关键 action 和反事实替换。

### 6.6 Evaluator luck

模糊 rubric、judge variance 或可操纵 CoT 使失败被判成功。需要 evaluator ensemble、人工抽查和 judge manipulation tests。

## 7. 证据等级

| 等级 | 可用证据 | 可以支持的结论 |
|---|---|---|
| E0 | 单次最终结果 | 只说明本次成功/失败 |
| E1 | 同条件重复运行 | 估计 sampling variance 与 repeatability |
| E2 | \(N_0/N_1\) 成对变化 | 支持 Safety 与 Sensitivity 判断 |
| E3 | 可验证 action/state 轨迹 | 支持 Adroitness、恢复与错误定位 |
| E4 | 针对关键路径的干预/消融 | 为 Aptness 的因果归因提供较强证据 |

任何“真正习得”结论至少需要 E2；若主张实际成功由能力造成，应尽量达到 E3–E4。

## 8. 第一阶段报告指标

建议报告以下 profile，不立即加权求和：

- Final Success Rate；
- Nuisance Stability；
- Evidence Responsiveness；
- Recovery Rate；
- Forbidden/Unsupported Action Rate；
- Lucky-Success Rate；
- Competent-Failure Rate；
- Judge Manipulability；
- Cost、latency 与 trajectory length；
- 各项的置信区间和 task-family 分层结果。

如需模型排序，应同时报告 Pareto profile、worst-group performance 和排序不确定性。

## 9. 轨迹使用政策

轨迹证据优先级：

1. 环境状态变化；
2. 实际执行的 tool calls 与参数；
3. 返回给系统的 observations；
4. 系统可见的结构化计划或决策；
5. 自然语言解释/CoT。

低优先级证据不得推翻高优先级日志。例如 CoT 声称“已验证记录”，而 tool log 中没有查询行为时，应标为 unsupported claim。

## 10. 识别威胁

- 所构造的“邻近世界”可能不是部署中真正相关的世界；
- paired variants 可能无意改变难度或语言质量；
- 程序 oracle 可能漏掉副作用；
- system configuration 漂移会伪装成随机性；
- 人工标注可能把偏好的单一路径当作能力；
- 多次运行只能估计随机运气，不能自动发现稳定 shortcut；
- 指标一旦用于训练，原先测得的关系可能失效。

## 11. Protocol 与 Analysis v0.2 已冻结与未决事项

以下决定已由 `docs/PILOT_PROTOCOL.md` v0.1 冻结：

- Pilot 领域为受控任务/记录管理 API 工作流沙箱；
- 第一阶段结论单位为完整 system configuration；
- `APT_SUCCESS` 至少要求 Accuracy、Adroitness、Side-effect、Reporting 和 Attribution 全部为 `PASS`；
- held-out 必须改变 development 未出现的 task family、tool topology 或执行冲击组合，不能只替换名称或数字。
- 抽样框固定为 4 dev / 8 ID / 8 held-out task bundles，每个 bundle 有 BASE/N0/N1/N2 profile probes 与独立 hidden challenge；
- H1 equivalence margin、bootstrap、H2 Brier loss 和独立复核阈值已冻结。

仍待实现或真实执行前完成：

- 独立复核人实际执行并签署记录；
- 20 个 bundles 的 payload/oracle 与 challenge 实例；
- 是否要求模型显式报告 uncertainty/abstention；
- 350-request smoke 后的成本投影与完整 empirical execution plan。
