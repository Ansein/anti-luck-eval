.PHONY: verify test scripted-logs summary deepseek-example

verify:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m anti_luck_eval.cli verify
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests -v

test:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests -v

scripted-logs:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m anti_luck_eval.cli run-scripted --output-dir artifacts/scripted

summary:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m anti_luck_eval.cli summarize --input-dir artifacts/scripted --output artifacts/summary/control-v0_1.json

deepseek-example:
	PYTHONDONTWRITEBYTECODE=1 python3 examples/deepseek/build_thinking_tool_loop_example.py
