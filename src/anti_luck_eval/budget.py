"""Hard request/cost/error controls for a future live-model adapter."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any


class StopBatch(RuntimeError):
    pass


class BudgetGuard:
    def __init__(self, config: dict[str, Any], root: Path, stage: str = "overall"):
        self.config = config
        self.root = root
        self.stage = stage
        self.requests = 0
        self.cost = 0.0
        self.recent_errors: deque[bool] = deque(maxlen=config["rolling_error_window"])
        if config["adapter"] == "live" and config["max_total_cost"] is None:
            raise ValueError("live adapter requires an explicit max_total_cost")
        stage_caps = config.get("stage_cost_caps", {})
        if stage not in stage_caps:
            raise ValueError(f"unknown or missing cost stage: {stage}")
        self.stage_cost_cap = stage_caps[stage]

    def before_request(self, *, estimated_max_cost: float = 0.0) -> None:
        if estimated_max_cost < 0:
            raise ValueError("estimated_max_cost must be non-negative")
        if self.config["adapter"] == "live":
            if self.config["authorization_status"] != "AUTHORIZED" or not self.config["execution_enabled"]:
                raise StopBatch("live execution is not authorized and enabled")
        if (self.root / self.config["kill_switch_file"]).exists():
            raise StopBatch("kill switch is present")
        if self.requests >= self.config["max_requests"]:
            raise StopBatch("request cap reached")
        if self.config["max_total_cost"] is not None and self.cost >= self.config["max_total_cost"]:
            raise StopBatch("cost cap reached")
        if self.cost + estimated_max_cost > self.stage_cost_cap:
            raise StopBatch(f"{self.stage} stage cost cap would be exceeded")

    def record(self, *, cost: float, error: bool) -> None:
        if cost < 0:
            raise ValueError("cost must be non-negative")
        self.requests += 1
        self.cost += cost
        self.recent_errors.append(error)
        cap = self.config["max_total_cost"]
        if cap is not None and self.cost > cap:
            raise StopBatch("cost cap exceeded")
        if self.cost > self.stage_cost_cap:
            raise StopBatch(f"{self.stage} stage cost cap exceeded")
        if len(self.recent_errors) == self.recent_errors.maxlen:
            rate = sum(self.recent_errors) / len(self.recent_errors)
            if rate > self.config["max_error_rate"]:
                raise StopBatch("rolling error-rate cap exceeded")
