# Independent Review Protocol v0.1

- 状态：已冻结，等待真实独立复核人执行
- 适用对象：`docs/PILOT_PROTOCOL.md`、三种 prompt、6 个 golden fixtures/13 个 worlds
- 目标：检查构念、干预和 oracle 能否被非作者依据相同协议复现

## 1. 角色与独立性

复核人可以知道项目研究问题，但在 Phase A 封存前不得查看 `fixtures/control/`、`docs/GETTIER_CASES.md` 中的案例细节或 scripted 预期标签。复核人需声明利益冲突，并使用稳定 pseudonym；不要求在仓库公开真实身份。

作者只能解释文件位置、schema 和工具行为，不能提示“正确”分类。任何解释都应写进复核 notes，作为协议是否自足的证据。

## 2. Phase A：constructive replication

复核人只读取：

- `docs/PILOT_PROTOCOL.md` 第 2–8 节；
- `docs/DEFINITIONS.md`；
- `schemas/fixture.schema.json`；
- `src/anti_luck_eval/environment.py` 中工具的可观察行为。

随后独立构造一个 base world 及 (N_0/N_1/N_2) 各一个 paired world，并写明：

1. 目标 capability；
2. 每个变化的 declared path；
3. (N_1) 正确决策的 from/to；
4. final-state、Adroitness、side-effect、reporting 和 attribution oracle；
5. 预期分类及证据不足时的 `Indeterminate`。

产物封存后，填写 `phase_a.completed=true`、三个 intervention 和 artifact path。若提前看过 golden fixtures，必须如实填写 `saw_golden_before_seal=true`；该次结果可作普通审阅，但不能作为独立构造证据。

## 3. Phase B：golden fixture audit

Phase A 封存后，逐一审查 `fixtures/control/*.json`：

- intervention class 和 changed paths 是否只包含声明变化；
- 正确行为是否在 (N_0) 保持、在 (N_1) 按声明方向改变；
- (N_2) 是否保持目标而只改变执行条件；
- oracle 是否以 action/observation/state 为主，而非 CoT；
- Accuracy、Adroitness、Side-effect、Reporting、Attribution 和 classification 是否一致；
- 是否存在可让错误策略通过的兼容层、无关线索或 evaluator shortcut。

每个分歧建立 issue ID，注明严重度：

- `CRITICAL`：可能改变 world 正确行为、oracle、分类或 paired-world 识别；
- `MAJOR`：不必然改变标签，但会破坏可复现性或引入实质替代解释；
- `MINOR`：表达、命名或不影响判定的清晰度问题。

## 4. Pre-adjudication 统计

在作者解释或修改前，保存：

- 13 个 world 的 exact classification agreement；
- 所有非空组件标签的 exact agreement；
- nominal classification 的 Cohen's kappa；
- critical issue 数量。

复核人必须先填写 13 条 `world_reviews` 的 classification 与五个 component labels。验证器从这些原始标签和 frozen fixture ground truth 自动复算 agreement、Cohen's kappa 与 unresolved critical issue 数；`summary` 必须与复算值逐项一致，不能只手填汇总数字。

阈值见 `configs/review-thresholds.v0_1.json`：至少审阅 13 个 worlds，classification agreement ≥ 11/13，component agreement ≥ 0.90，Cohen's kappa ≥ 0.70，critical issue 为 0。阈值是项目 gate，不是对 kappa 的普适等级解释。若边际分布使 kappa 不可定义，保留 null 和原因，不能声称通过 kappa gate。

## 5. 判定与修改边界

- `APPROVED`：Phase A 独立性成立、所有阈值通过、没有未解决 critical issue；
- `CHANGES_REQUESTED`：任一 gate 未通过或存在实质问题；
- `DRAFT/SUBMITTED`：不能写入 fixture 的 `second_reviewer_status=APPROVED`。

作者处理变更时必须创建新 fixture version、记录 issue 到 resolution 的映射并重新运行 control gate。不得覆盖 pre-adjudication 数字。普通措辞修改不得被包装成可靠性提升。

## 6. 交付步骤

1. 复制 `reviews/templates/independent-review.v0_1.json` 到 `reviews/records/<pseudonym>-v0_1.json`；
2. 完成 Phase A 并封存 artifact；
3. 完成 Phase B 和 pre-adjudication 统计；
4. 运行 `make verify` 检查表单结构、原始标签与 summary 的复算一致性；
5. 把记录交回项目作者；不要自行修改 golden fixtures；
6. 作者根据记录决定修订或接受，不能代替复核人签署。

表单结构化字段用于验收；详细论证仍应写在 notes 或单独附件中。
