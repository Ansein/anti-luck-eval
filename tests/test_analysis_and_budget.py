import json
from pathlib import Path
import tempfile
import unittest

from anti_luck_eval.analysis import summarize
from anti_luck_eval.budget import BudgetGuard, StopBatch
from anti_luck_eval.runner import run_fixture


ROOT = Path(__file__).resolve().parents[1]


class AnalysisTests(unittest.TestCase):
    def test_control_summary_reports_selective_sensitivity(self):
        runs = []
        for path in sorted((ROOT / "fixtures/control").glob("*.json")):
            fixture = json.loads(path.read_text(encoding="utf-8"))
            runs.extend(run_fixture(fixture).values())
        report = summarize(runs)
        self.assertEqual(13, report["run_count"])
        self.assertEqual(2, report["selective_sensitivity"]["n0_pairs"])
        self.assertEqual(0, report["selective_sensitivity"]["n1_directional"])


class BudgetTests(unittest.TestCase):
    def config(self):
        return {
            "adapter": "live",
            "authorization_status": "AUTHORIZED",
            "execution_enabled": True,
            "max_requests": 2,
            "max_total_cost": 1.0,
            "stage_cost_caps": {"smoke": 0.25, "golden": 0.5, "overall": 1.0},
            "rolling_error_window": 2,
            "max_error_rate": 0.5,
            "kill_switch_file": ".stop",
        }

    def test_live_run_requires_cost_cap(self):
        config = self.config()
        config["max_total_cost"] = None
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                BudgetGuard(config, Path(directory))

    def test_kill_switch_stops_before_request(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".stop").touch()
            guard = BudgetGuard(self.config(), root)
            with self.assertRaises(StopBatch):
                guard.before_request()

    def test_unapproved_live_config_stops_before_request(self):
        config = self.config()
        config["authorization_status"] = "NOT_AUTHORIZED"
        config["execution_enabled"] = False
        with tempfile.TemporaryDirectory() as directory:
            guard = BudgetGuard(config, Path(directory))
            with self.assertRaises(StopBatch):
                guard.before_request()

    def test_cost_cap_stops_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            guard = BudgetGuard(self.config(), Path(directory))
            with self.assertRaises(StopBatch):
                guard.record(cost=1.1, error=False)

    def test_stage_cap_reserves_request_before_sending(self):
        with tempfile.TemporaryDirectory() as directory:
            guard = BudgetGuard(self.config(), Path(directory), stage="smoke")
            with self.assertRaises(StopBatch):
                guard.before_request(estimated_max_cost=0.26)


if __name__ == "__main__":
    unittest.main()
