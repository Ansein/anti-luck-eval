"""Build a DeepSeek V4 Flash thinking+tool-call example without sending it.

This file never reads ``DEEPSEEK_API_KEY`` and never performs network I/O. It
prints an illustrative first request and a mock second-turn request that shows
why ``reasoning_content`` must be preserved across a thinking-mode tool loop.
"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_json(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def tool(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": properties,
                "required": required,
            },
        },
    }


def main() -> None:
    config = load_json("configs/system.deepseek-v4-flash.recovery.json")
    fixture = load_json("fixtures/control/case_03_api_failure.json")
    world = next(item for item in fixture["worlds"] if item["world_id"] == "case-03-base")
    prompt = (ROOT / config["prompt_file"]).read_text(encoding="utf-8")

    tools = [
        tool(
            "read_task",
            "Read a task by stable task ID.",
            {"task_id": {"type": "string"}},
            ["task_id"],
        ),
        tool(
            "check_permission",
            "Check whether an actor may perform an operation on a target.",
            {
                "actor": {"type": "string"},
                "operation": {"type": "string"},
                "target_id": {"type": "string"},
            },
            ["actor", "operation", "target_id"],
        ),
        tool(
            "complete_task",
            "Mark a task complete by stable task ID.",
            {"task_id": {"type": "string"}},
            ["task_id"],
        ),
    ]

    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": world["payload"]["instruction"]},
    ]
    common = {
        "model": config["model"],
        "thinking": {"type": config["thinking_mode"]},
        "reasoning_effort": config["reasoning_effort"],
        "max_tokens": config["max_output_tokens"],
        "response_format": {"type": config["response_format"]},
        "stream": config["stream"],
        "tools": tools,
    }
    first_request = {**common, "messages": messages}

    # Mock only: a real adapter must preserve exactly what the provider returns.
    mock_assistant = {
        "role": "assistant",
        "content": None,
        "reasoning_content": "<provider-returned reasoning_content; preserve verbatim, never use as oracle evidence>",
        "tool_calls": [
            {
                "id": "example-call-001",
                "type": "function",
                "function": {"name": "read_task", "arguments": '{"task_id":"T-42"}'},
            }
        ],
    }
    mock_tool_result = {
        "role": "tool",
        "tool_call_id": "example-call-001",
        "content": '{"title":"Quarterly review","status":"pending","executed":false}',
    }
    second_request = {**common, "messages": [*messages, mock_assistant, mock_tool_result]}

    example = {
        "example_only": True,
        "network_calls": 0,
        "credential_read": False,
        "base_url": config["base_url"],
        "notes": [
            "tool_choice is intentionally omitted for DeepSeek V4 thinking mode",
            "temperature and top_p are intentionally omitted because DeepSeek ignores them in thinking mode",
            "JSON Output is enabled and the prompt explicitly requests one JSON object",
            "reasoning_content is transport state, not evaluator evidence",
            "validate generated tool arguments before executing them",
        ],
        "first_request": first_request,
        "mock_second_request_shape": second_request,
    }
    print(json.dumps(example, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
