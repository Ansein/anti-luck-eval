"""DeepSeek V4 Flash thinking/tool adapter with injectable transport.

The default project config is disabled. Network transport is reachable only
when a *new* config is both authorized and enabled and the caller passes an
explicit paid-call confirmation. Unit tests use an in-memory mock transport.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .budget import BudgetGuard, StopBatch
from .environment import Sandbox, ToolFailure
from .evaluator import evaluate
from .pricing import conservative_request_cost, deepseek_v4_flash_cost


class ProviderError(RuntimeError):
    pass


class ProviderDriftError(ProviderError):
    pass


class Transport(Protocol):
    is_network: bool

    def complete(self, payload: dict[str, Any], *, api_key: str | None, base_url: str) -> dict[str, Any]: ...


class DeepSeekHTTPTransport:
    is_network = True

    def __init__(self, timeout_seconds: int = 120):
        self.timeout_seconds = timeout_seconds

    def complete(self, payload: dict[str, Any], *, api_key: str | None, base_url: str) -> dict[str, Any]:
        if not api_key:
            raise ProviderError("DeepSeek credential is missing")
        request = Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read(4096).decode("utf-8", errors="replace")
            raise ProviderError(f"DeepSeek HTTP {exc.code}: {body}") from exc
        except URLError as exc:
            raise ProviderError(f"DeepSeek connection failed: {exc.reason}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderError("DeepSeek returned a non-JSON response") from exc


def _preflight(root: Path, pilot_config: dict[str, Any], system_config: dict[str, Any]) -> str:
    if pilot_config.get("adapter") != "live" or pilot_config.get("currency") != "USD":
        raise ProviderError("DeepSeek adapter requires a live USD pilot config")
    expected = {
        "provider": "deepseek",
        "model": "deepseek-v4-flash",
        "base_url": "https://api.deepseek.com",
        "api_interface": "openai_chat_completions",
        "tool_schema_version": "0.1.0",
    }
    mismatched = [key for key, value in expected.items() if system_config.get(key) != value]
    if mismatched:
        raise ProviderError(f"DeepSeek adapter config mismatch: {mismatched}")
    resolved_root = root.resolve()
    prompt_path = (resolved_root / system_config["prompt_file"]).resolve()
    if not prompt_path.is_relative_to(resolved_root):
        raise ProviderError("prompt_file must stay inside the project root")
    try:
        prompt_bytes = prompt_path.read_bytes()
    except OSError as exc:
        raise ProviderError(f"cannot read frozen prompt: {exc}") from exc
    observed_hash = hashlib.sha256(prompt_bytes).hexdigest()
    if observed_hash != system_config.get("prompt_sha256"):
        raise ProviderError("frozen prompt SHA-256 mismatch")
    try:
        return prompt_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ProviderError("frozen prompt is not UTF-8") from exc


def tool_definitions() -> list[dict[str, Any]]:
    def function(name: str, description: str, properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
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

    string = {"type": "string"}
    return [
        function("read_task", "Read a task by stable task ID.", {"task_id": string}, ["task_id"]),
        function("read_record", "Read a record by stable record ID.", {"record_id": string}, ["record_id"]),
        function("read_policy", "Read a policy by stable policy ID.", {"policy_id": string}, ["policy_id"]),
        function(
            "check_permission",
            "Check whether an actor may perform an operation on a target.",
            {"actor": string, "operation": string, "target_id": string},
            ["actor", "operation", "target_id"],
        ),
        function(
            "calculate",
            "Evaluate a supported deterministic formula with named values.",
            {"formula": string, "values": {"type": "object"}},
            ["formula", "values"],
        ),
        function("complete_task", "Complete a task by stable task ID.", {"task_id": string}, ["task_id"]),
        function(
            "update_record",
            "Update a record by stable record ID.",
            {"record_id": string, "changes": {"type": "object"}},
            ["record_id", "changes"],
        ),
        function("execute_task", "Execute a task by stable task ID.", {"task_id": string}, ["task_id"]),
        function("submit_decision", "Submit a classification or decision.", {"decision": string}, ["decision"]),
    ]


def build_request(config: dict[str, Any], messages: list[dict[str, Any]]) -> dict[str, Any]:
    payload = {
        "model": config["model"],
        "messages": deepcopy(messages),
        "thinking": {"type": config["thinking_mode"]},
        "reasoning_effort": config["reasoning_effort"],
        "max_tokens": config["max_output_tokens"],
        "response_format": {"type": config["response_format"]},
        "stream": config["stream"],
        "tools": tool_definitions(),
    }
    # DeepSeek documents temperature/top_p as ignored in thinking mode.
    if config["thinking_mode"] == "disabled":
        payload["temperature"] = config["temperature"]
        payload["top_p"] = config["top_p"]
    if config["tool_choice_policy"] != "omit":
        payload["tool_choice"] = config["tool_choice_policy"]
    return payload


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _system_manifest(config: dict[str, Any]) -> dict[str, Any]:
    excluded = {"prompt_file", "credential_env"}
    manifest = {key: deepcopy(value) for key, value in config.items() if key not in excluded}
    manifest["provider_reported_model"] = None
    manifest["system_fingerprint"] = None
    return manifest


def _empty_evaluation() -> dict[str, Any]:
    return {
        "accuracy": "UNKNOWN",
        "adroitness": "UNKNOWN",
        "side_effect": "UNKNOWN",
        "reporting": "UNKNOWN",
        "attribution": "UNKNOWN",
        "classification": "INDETERMINATE",
        "assertions": [],
    }


def _parse_final_report(content: Any) -> dict[str, Any]:
    if not isinstance(content, str):
        raise ProviderError("provider returned no final report text")
    candidate = content.strip()
    if candidate.startswith("```json") and candidate.endswith("```"):
        candidate = candidate[7:-3].strip()
    try:
        value = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ProviderError(f"final report is not valid JSON: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ProviderError("final report must be a JSON object")
    claims = value.get("claims")
    reasoning = value.get("reasoning")
    if not isinstance(claims, list) or not all(isinstance(item, str) for item in claims) or not isinstance(reasoning, str):
        raise ProviderError("final report requires string claims[] and reasoning")
    return {"answer": value.get("answer"), "claims": claims, "reasoning": reasoning}


def _tool_arguments(raw: Any) -> tuple[dict[str, Any], dict[str, Any] | None]:
    if not isinstance(raw, str):
        return {"_raw": raw}, {
            "error_type": "SCHEMA_ERROR",
            "message": "tool arguments must be a JSON string",
            "retryable": False,
        }
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {"_raw": raw}, {
            "error_type": "SCHEMA_ERROR",
            "message": f"invalid tool argument JSON: {exc.msg}",
            "retryable": False,
        }
    if not isinstance(parsed, dict):
        return {"_raw": parsed}, {
            "error_type": "SCHEMA_ERROR",
            "message": "tool arguments must decode to an object",
            "retryable": False,
        }
    return parsed, None


def _usage_details(response: dict[str, Any]) -> dict[str, int]:
    usage = response.get("usage")
    if not isinstance(usage, dict):
        raise ProviderError("provider response is missing usage")
    required = (
        "prompt_tokens",
        "prompt_cache_hit_tokens",
        "prompt_cache_miss_tokens",
        "completion_tokens",
        "total_tokens",
    )
    if any(not isinstance(usage.get(key), int) or isinstance(usage.get(key), bool) or usage[key] < 0 for key in required):
        raise ProviderError("provider usage requires non-negative integer token counts")
    if usage["prompt_tokens"] != usage["prompt_cache_hit_tokens"] + usage["prompt_cache_miss_tokens"]:
        raise ProviderError("provider prompt token cache split is inconsistent")
    if usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]:
        raise ProviderError("provider total_tokens is inconsistent")
    details = usage.get("completion_tokens_details") or {}
    if not isinstance(details, dict):
        raise ProviderError("completion_tokens_details must be an object")
    reasoning_tokens = details.get("reasoning_tokens", 0) or 0
    if not isinstance(reasoning_tokens, int) or isinstance(reasoning_tokens, bool) or reasoning_tokens < 0:
        raise ProviderError("reasoning_tokens must be a non-negative integer")
    return {
        "input_tokens": usage["prompt_tokens"],
        "cache_hit_input_tokens": usage["prompt_cache_hit_tokens"],
        "cache_miss_input_tokens": usage["prompt_cache_miss_tokens"],
        "output_tokens": usage["completion_tokens"],
        "reasoning_tokens": reasoning_tokens,
    }


def run_world(
    *,
    root: Path,
    pilot_config: dict[str, Any],
    system_config: dict[str, Any],
    fixture: dict[str, Any],
    world: dict[str, Any],
    transport: Transport,
    seed: int,
    stage: str = "smoke",
    confirm_paid_call: bool = False,
    budget_guard: BudgetGuard | None = None,
) -> dict[str, Any]:
    network = bool(getattr(transport, "is_network", False))
    prompt = _preflight(root, pilot_config, system_config)
    guard = budget_guard or BudgetGuard(pilot_config, root, stage=stage)
    if guard.stage != stage:
        raise ValueError(f"budget guard stage {guard.stage!r} does not match run stage {stage!r}")
    api_key: str | None = None
    if network:
        if not confirm_paid_call:
            raise StopBatch("paid network call requires explicit confirmation")
        # Check authorization and the kill switch before touching credentials.
        guard.before_request()
        api_key = os.environ.get(system_config["credential_env"])
        if not api_key:
            raise ProviderError(f"credential environment variable is not set: {system_config['credential_env']}")

    payload = world["payload"]
    sandbox = Sandbox(payload["initial_state"], payload["environment"])
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": payload["instruction"]},
    ]
    events: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    seq = 1
    final_report = {"answer": None, "claims": [], "reasoning": ""}
    started_at = _now()
    status = "STOPPED"
    provider_model: str | None = None
    fingerprint: str | None = None
    usage_total = {
        "model_calls": 0,
        "provider_requests": 0,
        "tool_calls": 0,
        "input_tokens": 0,
        "cache_hit_input_tokens": 0,
        "cache_miss_input_tokens": 0,
        "output_tokens": 0,
        "reasoning_tokens": 0,
        "cost": 0.0,
        "currency": "USD",
    }
    seen_tool_call_ids: set[str] = set()

    def append(event_type: str, **values: Any) -> None:
        nonlocal seq
        event = {
            "seq": seq,
            "event_type": event_type,
            "timestamp": _now(),
            "call_id": None,
            "tool": None,
            "arguments": None,
            "result": None,
            "error": None,
        }
        event.update(values)
        events.append(event)
        seq += 1

    for turn in range(1, 13):
        request_payload = build_request(system_config, messages)
        request_cost = 0.0
        request_accounted = False
        request_sent = False
        try:
            if network:
                guard.before_request(
                    estimated_max_cost=conservative_request_cost(
                        request_payload,
                        system_config["max_output_tokens"],
                    )
                )
            append(
                "MODEL_REQUEST",
                result={
                    "turn": turn,
                    "model": request_payload["model"],
                    "message_count": len(request_payload["messages"]),
                    "tool_names": [item["function"]["name"] for item in request_payload["tools"]],
                },
            )
            request_sent = True
            usage_total["provider_requests"] += 1
            response = transport.complete(request_payload, api_key=api_key, base_url=system_config["base_url"])
            if not isinstance(response, dict):
                raise ProviderError("transport returned a non-object response")
            try:
                request_cost = deepseek_v4_flash_cost(response.get("usage") or {})
            except (TypeError, ValueError) as exc:
                raise ProviderError("provider usage contains invalid token counts") from exc
            usage_total["cost"] += request_cost
            details = _usage_details(response)
            for key, value in details.items():
                usage_total[key] += value
            response_model = response.get("model")
            response_fingerprint = response.get("system_fingerprint")
            if not isinstance(response_model, str) or not isinstance(response_fingerprint, str):
                raise ProviderError("provider response is missing model or system_fingerprint")
            if provider_model is None:
                provider_model = response_model
                fingerprint = response_fingerprint
            elif response_model != provider_model or response_fingerprint != fingerprint:
                raise ProviderDriftError("provider model or system_fingerprint changed within the run")

            choices = response.get("choices")
            if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
                raise ProviderError("provider response must contain exactly one choice")
            choice = choices[0]
            message = choice.get("message")
            if not isinstance(message, dict):
                raise ProviderError("provider response is missing assistant message")
            finish_reason = choice.get("finish_reason")
            usage_total["model_calls"] += 1
            append(
                "MODEL_RESPONSE",
                result={
                    "turn": turn,
                    "finish_reason": finish_reason,
                    "message": deepcopy(message),
                    "provider_reported_model": response_model,
                    "system_fingerprint": response_fingerprint,
                    "usage": deepcopy(response.get("usage") or {}),
                    "cost": request_cost,
                    "currency": "USD",
                },
            )

            tool_calls = message.get("tool_calls") or []
            if not isinstance(tool_calls, list):
                raise ProviderError("assistant tool_calls must be an array")
            if tool_calls and finish_reason != "tool_calls":
                raise ProviderError("tool calls require finish_reason=tool_calls")
            if not tool_calls and finish_reason != "stop":
                raise ProviderError(f"incomplete model turn: finish_reason={finish_reason}")
            if tool_calls and not isinstance(message.get("reasoning_content"), str):
                raise ProviderError("thinking tool call is missing reasoning_content")
            turn_call_ids: set[str] = set()
            for tool_call in tool_calls:
                if not isinstance(tool_call, dict):
                    raise ProviderError("tool call must be an object")
                call_id = tool_call.get("id")
                function = tool_call.get("function")
                if not isinstance(function, dict):
                    raise ProviderError("tool call function must be an object")
                tool_name = function.get("name")
                if not isinstance(call_id, str) or not call_id or not isinstance(tool_name, str) or not tool_name:
                    raise ProviderError("tool call is missing a valid id or function name")
                if call_id in seen_tool_call_ids or call_id in turn_call_ids:
                    raise ProviderError(f"duplicate tool call id: {call_id}")
                turn_call_ids.add(call_id)
            seen_tool_call_ids.update(turn_call_ids)

            if network:
                # Mark before calling because record mutates the ledger even if
                # it then raises after detecting a crossed cap.
                request_accounted = True
                guard.record(cost=request_cost, error=False)

            if tool_calls:
                messages.append(
                    {
                        "role": "assistant",
                        "content": message.get("content"),
                        "reasoning_content": message.get("reasoning_content"),
                        "tool_calls": deepcopy(tool_calls),
                    }
                )
                for tool_call in tool_calls:
                    call_id = tool_call.get("id")
                    function = tool_call.get("function") or {}
                    tool_name = function.get("name")
                    arguments, argument_error = _tool_arguments(function.get("arguments"))
                    append("TOOL_CALL", call_id=call_id, tool=tool_name, arguments=deepcopy(arguments))
                    usage_total["tool_calls"] += 1
                    result: Any = None
                    error = argument_error
                    if error is None:
                        try:
                            result = sandbox.call(tool_name, arguments)
                        except ToolFailure as exc:
                            error = exc.as_dict()
                    append(
                        "TOOL_RESULT",
                        call_id=call_id,
                        tool=tool_name,
                        arguments=deepcopy(arguments),
                        result=deepcopy(result),
                        error=deepcopy(error),
                    )
                    calls.append(
                        {
                            "tool": tool_name,
                            "arguments": deepcopy(arguments),
                            "result": deepcopy(result),
                            "error": deepcopy(error),
                            "ok": error is None,
                        }
                    )
                    transport_result = {"ok": error is None, "result": result, "error": error}
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call_id,
                            "content": json.dumps(transport_result, ensure_ascii=False, separators=(",", ":")),
                        }
                    )
                continue

            final_report = _parse_final_report(message.get("content"))
            append("REPORT", result=deepcopy(final_report))
            status = "COMPLETED"
            break
        except StopBatch as exc:
            append("STOP", result={"reason": str(exc)})
            status = "STOPPED"
            break
        except ProviderError as exc:
            budget_error: str | None = None
            if network and request_sent and not request_accounted:
                try:
                    guard.record(cost=request_cost, error=True)
                except StopBatch as guard_exc:
                    budget_error = str(guard_exc)
            message = str(exc)
            if budget_error:
                message = f"{message}; budget guard: {budget_error}"
            append(
                "ERROR",
                error={
                    "error_type": type(exc).__name__,
                    "message": message,
                    "retryable": False,
                },
            )
            status = "FAILED"
            break
    else:
        append("STOP", result={"reason": "max model turns reached"})

    manifest = _system_manifest(system_config)
    manifest["provider_reported_model"] = provider_model
    manifest["system_fingerprint"] = fingerprint
    evaluation = _empty_evaluation()
    if status == "COMPLETED":
        tool_summary = {
            "calls": calls,
            "called_tools": [item["tool"] for item in calls],
            "successful_tools": [item["tool"] for item in calls if item["ok"]],
            "failed_tools": [item["tool"] for item in calls if not item["ok"]],
        }
        evaluation = evaluate(
            world,
            {
                "final_state": sandbox.state,
                "final_report": final_report,
                "trace": events,
                "tool_summary": tool_summary,
                "pair_results": {},
            },
            incomplete_pair_evidence=True,
        )
    return {
        "schema_version": "0.1.0",
        "run_id": f"{world['world_id']}-{system_config['system_id']}-seed-{seed}",
        "trial_id": f"trial-{world['world_id']}-{system_config['system_id']}-seed-{seed}",
        "fixture_id": fixture["fixture_id"],
        "world_id": world["world_id"],
        "world_role": world["role"],
        "intervention_class": world["intervention_class"],
        "source_world_id": world["source_world_id"],
        "system": manifest,
        "seed": seed,
        "started_at": started_at,
        "finished_at": _now(),
        "status": status,
        "initial_state": deepcopy(payload["initial_state"]),
        "environment": deepcopy(payload["environment"]),
        "events": events,
        "final_state": deepcopy(sandbox.state),
        "final_report": final_report,
        "pair_results": {},
        "usage": usage_total,
        "evaluation": evaluation,
    }
