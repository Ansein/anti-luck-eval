# LLM/Agent 反运气评价 Pilot

本仓库把“答对”与“因相关能力而答对”分开评价。当前可执行资产是一个零外部依赖的确定性 control harness；它验证六类概念案例、paired-world 不变量、状态/轨迹 oracle、逐事件日志与重放。它不包含真实模型效果结论。

## 本地验收

要求 Python 3.11 或更高版本，无需安装第三方包：

```bash
make verify
```

写出可检查的 scripted run logs：

```bash
make scripted-logs
make summary
make deepseek-example
```

`artifacts/` 是生成输出，不是冻结 fixture。正式配置、研究边界与模型试运行条件分别见 `configs/`、`docs/PILOT_PROTOCOL.md` 和 `docs/MODEL_PILOT_RUNBOOK.md`。

## 当前证据边界

- 已验证：schema 契约、六组 control fixtures 的预期判定、重放一致性、文本判定器操纵 control。
- 未验证：任何真实 LLM/Agent 的 Aptness、跨模型排序或 held-out predictive validity。
- 已配置但未运行：DeepSeek V4 Flash thinking 模式下的 baseline/evidence/recovery 三配置、live adapter 与总上限 20 美元；adapter 已通过 mock tool-loop、漂移和预算防线测试。
- 已冻结但未实现：20 个 empirical task bundles 的 4/8/8 抽样框、H1/H2 统计参数和独立复核协议；payload/oracle 与真实复核记录仍为 `PENDING`。
- 当前 live config 明确禁用。真实模型调用必须使用新的已授权 batch config，不能由“配置已存在”推断为获准运行。
