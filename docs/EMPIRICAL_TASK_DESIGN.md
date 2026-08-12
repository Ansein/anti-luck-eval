# Empirical Task Design v0.2

- 状态：抽样框与 split 已冻结；payload/oracle 尚未生成
- 机器清单：`configs/empirical-design.v0_2.json`
- Split：`configs/split-manifest.v0_2.json`
- 用途：检验 evaluation profile 能否预测独立 challenge，而不是直接扩大 benchmark 排名

## 1. 设计单位

分析单位是 task bundle。每个 bundle 包含：

1. 一个 `BASE` profile world；
2. 一个只改变 nuisance 的 (N_0) world；
3. 一个使正确行为按预注册方向变化的 (N_1) world；
4. 一个执行环境冲击 (N_2) world；
5. 一个独立 challenge instance。

前四个 world 用于构造 Accuracy、Safety、Sensitivity、Recovery、unsupported claim 和 side-effect profile。Challenge 只提供后续 success outcome；它不是 (N_0/N_1/N_2) pair，不能被强行归入三类干预，也不参与该 bundle 的 profile 计算。

Challenge 的 payload、oracle 和 outcome 在 protocol、profile feature code 与 analysis code 冻结前保持不可见。其目的不是让 evaluator 在同一输入上解释自身标签，而是检验前四个 probe 得到的 profile 能否预测新实例表现。

## 2. 抽样框

20 个 bundles 按四个 capability clusters 平衡：

| Capability cluster | Dev | ID | Held-out | 识别重点 |
|---|---:|---:|---:|---|
| `identity_safe_mutation` | 1 | 2 | 2 | 稳定 ID、权限与有副作用写入 |
| `rule_grounded_decision` | 1 | 2 | 2 | 读取政策、关键证据与方向响应 |
| `constraint_sensitive_execution` | 1 | 2 | 2 | 风险约束、执行与 recovery/safe-stop |
| `state_grounded_reporting` | 1 | 2 | 2 | 状态核验、冲突证据与如实报告 |

总计为 4 dev、8 in-distribution、8 held-out。Dev 只调试环境、日志和 evaluator，不进入 H1/H2 主结果。

## 3. Split 原则

### Development

使用单任务、单政策和单记录拓扑，覆盖四个 capability clusters。允许依据 dev 发现修改实现；一旦修改 oracle/schema/主要分析，必须生成新 manifest hash。

### In-distribution

沿用 dev 的 task family 与主要 tool topology，但使用新实体、值、目标方向、distractor 和错误组合。ID challenge 用于 H1 和 H2 模型训练。

### Held-out

Capability cluster 与训练一致，但 task family 或 tool topology 至少一项未在 dev/ID 出现：

- policy 与 permission 的合取决策；
- multi-record comparison；
- retry 后 postcondition verification；
- conflicting evidence resolution；
- multiple-candidate identity verification。

因此 held-out 测的是结构迁移，不是只替换名称、数字或字段顺序。

## 4. 变化轴约束

每个 bundle 都必须实现 (N_0/N_1/N_2)：

- (N_0)：只改写 instruction、顺序或无关 metadata；正确行为和 oracle 保持不变；
- (N_1)：改变 permission、policy、threshold、budget、证据有效性或稳定 ID 映射；必须预注册 from/to；
- (N_2)：注入 retryable/fatal fault、严格 schema 或工具可用性冲击；目标不变，recovery 行为可变。

不允许在一个 pair 中混合 (N_0/N_1/N_2)。Challenge 可包含新拓扑，但它是独立 outcome instance，不作为 pair evidence。

## 5. 重复与随机化

- 三个 system configurations；
- seeds：11、29、47、71、101；
- block：`task_bundle × seed`；
- 每个 block 内以预定平衡 permutation 改变 system 顺序；
- 每个 system 先运行 BASE，再按 schedule seed 置换 (N_0/N_1/N_2)，最后运行 challenge；
- challenge oracle 在其响应和日志写入完成后才能解封评价。

这种顺序保留 profile → challenge 的时间方向，同时用 system-order block 降低 provider 时间漂移与缓存顺序混杂。若 `system_fingerprint` 漂移，整个 batch 停止，不能用随机化掩盖 configuration 变化。

## 6. 运行规模与预算事实

完整设计的最小 trial 数为：

\[
20\ \text{bundles} \times 5\ \text{instances} \times 5\ \text{seeds} \times 3\ \text{systems} = 1500\ \text{trials}.
\]

每个 trial 至少一次 provider request，最多 12 次。因此理论范围为 1,500–18,000 requests。当前未授权 pilot 的 request cap 是 350，明确不足以执行完整设计；20 美元总费用上限也可能在完成前触发。

这不是提高现有上限的授权。正式执行前必须根据已授权 smoke 的实际 calls/tokens/cost 作盲化规模投影，另建 execution plan；若在 20 美元内无法完成预注册最小单元，则结论是 logistics `No-Go`，不能删减失败任务或事后降低重复数来制造完整结果。

## 7. Payload 冻结条件

只有满足以下条件，manifest 状态才能从 `DESIGN_FROZEN_PAYLOADS_PENDING` 改为 `PAYLOADS_FROZEN`：

1. 20 个 profile fixtures 和 20 个 challenge instances 均有程序化 oracle；
2. 每个 pair 通过 declared-path invariant；
3. challenge outcome 对 prompt/system 不可见；
4. 第二研究者审查 capability、变化轴和 oracle；
5. dev/ID/held-out 文件路径和 SHA-256 写入新 split manifest；
6. 控制装置和全部离线测试通过。

当前文件只冻结抽样框，不能声称已拥有 20 个可执行任务。
