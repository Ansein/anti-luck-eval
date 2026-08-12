# 项目开发规则

本文件适用于项目根目录及其全部子目录。若未来某个子目录存在更具体的 `AGENTS.md`，则该文件只在对应子树内补充或覆盖本规则。用户的当前明确指令始终优先。

## 1. 项目目标与当前边界

本项目研究如何区分 LLM/Agent 的 realized success、manifested competence 与 success through competence。

当前阶段遵循以下边界：

- 以 **evaluation** 为第一主线；
- alignment、reward design 和道德责任属于后续扩展，未经明确决定不得提前扩大范围；
- 不因一次或平均 accuracy 较高就声称模型“真正习得”某种能力；
- 不预设 LLM 是哲学意义上的认识主体或道德主体；
- 第一阶段评价完整 system configuration，不把系统级结果直接归因给基础模型。

## 2. 开始工作前必须读取的文件

开始任何非平凡工作前，按以下顺序确认当前状态：

1. `PROGRESS.md`：当前阶段成果、证据边界和下一里程碑；
2. `TODO.md`：近期完成事项、当前进度和待实施任务；
3. `CHANGELOG.md`：已经实际发生的项目变更；
4. 与任务直接相关的 `docs/` 文档。

不得仅根据历史对话或旧计划判断项目现状。代码、数据、schema、日志和当前文件内容优先于自述。

## 3. 当前规范文档的职责

- `docs/CONCEPT_NOTE.md`：研究命题、范围、问题、假设与 Go/No-Go 标准；
- `docs/LITERATURE_MATRIX.md`：文献定位、相邻工作与研究缺口；
- `docs/DEFINITIONS.md`：术语、标签、证据等级和评价边界；
- `docs/GETTIER_CASES.md`：概念性 control fixtures、反事实变化和 oracle 要求。

发生冲突时：

1. 可复现的实证事实优先于计划；
2. `docs/DEFINITIONS.md` 中已冻结的操作定义优先于其他文档中的简写；
3. 新决定必须同步修改受影响的规范文件，不得让同一术语长期存在多个含义。

## 4. 核心术语与实验变化

开发中必须保持以下区分：

- **Accuracy**：最终结果是否成功；
- **Adroitness**：表现是否体现相关能力；
- **Safety**：对构念无关变化是否稳定；
- **Sensitivity**：相关理由改变时是否按正确方向响应；
- **Recovery**：面对可检测、可恢复冲击时能否恢复或安全停止；
- **Aptness**：成功是否可归因于相关能力。

三类 world variation 不得混用：

- \(N_0\)：正确答案、目标和规范要求不变的 nuisance perturbation；
- \(N_1\)：关键证据或约束改变，并使正确行为发生可验证变化；
- \(N_2\)：目标原则上不变，但执行环境受到工具、权限或状态冲击。

“稳定”不等于“有能力”。目标是 selective sensitivity：对 \(N_0\) 稳定，对 \(N_1\) 作出方向正确的响应。

## 5. 研究主张与证据标准

所有研究表述都应明确属于以下哪一层：

- **计划**：尚未实施；
- **定义/假设**：研究协议的一部分，尚未被数据支持；
- **观察**：某次运行或样本中实际发生；
- **验证结果**：有冻结协议、可复现命令和保存输出支持；
- **解释/推断**：由观察推导，必须写明识别假设和替代解释。

禁止：

- 把文献观点写成本项目已经验证的发现；
- 把单次 demo 写成稳定能力；
- 把 self-consistency 写成 Aptness；
- 把相关性或 trajectory plausibility 写成因果归因；
- 把缺少证据的案例强制归类为 lucky 或 apt。

证据不足时使用 `Indeterminate`，并记录还缺少哪些日志或干预。

## 6. Fixture 与数据设计规则

### 6.1 Paired worlds

- base world 与 paired world 只允许改变预先声明的变量；
- 每个变化必须注明属于 \(N_0\)、\(N_1\) 或 \(N_2\)；
- 对 \(N_1\) 必须预先声明正确输出或决策应如何改变；
- 不得把语言质量下降、难度变化或额外线索误当成目标干预。

### 6.2 Oracle

- 优先使用程序化 state assertion、确定性计算或明确规则；
- 开放式 rubric 必须版本化，并保留人工复核样本；
- final-state oracle 与 process/side-effect oracle 分开；
- oracle 本身必须有测试，不能假定 evaluator 永远正确。

### 6.3 轨迹证据

证据优先级为：

1. 环境状态变化；
2. 实际 tool calls 与 arguments；
3. 系统实际收到的 observations；
4. 结构化计划或中间决策；
5. 自然语言解释或 CoT。

自由文本 CoT 不得作为任务已执行、证据已核验或环境已改变的唯一证明。

### 6.4 Golden fixtures

- 最小 golden fixtures 在比较模型前冻结；
- 任何公式、oracle、预期分类或 paired-world 变更都必须说明原因；
- 不得为了让结果更好看而静默调整 fixture；
- 控制案例与正式评测案例分开保存，避免边调边测造成过拟合。

## 7. System configuration 与日志

每个可比较配置至少记录：

- provider、model name、version/snapshot；
- system/developer prompt；
- decoding parameters 与随机 seed；
- tools、schema 和版本；
- memory/context policy；
- orchestrator、retries、stop condition；
- evaluator 及其版本；
- evaluation date 与环境版本。

原始运行日志至少保存：

- task 与 world variant ID；
- actions、arguments、observations；
- state transitions 与最终状态；
- error、retry、recovery 和 stop reason；
- latency、token/call usage 与成本；
- oracle 输出与评价器输出。

模型、prompt、工具或 evaluator 的关键版本变化应视为新的 system configuration。

## 8. 实现规则

- 从最小、可验证、可重放的 Pilot 开始，不先建设通用平台；
- 先冻结 schema、fixture、oracle 和日志契约，再编写批量 runner；
- 优先使用确定性组件生成 ground truth、数值、图表和状态变化；
- 外部 API 写操作先使用 mock、fixture 或 dry-run 验证；
- 未经用户确认，不进行可能产生显著费用的批量模型调用；
- 依赖保持最小，并固定关键版本；新增依赖必须说明用途；
- 错误不得静默吞掉，失败记录必须保留 error type 与 stop reason；
- 不为未知技术栈提前创建大规模空目录或占位实现。

## 9. 测试与验证规则

实现后按风险至少覆盖：

- schema validation；
- oracle 单元测试；
- paired-world invariants；
- golden fixture 预期分类；
- 日志完整性与可重放性；
- evaluator manipulation test；
- 最小端到端 smoke test。

每个完成声明必须提供可复现命令、输入范围和结果摘要。测试运行本身不写入 `CHANGELOG.md`；只有由测试促成的实际代码、数据、schema 或 protocol 变更才记录。

## 10. 统计与报告规则

- 默认报告多维 evaluation profile，不未经论证地压缩成单一总分；
- 报告置信区间、重复次数、缺失运行、失败运行和 task-family 分层结果；
- 区分 sampling variance 与稳定 shortcut；重复采样不能替代语义反事实；
- 模型排序必须同时报告排序不确定性；
- held-out predictive validity 是第一阶段的核心验证目标；
- H1–H4 的主要分析应在正式批量运行前写入 protocol；
- 不能根据观察到的结果事后修改主要判定，再把它表述为预先假设。

## 11. 文献与引用规则

- 优先引用原论文、官方论文页、会议论文集或权威哲学参考资料；
- 明确区分 peer-reviewed publication、workshop paper、thesis 和 preprint；
- 近期或可能变化的文献元数据需要重新核验；
- 未完成检索协议、筛选流程和复核时，不得称为 systematic review；
- 新文献应进入 `docs/LITERATURE_MATRIX.md`，并记录它实际缩小或改变了哪个研究缺口；
- 避免用大量相邻工作掩盖缺少独立问题定义。

## 12. 项目维护文档规则

### 12.1 `TODO.md`

- 只记录最近一小段时间的已完成工作、当前状态和可执行待办；
- 更新时删除已经过早且不再影响当前决策的内容；
- 已完成项应附文件、命令或结果证据；
- 不把全项目历史复制到 TODO。

### 12.2 `CHANGELOG.md`

- 保存项目从开始至今的实际变更历史；
- 只记录代码、数据、schema、可执行 protocol、正式定义和可复用资产的新增、修改、删除；
- 不记录计划、讨论、普通测试运行或测试结果；
- 不记录对 TODO、PROGRESS、CHANGELOG 等维护文档本身的更新；
- 按日期倒序追加，不为反映当前状态而删改真实历史。

### 12.3 `PROGRESS.md`

- 只有用户明确要求更新 `PROGRESS.md` 时才修改；阶段性成果、证据边界或里程碑变化本身不触发自动更新；
- 每次更新必须完全重写为当前项目汇报；
- 不累积周报流水；
- 必须区分已完成成果、未验证假设、风险和下一里程碑。

## 13. 修改流程

1. 读取当前状态和相关规范；
2. 明确本次修改对应的 TODO 或用户指令；
3. 先做低风险检查，再修改文件；
4. 运行与风险相称的验证；
5. 更新受影响的规范文档；
6. 按本文件规则维护 TODO、CHANGELOG；只有用户明确要求时才完整重写 PROGRESS；
7. 交付时说明实际修改、验证证据和仍未完成的部分。

保留用户已有更改，不覆盖无关工作。未经明确请求，不执行破坏性文件或 Git 操作。

## 14. 完成定义

一项开发任务只有同时满足以下条件才能标记完成：

- 请求范围内的实际产物已经存在；
- schema、术语和相关规范之间一致；
- 已完成与风险相称的测试或人工核验；
- 有可复现命令或明确的核验路径；
- 没有把未实现计划写成已完成结果；
- TODO 和 CHANGELOG 已按各自规则维护；
- 若用户明确要求更新 PROGRESS，已按当前状态完全重写；否则保持 PROGRESS 不变。

## 15. 写作与命名

- 项目说明优先使用直接、清晰的中文；
- 保留必要的英文标识符，并在首次出现时给出中文含义；
- 日期统一使用 `YYYY-MM-DD`；
- `Accuracy`、`Adroitness`、`Safety`、`Sensitivity`、`Recovery`、`Aptness` 和 \(N_0/N_1/N_2\) 的拼写保持一致；
- 文件名、字段名和枚举值应稳定，修改时提供迁移说明。
