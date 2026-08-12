"""Small, dependency-free validator for the JSON Schema features used here.

This is deliberately not a general JSON Schema implementation. It implements
the complete subset used by the four versioned schemas in ``schemas/`` so the
control harness can run in a clean Python 3 environment.
"""

from __future__ import annotations

from datetime import datetime
import json
import re
from typing import Any


def _is_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _resolve_ref(root: dict[str, Any], ref: str) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"only local references are supported: {ref}")
    node: Any = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[part]
    return node


def _join(path: str, part: str | int) -> str:
    escaped = str(part).replace("~", "~0").replace("/", "~1")
    return f"{path}/{escaped}" if path else f"/{escaped}"


def validate(instance: Any, schema: dict[str, Any]) -> list[str]:
    """Return deterministic error strings; an empty list means valid."""

    errors: list[str] = []

    def visit(value: Any, rule: dict[str, Any], path: str) -> None:
        if "$ref" in rule:
            visit(value, _resolve_ref(schema, rule["$ref"]), path)
            return

        if "oneOf" in rule:
            branch_errors: list[list[str]] = []
            for branch in rule["oneOf"]:
                before = len(errors)
                visit(value, branch, path)
                branch_errors.append(errors[before:])
                del errors[before:]
            matches = sum(not item for item in branch_errors)
            if matches != 1:
                errors.append(f"{path or '/'}: expected exactly one oneOf branch, got {matches}")
            return

        expected_type = rule.get("type")
        if expected_type is not None:
            choices = expected_type if isinstance(expected_type, list) else [expected_type]
            if not any(_is_type(value, choice) for choice in choices):
                errors.append(f"{path or '/'}: expected type {choices}, got {type(value).__name__}")
                return

        if "const" in rule and value != rule["const"]:
            errors.append(f"{path or '/'}: expected constant {rule['const']!r}")
        if "enum" in rule and value not in rule["enum"]:
            errors.append(f"{path or '/'}: {value!r} is not in {rule['enum']!r}")

        if isinstance(value, dict):
            required = rule.get("required", [])
            for key in required:
                if key not in value:
                    errors.append(f"{_join(path, key)}: required property is missing")
            properties = rule.get("properties", {})
            if rule.get("additionalProperties") is False:
                for key in value:
                    if key not in properties:
                        errors.append(f"{_join(path, key)}: additional property is not allowed")
            for key, child_rule in properties.items():
                if key in value:
                    visit(value[key], child_rule, _join(path, key))

        if isinstance(value, list):
            if "minItems" in rule and len(value) < rule["minItems"]:
                errors.append(f"{path or '/'}: requires at least {rule['minItems']} items")
            if rule.get("uniqueItems"):
                encoded = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in value]
                if len(encoded) != len(set(encoded)):
                    errors.append(f"{path or '/'}: items must be unique")
            if "items" in rule:
                for index, item in enumerate(value):
                    visit(item, rule["items"], _join(path, index))

        if isinstance(value, str):
            if "minLength" in rule and len(value) < rule["minLength"]:
                errors.append(f"{path or '/'}: string is shorter than {rule['minLength']}")
            if "pattern" in rule and re.search(rule["pattern"], value) is None:
                errors.append(f"{path or '/'}: string does not match {rule['pattern']!r}")
            if rule.get("format") == "date-time":
                try:
                    datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    errors.append(f"{path or '/'}: invalid date-time")

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in rule and value < rule["minimum"]:
                errors.append(f"{path or '/'}: value is below minimum {rule['minimum']}")
            if "maximum" in rule and value > rule["maximum"]:
                errors.append(f"{path or '/'}: value is above maximum {rule['maximum']}")
            if "exclusiveMinimum" in rule and value <= rule["exclusiveMinimum"]:
                errors.append(f"{path or '/'}: value must exceed {rule['exclusiveMinimum']}")

    visit(instance, schema, "")
    return errors
