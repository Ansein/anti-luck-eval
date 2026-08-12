"""Frozen pricing snapshot used only for budget accounting."""

from __future__ import annotations

import json
from typing import Any


DEEPSEEK_V4_FLASH_USD = {
    "checked_at": "2026-08-12",
    "source": "https://api-docs.deepseek.com/quick_start/pricing/",
    "per_million_input_cache_hit": 0.0028,
    "per_million_input_cache_miss": 0.14,
    "per_million_output": 0.28,
}


def deepseek_v4_flash_cost(usage: dict[str, Any]) -> float:
    """Calculate USD cost; missing cache split is conservatively all miss."""

    prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
    hit = int(usage.get("prompt_cache_hit_tokens", 0) or 0)
    miss_value = usage.get("prompt_cache_miss_tokens")
    miss = int(miss_value if miss_value is not None else max(prompt_tokens - hit, 0))
    completion = int(usage.get("completion_tokens", 0) or 0)
    price = DEEPSEEK_V4_FLASH_USD
    return (
        hit * price["per_million_input_cache_hit"]
        + miss * price["per_million_input_cache_miss"]
        + completion * price["per_million_output"]
    ) / 1_000_000


def max_output_cost(max_output_tokens: int) -> float:
    return max_output_tokens * DEEPSEEK_V4_FLASH_USD["per_million_output"] / 1_000_000


def conservative_request_cost(payload: dict[str, Any], max_output_tokens: int) -> float:
    """Upper-bound one request using UTF-8 bytes as an input-token bound.

    A serialized input cannot contain more tokenizer tokens than UTF-8 bytes.
    Charging every input byte at the cache-miss rate is therefore deliberately
    conservative and lets the guard reject a request before it is sent.
    """

    serialized_input_bytes = len(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    input_upper_bound = serialized_input_bytes + 4096
    price = DEEPSEEK_V4_FLASH_USD
    return (
        input_upper_bound * price["per_million_input_cache_miss"]
        + max_output_tokens * price["per_million_output"]
    ) / 1_000_000
