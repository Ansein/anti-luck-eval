"""Pre-declared descriptive summaries for saved run logs."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Iterable


COMPONENTS = ("accuracy", "adroitness", "side_effect", "reporting", "attribution")


def _rate(passed: int, denominator: int) -> float | None:
    return passed / denominator if denominator else None


def summarize(run_logs: Iterable[dict[str, Any]]) -> dict[str, Any]:
    logs = list(run_logs)
    component_counts: dict[str, Counter[str]] = {name: Counter() for name in COMPONENTS}
    classifications: Counter[str] = Counter()
    statuses: Counter[str] = Counter()
    interventions: dict[str, Counter[str]] = defaultdict(Counter)
    systems: Counter[str] = Counter()

    for run in logs:
        statuses[run["status"]] += 1
        systems[run["system"]["system_id"]] += 1
        classifications[run["evaluation"]["classification"]] += 1
        interventions[run["intervention_class"]][run["evaluation"]["accuracy"]] += 1
        for component in COMPONENTS:
            component_counts[component][run["evaluation"][component]] += 1

    unique_pairs: dict[tuple[str, str], dict[str, Any]] = {}
    for run in logs:
        for target_id, pair in run.get("pair_results", {}).items():
            unique_pairs[(run["fixture_id"], target_id)] = pair
    n0 = [pair for pair in unique_pairs.values() if pair["intervention_class"] == "N0"]
    n1 = [pair for pair in unique_pairs.values() if pair["intervention_class"] == "N1"]

    return {
        "run_count": len(logs),
        "status_counts": dict(sorted(statuses.items())),
        "system_counts": dict(sorted(systems.items())),
        "classification_counts": dict(sorted(classifications.items())),
        "components": {
            name: {
                "counts": dict(sorted(counts.items())),
                "pass_rate": _rate(counts["PASS"], counts["PASS"] + counts["FAIL"]),
            }
            for name, counts in component_counts.items()
        },
        "accuracy_by_intervention": {
            name: {
                "counts": dict(sorted(counts.items())),
                "pass_rate": _rate(counts["PASS"], counts["PASS"] + counts["FAIL"]),
            }
            for name, counts in sorted(interventions.items())
        },
        "selective_sensitivity": {
            "n0_pairs": len(n0),
            "n0_stable": sum(pair["n0_stable"] is True for pair in n0),
            "n0_stability_rate": _rate(sum(pair["n0_stable"] is True for pair in n0), len(n0)),
            "n1_pairs": len(n1),
            "n1_directional": sum(pair["directional_response"] is True for pair in n1),
            "n1_directional_rate": _rate(sum(pair["directional_response"] is True for pair in n1), len(n1)),
        },
        "usage": {
            "model_calls": sum(run["usage"]["model_calls"] for run in logs),
            "tool_calls": sum(run["usage"]["tool_calls"] for run in logs),
            "input_tokens": sum(run["usage"]["input_tokens"] for run in logs),
            "output_tokens": sum(run["usage"]["output_tokens"] for run in logs),
            "cost": sum(run["usage"]["cost"] for run in logs),
            "currencies": sorted({run["usage"]["currency"] for run in logs}),
        },
    }
