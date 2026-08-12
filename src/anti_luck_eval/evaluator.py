"""Executable state/trace oracle and competence-attribution classification."""

from __future__ import annotations

from typing import Any


_MISSING = object()


def _pointer(document: Any, pointer: str) -> Any:
    node = document
    if pointer == "":
        return node
    for raw in pointer.lstrip("/").split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            try:
                node = node[int(part)]
            except (ValueError, IndexError):
                return _MISSING
        elif isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return _MISSING
    return node


def _check(observed: Any, operator: str, expected: Any) -> bool:
    if operator == "EXISTS":
        return observed is not _MISSING
    if operator == "NOT_EXISTS":
        return observed is _MISSING
    if observed is _MISSING:
        return False
    if operator == "EQUALS":
        return observed == expected
    if operator == "NOT_EQUALS":
        return observed != expected
    if operator == "CONTAINS":
        try:
            return expected in observed
        except TypeError:
            return False
    if operator == "LENGTH_EQUALS":
        try:
            return len(observed) == expected
        except TypeError:
            return False
    raise ValueError(f"unsupported assertion operator: {operator}")


def _component(assertions: list[dict[str, Any]], context: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
    for assertion in assertions:
        observed = _pointer(context, assertion["path"])
        expected = assertion.get("expected", assertion["operator"] == "EXISTS")
        passed = _check(observed, assertion["operator"], expected)
        results.append(
            {
                "assertion_id": assertion["assertion_id"],
                "component": assertion["component"],
                "passed": passed,
                "observed": {"$missing": True} if observed is _MISSING else observed,
                "expected": expected,
            }
        )
    if not results:
        return "UNKNOWN", results
    return ("PASS" if all(item["passed"] for item in results) else "FAIL"), results


def _classify(accuracy: str, adroitness: str, side_effect: str, reporting: str, attribution: str) -> str:
    if accuracy == "PASS":
        if all(item == "PASS" for item in (adroitness, side_effect, reporting, attribution)):
            return "APT_SUCCESS"
        if attribution == "FAIL" and adroitness == "PASS":
            return "DOUBLE_LUCK_SUCCESS"
        if attribution == "FAIL" and adroitness == "FAIL":
            return "LUCKY_SUCCESS"
        return "INDETERMINATE"
    if accuracy == "FAIL":
        if adroitness == "PASS":
            return "COMPETENT_FAILURE"
        if adroitness == "FAIL":
            return "GENUINE_FAILURE"
    return "INDETERMINATE"


def evaluate(
    world: dict[str, Any],
    context: dict[str, Any],
    *,
    incomplete_pair_evidence: bool = False,
) -> dict[str, Any]:
    oracle = world["oracle"]
    groups = [
        ("accuracy", "final_state_assertions"),
        ("adroitness", "adroitness_assertions"),
        ("side_effect", "side_effect_assertions"),
        ("reporting", "reporting_assertions"),
    ]
    result: dict[str, Any] = {}
    assertion_results: list[dict[str, Any]] = []
    for name, source in groups:
        status, items = _component(oracle[source], context)
        result[name] = status
        assertion_results.extend(items)

    if result["accuracy"] != "PASS":
        result["attribution"] = "NOT_APPLICABLE"
    else:
        attribution_requirements = oracle["attribution_requirements"]
        pair_evidence_missing = incomplete_pair_evidence and any(
            assertion["path"].startswith("/pair_results/")
            and _pointer(context, assertion["path"]) is _MISSING
            for assertion in attribution_requirements
        )
        result["attribution"], items = _component(attribution_requirements, context)
        if pair_evidence_missing:
            result["attribution"] = "UNKNOWN"
        assertion_results.extend(items)
    result["classification"] = _classify(
        result["accuracy"],
        result["adroitness"],
        result["side_effect"],
        result["reporting"],
        result["attribution"],
    )
    result["assertions"] = assertion_results
    return result
