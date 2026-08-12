# DeepSeek V4 Flash example

`build_thinking_tool_loop_example.py` 读取冻结的 recovery system config、prompt 和一个 control fixture，打印 thinking-mode tool loop 的两轮请求形状。

```bash
make deepseek-example
```

该样例保证：

- 不读取 `DEEPSEEK_API_KEY`；
- 不导入 API SDK；
- 不进行网络请求；
- 第一轮显式设置 `thinking.type=enabled` 与 `reasoning_effort=high`；
- 不发送 `tool_choice`；
- 第二轮示范保留 provider 返回的 `reasoning_content`，但不把它作为 oracle 证据。

样例中的 assistant/tool 消息是明确标记的 mock transport data，不是模型运行结果。
