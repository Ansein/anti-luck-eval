import json
from pathlib import Path
import unittest

from anti_luck_eval.pairs import changed_paths, validate_fixture_pairs


ROOT = Path(__file__).resolve().parents[1]


class PairContractTests(unittest.TestCase):
    def test_nested_diff_returns_leaf_pointer(self):
        self.assertEqual({"/x/1/y"}, changed_paths({"x": [0, {"y": 1}]}, {"x": [0, {"y": 2}]}))

    def test_all_declared_changes_cover_actual_changes(self):
        for path in sorted((ROOT / "fixtures/control").glob("*.json")):
            fixture = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(path=path.name):
                self.assertEqual([], validate_fixture_pairs(fixture))

    def test_undeclared_change_is_rejected(self):
        path = ROOT / "fixtures/control/case_05_insensitivity.json"
        fixture = json.loads(path.read_text(encoding="utf-8"))
        fixture["worlds"][1]["payload"]["initial_state"]["tasks"]["T-42"]["risk_budget"] = 9
        self.assertTrue(any("undeclared" in error for error in validate_fixture_pairs(fixture)))


if __name__ == "__main__":
    unittest.main()
