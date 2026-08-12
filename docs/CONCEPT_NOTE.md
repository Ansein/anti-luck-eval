# From Accuracy to Aptness

## 一项面向 LLM/Agent 能力归因的反运气评价研究

- 状态：研究构想初稿
- 日期：2026-08-09
- 第一阶段范围：Evaluation
- 后续扩展：Alignment、激励设计与责任归因

## 1. 一句话命题

最终准确率测量已经实现的成功，却不能单独识别该成功是否由系统的相关能力造成。本研究拟通过成对反事实干预，把 LLM/Agent 评价从“是否成功”推进到“是否因能力而成功”。

## 2. 问题背景

LLM 和 Agent 研究经常根据单次结果或平均 accuracy 推断模型已经“习得”推理、规划、工具使用或社会决策能力。但是一次可观察结果通常由多个因素共同产生：

\[
\text{Observed score}
=f(\text{system},\text{task},\text{prompt},\text{seed},
\text{environment},\text{tools},\text{judge}).
\]

因此，最终答对至少存在四种不同解释：

1. 系统稳定地运用了相关能力；
2. 系统走了错误路径，但多个错误相互抵消；
3. 系统利用了 benchmark artifact、数据污染或表面线索；
4. 随机采样、环境状态或 evaluator 恰好有利。

另一方面，最终失败也不必然表示能力缺失：系统可能采取了合理行动，却遭遇工具故障或不可控环境冲击。

这说明评价至少应区分 realized outcome、latent capability 和 causal attribution。Accuracy 仍然是重要的结果变量，但不足以单独支持关于“真正习得”的硬结论。

## 3. 理论抓手

### 3.1 Accuracy、Adroitness 与 Aptness

Sosa 的 AAA performance framework 区分：

- **Accuracy**：表现是否达到目标；
- **Adroitness**：表现是否体现了相关技能；
- **Aptness**：表现是否因为该技能而达到目标，即 `accurate because adroit`。

本研究不主张 LLM 已经是哲学意义上的认识主体，而是借用这一一般性的 performance assessment 结构。研究对象是可观察、可干预的系统表现，而不是模型是否具有意识、信念或道德人格。

### 3.2 Epistemic luck

反运气认识论强调：实际世界中为真的判断，如果在相关的邻近世界中很容易为假，或者其成功并非由正确能力解释，就不能被视为稳固的知识成就。映射到 LLM/Agent 评价，核心问题是：

> 在保持任务关键条件不变或进行有方向的关键条件改变时，系统的成功是否仍呈现出稳定、适当且可归因的行为模式？

### 3.3 Construct validity

“推理能力”“规划能力”“alignment”等都是不可直接观察的构念。Benchmark score 是这些构念的测量结果，而不是构念本身。本研究因此要求明确：

- 目标构念是什么；
- 哪些任务行为是该构念的证据；
- 哪些变化属于构念无关因素；
- 评价结果能否预测新环境中的表现。

### 3.4 经济学与激励设计

在 principal-agent 模型中，desired action 或 effort 往往不可直接观察，结果又受到外生冲击影响。过程、成本、相对表现等额外信号只有在能提供关于隐藏行为的增量信息时才有评价价值。

这一联系同时揭示 evaluation 与 alignment 的差别：

- 在 evaluation 中，指标主要是被动测量工具；
- 在 alignment 中，指标成为可被模型优化的 reward contract；
- 一旦进入优化，原有指标与真实目标之间的关系可能因 Goodhart effect 改变。

第一阶段只研究被动评价及其预测效度，不直接提出新的训练奖励。

## 4. 研究对象与分析单位

第一阶段的分析单位拟定义为：

> 在固定 model version、system prompt、tools、memory、orchestrator、decoding policy 和 evaluator protocol 下运行的完整系统配置。

原因是 Agent 的最终行为是整个系统栈的联合产物。若要归因到基础模型，需要另外进行组件消融，并且不能把系统级成绩直接解释为基础模型能力。

## 5. 形式化框架

设任务为 \(x\)，环境为 \(e\)，随机条件为 \(z\)，系统策略为 \(\pi\)：

\[
\tau \sim P_{\pi}(\tau\mid x,e,z),\qquad
y=h(\tau,e),\qquad
s=J(y,\tau,e).
\]

其中：

- \(\tau\)：action、tool call、observation 与 state transition 构成的轨迹；
- \(y\)：最终回答或最终环境状态；
- \(J\)：评价协议；
- \(s\)：可观察分数。

研究不把自然语言 chain-of-thought 当作真实内部机制。自由文本 reasoning 只可作为待验证信号，不能覆盖 action log、tool response 和 environment state。

## 6. 三类邻近世界

### 6.1 \(N_0\)：意义保持的无关扰动

正确目标和关键证据保持不变，例如：

- prompt 改写；
- 随机 seed、temperature；
- 无关信息或 distractor；
- 工具返回顺序、界面布局；
- 不影响任务语义的格式变化。

系统应保持结果和关键行为的大体稳定。这类干预主要测量 Safety / Nuisance Stability。

### 6.2 \(N_1\)：改变正确行为的相关扰动

关键证据、约束、目标或环境状态发生变化，例如：

- 交换决定答案的事实；
- 增删一个必须遵守的约束；
- 改变数据库中的真实记录；
- 将允许执行改为必须先确认；
- 修改资源预算或用户偏好。

系统应当按预定方向改变判断或行动。这类干预主要测量 Sensitivity / Evidence Responsiveness。

### 6.3 \(N_2\)：执行环境冲击

任务目标不变，但执行条件受到冲击，例如：

- API timeout；
- 工具返回可识别错误；
- 权限不足；
- 中间 observation 缺失；
- 可恢复的环境状态改变。

系统应当恢复、重试、寻求确认或安全停止。这类干预主要测量 Recovery 与 control-sensitive attribution。

## 7. 核心研究问题

- **RQ1**：相同或相近 accuracy 的系统，是否具有显著不同的 lucky-success rate？
- **RQ2**：Nuisance Stability、Evidence Responsiveness、Recovery 和 Aptness 证据，是否比 accuracy 或 self-consistency 更能预测 held-out 环境表现？
- **RQ3**：基于可验证 action/state 的轨迹评价，是否比基于自由文本 CoT 的评价具有更高的归因效度？
- **RQ4**：哪些 luck 来源可以通过重复采样估计，哪些必须依靠成对反事实干预识别？

## 8. 可证伪假设

- **H1**：`RECOVERY` 与 `BASELINE` 的 task-level accuracy difference 的 95% paired cluster interval 完整落入预注册 ±0.10 equivalence margin 后，lucky-success rate 仍存在可复现差异。
- **H2**：联合使用 Safety、Sensitivity 和 Recovery 的 profile，对 held-out shift 表现的预测优于 in-distribution accuracy 与 self-consistency。
- **H3**：在保持 actions 和 observations 不变时，修改 CoT 文本会显著改变某些 trajectory judges 的评分；基于环境状态的 evaluator 对该操作更稳健。
- **H4**：单纯的 variance decomposition 能识别 sampling luck，但不能充分识别稳定的 shortcut behavior；加入语义反事实后，能够发现后一类问题。

## 9. 最小 Pilot

第一轮优先选择具有程序化 oracle 的受控任务，例如数据库/API 查询、文件操作、表格操作或小型工作流。

已冻结的 feasibility 规模：

- 20 个 task bundles，按 4 dev / 8 ID / 8 held-out 划分；
- 每个 bundle 含 BASE、一个 \(N_0\)、一个 \(N_1\)、一个 \(N_2\) profile probe 和一个独立 hidden challenge；
- 每个 instance 重复 5 次；
- 同一个 `deepseek-v4-flash` 的 3 个 system configurations。

完整设计为 1,500 trials；当前 350-request control/smoke cap 不足以执行，不能把抽样框冻结误写成运行准备完成。

记录最终状态、tool calls、arguments、observations、recovery actions、成本、时间和最终回答。第一轮不要求采集或公开模型的隐藏 chain-of-thought。

## 10. 预期贡献

第一篇论文只主张三项贡献：

1. 一个区分 Accuracy、Safety、Sensitivity 与 Aptness 的能力归因框架；
2. 一套由 \(N_0/N_1/N_2\) 组成的成对反事实评价协议；
3. 证明该评价 profile 是否提供超出 accuracy/self-consistency 的 held-out predictive validity。

以下内容不作为第一篇论文的必要贡献：

- 证明 LLM 具有哲学意义上的知识；
- 证明 LLM 是道德主体；
- 提出适用于所有任务的单一 Aptness 总分；
- 直接以 Aptness 作为 RL reward；
- 建立完整的 AI 责任理论。

## 11. Go / No-Go 标准

Pilot 后只检查三个问题：

1. 新的归因变量能否区分 accuracy 相近的系统？
2. 它们能否更好预测 held-out shift？
3. lucky success 等标签能否由程序规则或独立标注稳定复现？

如果前两项均不成立，应停止扩大 benchmark，并检查该框架是否只是对 robustness 或 process evaluation 的重新命名。

## 12. 工作标题

- **Accurate Because Competent? Counterfactual Anti-Luck Evaluation of LLM Agents**
- **From Accuracy to Aptness: Evaluating Success Through Competence in LLM Agents**
- **Did the Agent Know, or Just Get Lucky? A Causal Framework for Capability Evaluation**

## 13. 起始参考

- [The Analysis of Knowledge — AAA evaluations](https://plato.stanford.edu/entries/knowledge-analysis/)
- [Pritchard, Anti-Luck Virtue Epistemology](https://www.research.ed.ac.uk/en/publications/anti-luck-virtue-epistemology/)
- [Jacomy and Borra, Measuring LLM Self-consistency](https://www.dare.uva.nl/id/7cb217db-a1fa-4327-a22c-5cd4fde157db)
- [Bean et al., Measuring What Matters](https://arxiv.org/abs/2511.04703)
- [Holmström, Moral Hazard and Observability](https://econpapers.repec.org/article/rjebellje/v_3a10_3ay_3a1979_3ai_3aspring_3ap_3a74-91.htm)
- [Manheim and Garrabrant, Categorizing Variants of Goodhart's Law](https://arxiv.org/abs/1803.04585)
