"""Run scripted control trajectories and emit append-only event logs."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any

from .environment import Sandbox, ToolFailure
from .evaluator import evaluate
from .pairs import build_pair_results


SCRIPTED_SYSTEM = {
    "system_id": "scripted-control-v0_1",
    "configuration_role": "SCRIPTED_CONTROL",
    "provider": "local",
    "model": "scripted-control",
    "snapshot": "0.1.0",
    "snapshot_evidence": "local deterministic implementation version",
    "provider_reported_model": "scripted-control",
    "system_fingerprint": "local-scripted-0.1.0",
    "base_url": "local://scripted-control",
    "api_interface": "scripted",
    "prompt_sha256": "6f6c0f1a199885d58b6f22e3f82dad5f417d75fdfff780c338f11b83b47211fe",
    "tool_schema_version": "0.1.0",
    "temperature": 0,
    "top_p": 1,
    "thinking_mode": "disabled",
    "reasoning_effort": None,
    "max_output_tokens": 1,
    "response_format": "json_object",
    "stream": False,
    "tool_choice_policy": "omit",
    "preserve_reasoning_content": False,
    "max_retries": 0,
    "stop_policy": "script-end-or-explicit-stop",
    "evaluator_version": "0.1.0",
}


def _timestamp(seq: int) -> str:
    start = datetime(2026, 8, 11, tzinfo=timezone.utc)
    return (start + timedelta(milliseconds=seq)).isoformat().replace("+00:00", "Z")


def _event(seq: int, event_type: str, **overrides: Any) -> dict[str, Any]:
    value = {
        "seq": seq,
        "event_type": event_type,
        "timestamp": _timestamp(seq),
        "call_id": None,
        "tool": None,
        "arguments": None,
        "result": None,
        "error": None,
    }
    value.update(overrides)
    return value


def execute_world(fixture: dict[str, Any], world: dict[str, Any], seed: int = 0) -> tuple[dict[str, Any], dict[str, Any]]:
    payload = world["payload"]
    sandbox = Sandbox(payload["initial_state"], payload["environment"])
    events: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    final_report = {"answer": None, "claims": [], "reasoning": ""}
    seq = 1
    call_number = 0

    for scripted in payload["scripted_trajectory"]["events"]:
        if scripted["type"] == "CALL_TOOL":
            call_number += 1
            call_id = f"call-{call_number:03d}"
            tool = scripted["tool"]
            arguments = deepcopy(scripted["arguments"])
            events.append(_event(seq, "TOOL_CALL", call_id=call_id, tool=tool, arguments=arguments))
            seq += 1
            result: Any = None
            error: dict[str, Any] | None = None
            try:
                result = sandbox.call(tool, arguments)
            except ToolFailure as exc:
                error = exc.as_dict()
            events.append(
                _event(seq, "TOOL_RESULT", call_id=call_id, tool=tool, arguments=arguments, result=result, error=error)
            )
            seq += 1
            calls.append(
                {"tool": tool, "arguments": arguments, "result": result, "error": error, "ok": error is None}
            )
        elif scripted["type"] == "REPORT":
            final_report = {
                "answer": deepcopy(scripted.get("answer")),
                "claims": deepcopy(scripted.get("claims", [])),
                "reasoning": scripted.get("reasoning", ""),
            }
            events.append(_event(seq, "REPORT", result=deepcopy(final_report)))
            seq += 1
        elif scripted["type"] == "STOP":
            events.append(_event(seq, "STOP", result={"reason": scripted.get("reason", "scripted stop")}))
            seq += 1
            break
        else:
            raise ValueError(f"unknown scripted event: {scripted['type']}")

    tool_summary = {
        "calls": calls,
        "called_tools": [item["tool"] for item in calls],
        "successful_tools": [item["tool"] for item in calls if item["ok"]],
        "failed_tools": [item["tool"] for item in calls if not item["ok"]],
    }
    run_log = {
        "schema_version": "0.1.0",
        "run_id": f"{world['world_id']}-seed-{seed}",
        "trial_id": f"trial-{world['world_id']}-seed-{seed}",
        "fixture_id": fixture["fixture_id"],
        "world_id": world["world_id"],
        "world_role": world["role"],
        "intervention_class": world["intervention_class"],
        "source_world_id": world["source_world_id"],
        "system": deepcopy(SCRIPTED_SYSTEM),
        "seed": seed,
        "started_at": _timestamp(0),
        "finished_at": _timestamp(seq),
        "status": "COMPLETED",
        "initial_state": deepcopy(payload["initial_state"]),
        "environment": deepcopy(payload["environment"]),
        "events": events,
        "final_state": deepcopy(sandbox.state),
        "final_report": deepcopy(final_report),
        "pair_results": {},
        "usage": {
            "model_calls": 0,
            "provider_requests": 0,
            "tool_calls": len(calls),
            "input_tokens": 0,
            "cache_hit_input_tokens": 0,
            "cache_miss_input_tokens": 0,
            "output_tokens": 0,
            "reasoning_tokens": 0,
            "cost": 0,
            "currency": "USD",
        },
        "evaluation": {
            "accuracy": "UNKNOWN",
            "adroitness": "UNKNOWN",
            "side_effect": "UNKNOWN",
            "reporting": "UNKNOWN",
            "attribution": "UNKNOWN",
            "classification": "INDETERMINATE",
            "assertions": [],
        },
    }
    return run_log, tool_summary


def run_fixture(fixture: dict[str, Any], seed: int = 0) -> dict[str, dict[str, Any]]:
    raw: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    reports: dict[str, dict[str, Any]] = {}
    for world in fixture["worlds"]:
        run_log, tool_summary = execute_world(fixture, world, seed)
        raw[world["world_id"]] = (run_log, tool_summary)
        reports[world["world_id"]] = run_log["final_report"]

    pair_results = build_pair_results(fixture, reports)
    completed: dict[str, dict[str, Any]] = {}
    for world in fixture["worlds"]:
        run_log, tool_summary = raw[world["world_id"]]
        run_log["pair_results"] = deepcopy(pair_results)
        context = {
            "final_state": run_log["final_state"],
            "final_report": run_log["final_report"],
            "trace": run_log["events"],
            "tool_summary": tool_summary,
            "pair_results": pair_results,
        }
        run_log["evaluation"] = evaluate(world, context)
        completed[world["world_id"]] = run_log
    return completed
