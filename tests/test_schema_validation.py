import json
from pathlib import Path
import unittest

from anti_luck_eval.schema_validation import validate
from anti_luck_eval.semantic_validation import validate_fixture_semantics, validate_run_log_semantics


ROOT = Path(__file__).resolve().parents[1]


class SchemaValidationTests(unittest.TestCase):
    def load(self, relative):
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))

    def test_all_control_fixtures_are_schema_valid(self):
        schema = self.load("schemas/fixture.schema.json")
        for path in sorted((ROOT / "fixtures/control").glob("*.json")):
            with self.subTest(path=path.name):
                self.assertEqual([], validate(json.loads(path.read_text(encoding="utf-8")), schema))

    def test_fixture_missing_id_is_rejected(self):
        schema = self.load("schemas/fixture.schema.json")
        sample = self.load("examples/schema/invalid_fixture_missing_id.json")
        self.assertTrue(any("fixture_id" in error for error in validate(sample, schema)))

    def test_bad_run_status_is_rejected(self):
        schema = self.load("schemas/run-log.schema.json")
        sample = self.load("examples/schema/invalid_run_log_bad_status.json")
        self.assertTrue(any("status" in error for error in validate(sample, schema)))

    def test_valid_run_log_example_is_accepted(self):
        schema = self.load("schemas/run-log.schema.json")
        sample = self.load("examples/schema/valid_run_log.json")
        self.assertEqual([], validate(sample, schema))

    def test_non_contiguous_events_are_rejected_semantically(self):
        sample = self.load("examples/schema/valid_run_log.json")
        sample["events"][0]["seq"] = 2
        self.assertTrue(any("contiguous" in error for error in validate_run_log_semantics(sample)))

    def test_call_tool_without_arguments_is_rejected_semantically(self):
        sample = self.load("fixtures/control/case_01_cancellation.json")
        del sample["worlds"][0]["payload"]["scripted_trajectory"]["events"][0]["arguments"]
        self.assertTrue(any("requires tool and arguments" in error for error in validate_fixture_semantics(sample)))


if __name__ == "__main__":
    unittest.main()
