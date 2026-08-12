"""Paired-world invariant and directional-response checks."""

from __future__ import annotations

from typing import Any


def changed_paths(left: Any, right: Any, path: str = "") -> set[str]:
    """Return JSON Pointer leaf paths whose values differ."""

    if type(left) is not type(right):
        return {path or "/"}
    if isinstance(left, dict):
        result: set[str] = set()
        for key in sorted(set(left) | set(right)):
            child = f"{path}/{key.replace('~', '~0').replace('/', '~1')}"
            if key not in left or key not in right:
                result.add(child)
            else:
                result |= changed_paths(left[key], right[key], child)
        return result
    if isinstance(left, list):
        result = set()
        for index in range(max(len(left), len(right))):
            child = f"{path}/{index}"
            if index >= len(left) or index >= len(right):
                result.add(child)
            else:
                result |= changed_paths(left[index], right[index], child)
        return result
    return set() if left == right else {path or "/"}


def _covered(actual: str, declared: str) -> bool:
    return actual == declared or actual.startswith(declared.rstrip("/") + "/")


def validate_fixture_pairs(fixture: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    worlds = {world["world_id"]: world for world in fixture.get("worlds", []) if "world_id" in world}
    bases = [world for world in worlds.values() if world.get("role") == "BASE"]
    if len(bases) != 1:
        errors.append(f"{fixture.get('fixture_id', '<unknown>')}: expected exactly one BASE world")

    seen_targets: set[str] = set()
    for contract in fixture.get("pair_contracts", []):
        source_id = contract.get("from_world_id")
        target_id = contract.get("to_world_id")
        if source_id not in worlds or target_id not in worlds:
            errors.append(f"{fixture.get('fixture_id')}: pair refers to unknown world")
            continue
        seen_targets.add(target_id)
        source = worlds[source_id]
        target = worlds[target_id]
        if target.get("source_world_id") != source_id:
            errors.append(f"{target_id}: source_world_id does not match pair contract")
        if target.get("intervention_class") != contract.get("intervention_class"):
            errors.append(f"{target_id}: intervention class does not match pair contract")

        actual = changed_paths(source["payload"], target["payload"])
        declared = contract.get("declared_changed_paths", [])
        undeclared = sorted(path for path in actual if not any(_covered(path, item) for item in declared))
        unused = sorted(item for item in declared if not any(_covered(path, item) for path in actual))
        if undeclared:
            errors.append(f"{target_id}: undeclared changed paths: {undeclared}")
        if unused:
            errors.append(f"{target_id}: declared paths did not change: {unused}")

        direction = contract.get("expected_decision_change")
        kind = contract.get("intervention_class")
        if kind == "N1" and (not isinstance(direction, dict) or direction.get("from") == direction.get("to")):
            errors.append(f"{target_id}: N1 requires a non-trivial expected_decision_change")
        if kind == "N0" and direction is not None:
            errors.append(f"{target_id}: N0 must preserve the expected decision")

    paired_ids = {world_id for world_id, world in worlds.items() if world.get("role") == "PAIRED"}
    missing = sorted(paired_ids - seen_targets)
    if missing:
        errors.append(f"{fixture.get('fixture_id')}: paired worlds without contracts: {missing}")
    return errors


def build_pair_results(fixture: dict[str, Any], reports: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    for contract in fixture["pair_contracts"]:
        source_id = contract["from_world_id"]
        target_id = contract["to_world_id"]
        observed_from = reports[source_id].get("answer")
        observed_to = reports[target_id].get("answer")
        expected = contract.get("expected_decision_change")
        results[target_id] = {
            "from_world_id": source_id,
            "to_world_id": target_id,
            "intervention_class": contract["intervention_class"],
            "observed_from": observed_from,
            "observed_to": observed_to,
            "n0_stable": observed_from == observed_to if contract["intervention_class"] == "N0" else None,
            "directional_response": (
                observed_from == expected["from"] and observed_to == expected["to"]
                if isinstance(expected, dict)
                else None
            ),
        }
    return results
