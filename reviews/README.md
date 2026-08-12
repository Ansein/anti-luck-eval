# 独立复核交付区

1. Phase A 只使用 `docs/INDEPENDENT_REVIEW_PROTOCOL.md` 指定的材料；不要先看 golden fixtures。
2. 复制 `templates/independent-review.v0_1.json` 到 `records/<reviewer-pseudonym>-v0_1.json`。
3. 填写 13 个 `world_reviews` 原始 classification/component labels 和 issue records。
4. 用以下命令复算 summary，禁止手工估算：

```bash
PYTHONPATH=src python3 -m anti_luck_eval.cli review-stats \
  --record reviews/records/<reviewer-pseudonym>-v0_1.json
```

5. 把输出抄入 record 的 `summary`，填写 decision 与 `signed_at`，再运行 `make verify`。

`records/` 中不存在 JSON 就表示尚无真实复核记录。模板的 PENDING 不代表复核已发生。
