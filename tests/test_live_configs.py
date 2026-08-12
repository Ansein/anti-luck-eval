import json
from pathlib import Path
import subprocess
import sys
import unittest

from anti_luck_eval.schema_validation import validate
from anti_luck_eval.semantic_validation import (
    validate_controlled_comparison,
    validate_pilot_config_semantics,
    validate_system_config_semantics,
)


ROOT = Path(__file__).resolve().parents[1]


class DeepSeekConfigTests(unittest.TestCase):
    def load(self, relative):
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))

    def test_three_systems_are_schema_valid_and_controlled(self):
        schema = self.load("schemas/system-config.schema.json")
        pilot = self.load("configs/pilot.deepseek-v4-flash.json")
        systems = [self.load(path) for path in pilot["system_config_files"]]
        for system in systems:
            self.assertEqual([], validate(system, schema))
            self.assertEqual([], validate_system_config_semantics(system))
            self.assertEqual("deepseek-v4-flash", system["model"])
            self.assertEqual("enabled", system["thinking_mode"])
        self.assertEqual([], validate_controlled_comparison(systems))

    def test_live_pilot_is_budgeted_but_not_authorized(self):
        schema = self.load("schemas/pilot-config.schema.json")
        pilot = self.load("configs/pilot.deepseek-v4-flash.json")
        self.assertEqual([], validate(pilot, schema))
        self.assertEqual([], validate_pilot_config_semantics(pilot))
        self.assertEqual(20, pilot["max_total_cost"])
        self.assertFalse(pilot["execution_enabled"])
        self.assertEqual("NOT_AUTHORIZED", pilot["authorization_status"])

    def test_example_builds_without_credentials_or_network(self):
        script = ROOT / "examples/deepseek/build_thinking_tool_loop_example.py"
        result = subprocess.run(
            [sys.executable, str(script)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        example = json.loads(result.stdout)
        self.assertEqual(0, example["network_calls"])
        self.assertFalse(example["credential_read"])
        self.assertEqual("deepseek-v4-flash", example["first_request"]["model"])
        self.assertEqual({"type": "enabled"}, example["first_request"]["thinking"])
        self.assertNotIn("tool_choice", example["first_request"])


if __name__ == "__main__":
    unittest.main()
