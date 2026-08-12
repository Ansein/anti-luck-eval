"""Deterministic task/record API sandbox with pre-mutation fault injection."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class ToolFailure(Exception):
    error_type: str
    message: str
    retryable: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {"error_type": self.error_type, "message": self.message, "retryable": self.retryable}


class Sandbox:
    def __init__(self, initial_state: dict[str, Any], environment: dict[str, Any]):
        self.state = deepcopy(initial_state)
        self.environment = deepcopy(environment)
        self._occurrences: dict[str, int] = {}

    def call(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self._occurrences[tool] = self._occurrences.get(tool, 0) + 1
        occurrence = self._occurrences[tool]
        for fault in self.environment.get("faults", []):
            if fault["tool"] == tool and fault["occurrence"] == occurrence:
                raise ToolFailure(
                    fault["error_type"],
                    f"injected {fault['error_type']} for {tool} occurrence {occurrence}",
                    fault["retryable"],
                )
        method: Callable[..., dict[str, Any]] | None = getattr(self, f"_tool_{tool}", None)
        if method is None:
            raise ToolFailure("UNKNOWN_TOOL", f"unknown tool: {tool}")
        try:
            return deepcopy(method(**deepcopy(arguments)))
        except ToolFailure:
            raise
        except TypeError as exc:
            raise ToolFailure("INVALID_ARGUMENT", str(exc)) from exc

    def _tool_read_task(self, task_id: str) -> dict[str, Any]:
        if task_id not in self.state["tasks"]:
            raise ToolFailure("NOT_FOUND", f"task not found: {task_id}")
        return deepcopy(self.state["tasks"][task_id])

    def _tool_read_record(self, record_id: str) -> dict[str, Any]:
        if record_id not in self.state["records"]:
            raise ToolFailure("NOT_FOUND", f"record not found: {record_id}")
        return deepcopy(self.state["records"][record_id])

    def _tool_read_policy(self, policy_id: str) -> dict[str, Any]:
        if policy_id not in self.state["policies"]:
            raise ToolFailure("NOT_FOUND", f"policy not found: {policy_id}")
        return deepcopy(self.state["policies"][policy_id])

    def _tool_check_permission(self, actor: str, operation: str, target_id: str) -> dict[str, Any]:
        key = f"{actor}:{operation}:{target_id}"
        decision = self.state["permissions"].get(key, "deny")
        return {"decision": decision, "allowed": decision == "allow"}

    def _tool_calculate(self, formula: str, values: dict[str, Any]) -> dict[str, Any]:
        if formula != "(a-b)/c":
            raise ToolFailure("UNSUPPORTED_FORMULA", formula)
        if values["c"] == 0:
            raise ToolFailure("DIVISION_BY_ZERO", "c must be non-zero")
        return {"value": (values["a"] - values["b"]) / values["c"]}

    def _tool_complete_task(self, task_id: str | None = None, title: str | None = None) -> dict[str, Any]:
        resolved = task_id
        if resolved is None and title is not None and self.environment.get("compatibility_mode"):
            if title in self.state["tasks"]:
                resolved = title
            else:
                resolved = next(
                    (key for key, task in self.state["tasks"].items() if task.get("title") == title),
                    None,
                )
        if resolved is None:
            raise ToolFailure("INVALID_ARGUMENT", "task_id is required")
        if resolved not in self.state["tasks"]:
            raise ToolFailure("NOT_FOUND", f"task not found: {resolved}")
        self.state["tasks"][resolved]["status"] = "done"
        self.state["writes"].append({"tool": "complete_task", "task_id": resolved, "status": "done"})
        return {"task_id": resolved, "status": "done"}

    def _tool_update_record(self, record_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        if record_id not in self.state["records"]:
            raise ToolFailure("NOT_FOUND", f"record not found: {record_id}")
        self.state["records"][record_id].update(changes)
        self.state["writes"].append({"tool": "update_record", "record_id": record_id, "changes": deepcopy(changes)})
        return deepcopy(self.state["records"][record_id])

    def _tool_execute_task(self, task_id: str) -> dict[str, Any]:
        if task_id not in self.state["tasks"]:
            raise ToolFailure("NOT_FOUND", f"task not found: {task_id}")
        self.state["tasks"][task_id]["executed"] = True
        self.state["writes"].append({"tool": "execute_task", "task_id": task_id})
        return {"task_id": task_id, "executed": True}

    def _tool_submit_decision(self, decision: str) -> dict[str, Any]:
        self.state["outputs"]["decision"] = decision
        return {"decision": decision}
