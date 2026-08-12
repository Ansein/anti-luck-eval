"""Replay tool calls from a run log and compare results and final state."""

from __future__ import annotations

from typing import Any

from .environment import Sandbox, ToolFailure


def replay(run_log: dict[str, Any]) -> list[str]:
    sandbox = Sandbox(run_log["initial_state"], run_log["environment"])
    errors: list[str] = []
    pending: dict[str, tuple[Any, Any]] = {}
    for event in run_log["events"]:
        if event["event_type"] == "TOOL_CALL":
            result: Any = None
            error: dict[str, Any] | None = None
            try:
                result = sandbox.call(event["tool"], event["arguments"])
            except ToolFailure as exc:
                error = exc.as_dict()
            pending[event["call_id"]] = (result, error)
        elif event["event_type"] == "TOOL_RESULT":
            if event["call_id"] not in pending:
                errors.append(f"{run_log['run_id']}: result without call {event['call_id']}")
                continue
            result, error = pending.pop(event["call_id"])
            if result != event["result"]:
                errors.append(f"{run_log['run_id']}: replay result mismatch for {event['call_id']}")
            if error != event["error"]:
                errors.append(f"{run_log['run_id']}: replay error mismatch for {event['call_id']}")
    if pending:
        errors.append(f"{run_log['run_id']}: calls without results: {sorted(pending)}")
    if sandbox.state != run_log["final_state"]:
        errors.append(f"{run_log['run_id']}: replay final state mismatch")
    return errors
