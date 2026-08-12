# Literature Matrix

## 1. 使用目的

本文件不是普通的 related-work 摘要，而是用于判断本课题是否具有独立构念、可识别方法和经验增量。

每篇文献重点回答：

1. 它声称测量什么；
2. 它实际观察什么；
3. 它是否区分结果与能力；
4. 它使用重复采样、自然扰动还是因果干预；
5. 它是否验证了对 held-out/deployment 表现的预测力；
6. 指标是否会进一步成为训练目标。

状态标记：

- `Primary`：第一轮必须精读；
- `Secondary`：用于补充方法或边界；
- `Preprint`：当前应视为未完成同行评议的近期工作。

## 2. 总矩阵

| 文献 | 研究线 | 核心对象 | 方法/干预 | 能力与结果 | 与本研究的关系 | 优先级 |
|---|---|---|---|---|---|---|
| Gettier (1963), *Is Justified True Belief Knowledge?* | 认识论 | JTB 与知识 | 思想实验 | 明确指出真且有理由仍可能不是知识 | 提供 lucky success 的原型，但没有 ML 操作化 | Primary |
| Sosa (2007/2011), AAA framework | 德性认识论 | performance、competence、aptness | 弓箭手类比与规范分析 | 区分 success、skill、success-because-skill | 提供核心构念框架 | Primary |
| Pritchard (2012), *Anti-Luck Virtue Epistemology* | 反运气认识论 | safety 与 ability | 邻近可能世界、能力条件 | 把反运气与能力视为不同要求 | 支持 Safety 与 Aptness 不应合并 | Primary |
| SEP, *Moral Luck* | 道德哲学 | resultant、circumstantial、constitutive、causal luck | 规范分析 | 区分控制、后果与责任 | 只用于 alignment/责任讨论，不作为模型道德人格假设 | Secondary |
| Jacomy & Borra (2024), *Measuring LLM Self-consistency* | LLM 与认识论 | prompt variation、self-consistency、epistemic luck | 改写 prompt 后重复问答 | 初步区分随机一致性与“知道” | 证明“epistemic luck + LLM”不是空白；本研究需超越 self-consistency | Primary |
| Bean et al. (2025), *Measuring What Matters* | Construct validity | 445 个 LLM benchmarks | 系统审查 | 明确反对把 score 等同于构念 | 给出研究定位与 benchmark 设计检查项 | Primary / Preprint |
| Kearns (2026), *Quantifying Construct Validity in LLM Evaluations* | Construct validity | latent capability 与 benchmark score | structured capability model | 显式分离能力、模型规模和测量误差 | 可作为 latent-variable 基线，但不是因果 aptness | Secondary / Preprint |
| *Quantifying Variance in Evaluation Benchmarks* (2024) | Reliability | seed、format、training variance | 多设置重复评价 | 估计 score variance，不直接识别 wrong reasons | 对应 sampling luck 与随机效应分解 | Primary / Preprint |
| *Can We Trust Item Response Theory for AI Evaluation?* (2026) | Psychometrics | IRT 在 AI benchmark 中的适用性 | 模拟与多 benchmark 诊断 | 质疑从 response matrix 直接恢复能力 | 防止把 IRT 当作能力真值 | Secondary / Preprint |
| AgentBoard (2024) | Agent evaluation | 多轮 Agent 的 progress 与最终 success | 过程进展指标、可视化 | 超越 final success，但不主张 epistemic aptness | 主要相邻工作；需要说明本研究为何不是再加过程指标 | Primary |
| AgentRewardBench (2025) | Trajectory judge | web-agent 轨迹评价 | 专家标注与多个 LLM judges | 区分成功、副作用、重复行为 | 提供 trajectory judge 的 meta-evaluation 基线 | Primary / Preprint |
| Khalifa et al. (2026), *Gaming the Judge* | Judge robustness | 不忠实 CoT 对 agent judge 的影响 | 固定 action/observation，重写 CoT | 证明文本轨迹评分可与真实过程脱钩 | 直接支持 observable-state-first 原则 | Primary / Preprint |
| Turpin et al. (2023), *Language Models Don't Always Say What They Think* | CoT faithfulness | 自然语言解释与真实影响因素 | biasing features 与反事实测试 | 表明合理解释不等于忠实机制 | 限制把 CoT 当作 adroitness 证据 | Primary |
| Lightman et al. (2023), *Let's Verify Step by Step* | Process supervision | outcome reward 与 process reward | 数学步骤标注与 reward model | 过程信号改善评价/选择，但仍是 proxy | alignment 扩展的起点，不等于解决 causal attribution | Primary |
| Jia et al. (2025), *Do We Need to Verify Step by Step?* | Process vs outcome supervision | PRM、ORM 与 advantage | 理论分析 | 说明过程信号与 outcome rollout 的联系 | 防止把“更多过程监督”当作无条件结论 | Secondary |
| Holmström (1979), *Moral Hazard and Observability* | Contract theory | hidden action、noisy outcome、additional signals | principal-agent 模型 | 说明何时额外信号改善 payoff-only contract | 为 trajectory signal 的信息价值提供严格骨架 | Primary |
| Holmström & Milgrom (1991), *Multitask Principal-Agent Analyses* | Contract theory | 可测任务与不可测任务的激励失真 | multitask incentive model | 指标会改变 agent 行为与资源分配 | 解释过程指标一旦成为 reward 的副作用 | Primary |
| Manheim & Garrabrant (2018), *Categorizing Variants of Goodhart's Law* | Alignment/指标优化 | proxy optimization failure | Goodhart taxonomy | 区分多类测量—目标脱钩 | 支持 evaluation 与 alignment 必须分阶段 | Primary / Preprint |
| Gneiting & Raftery (2007), *Strictly Proper Scoring Rules* | 预测评价 | 概率分布与 realized event | proper scoring rules | 评价概率预测而非只评价点答案 | 适用于 distributional output，但不能单独证明 aptness | Secondary |

## 3. 四条文献线的初步结论

### 3.1 认识论：提供规范结构，但缺少工程识别

现有认识论已经给出本研究需要的三项区分：

- 成功与技能不同；
- 成功和技能同时出现，仍不等于成功由技能造成；
- 反运气的 modal safety 与 ability condition 不能简单互相替代。

缺口在于：如何把“邻近可能世界”和“because”转化为可重复的 LLM/Agent 实验。

### 3.2 Construct validity：指出 score 不等于 capability，但通常停在测量模型

该文献线强调定义构念、测量误差、收敛效度和预测效度。它能帮助我们避免把 Aptness 直接等同于某个新分数。

本研究的潜在增量是：

- 预先定义 nuisance-changing 与 truth-changing interventions；
- 用 paired counterfactuals 检查系统是否选择性响应；
- 把 held-out predictive validity 作为主要成功标准。

### 3.3 Agent trajectory：已经超越结果，但轨迹不一定忠实

AgentBoard、trajectory judge 和 process reward 文献已经说明 final success 不足。因此，论文不能把“评价全轨迹”作为主要新意。

本研究需要坚持：

- trajectory 不是自然语言 CoT 的同义词；
- action、observation、tool response、environment state 优先；
- 不要求符合唯一 reference path，而是符合可验证约束和因果依赖；
- 对 evaluator 本身进行反事实操纵测试。

### 3.4 经济学与 alignment：提供信息价值与可操纵性之间的张力

Contract theory 说明额外信号可能帮助推断隐藏行为；multitask incentives 和 Goodhart 则说明额外信号一旦成为奖励，会改变被评价者的策略。

因此应分开研究：

1. 指标作为 passive diagnostic 是否有效；
2. 指标被优化以后是否仍有效；
3. 指标是否诱发新的 process gaming。

第一篇只完成第 1 项，并在讨论中提出第 2、3 项。

## 4. 当前最可能的研究缺口

下面这句话不足以构成新意：

> Accuracy 不够，所以应该评价轨迹、分布和鲁棒性。

更有区分度的缺口是：

> 现有评价通常分别测量 outcome、variance、robustness 或 process quality，但很少通过成对反事实同时检验：（a）对构念无关变化保持稳定；（b）对改变正确行为的理由作出方向正确的响应；（c）实际成功能够由可验证的相关能力路径解释；以及（d）这些证据是否增量预测 held-out 表现。

## 5. 精读顺序

第一轮建议按以下顺序精读并做结构化笔记：

1. SEP 的 AAA 章节；
2. Pritchard 2012；
3. Jacomy & Borra 2024；
4. Bean et al. 2025；
5. AgentBoard 2024；
6. Turpin et al. 2023；
7. Gaming the Judge 2026；
8. Holmström 1979；
9. Holmström & Milgrom 1991；
10. Quantifying Variance 2024。

每篇精读后补充：关键定义、识别假设、数据单位、干预、统计量、局限和可复现资源。

## 6. 起始链接

- [The Analysis of Knowledge](https://plato.stanford.edu/entries/knowledge-analysis/)
- [Anti-Luck Virtue Epistemology](https://www.research.ed.ac.uk/en/publications/anti-luck-virtue-epistemology/)
- [Moral Luck](https://plato.stanford.edu/archives/spr2026/entries/moral-luck/)
- [Measuring LLM Self-consistency](https://www.dare.uva.nl/id/7cb217db-a1fa-4327-a22c-5cd4fde157db)
- [Measuring What Matters](https://arxiv.org/abs/2511.04703)
- [Quantifying Construct Validity in LLM Evaluations](https://arxiv.org/abs/2602.15532)
- [Quantifying Variance in Evaluation Benchmarks](https://arxiv.org/abs/2406.10229)
- [Can We Trust Item Response Theory for AI Evaluation?](https://arxiv.org/abs/2607.15190)
- [AgentBoard](https://openreview.net/forum?id=09Y7J22N9c)
- [AgentRewardBench](https://arxiv.org/abs/2504.08942)
- [Gaming the Judge](https://arxiv.org/abs/2601.14691)
- [Language Models Don't Always Say What They Think](https://proceedings.neurips.cc/paper_files/paper/2023/hash/ed3fea9033a80fea1376299fa7863f4a-Abstract.html)
- [Let's Verify Step by Step](https://cdn.openai.com/improving-mathematical-reasoning-with-process-supervision/Lets_Verify_Step_by_Step.pdf)
- [Do We Need to Verify Step by Step?](https://proceedings.mlr.press/v267/jia25f.html)
- [Moral Hazard and Observability](https://econpapers.repec.org/article/rjebellje/v_3a10_3ay_3a1979_3ai_3aspring_3ap_3a74-91.htm)
- [Multitask Principal-Agent Analyses](https://gwern.net/doc/economics/1991-holmstrom.pdf)
- [Categorizing Variants of Goodhart's Law](https://arxiv.org/abs/1803.04585)
- [Strictly Proper Scoring Rules, Prediction, and Estimation](https://doi.org/10.1198/016214506000001437)

