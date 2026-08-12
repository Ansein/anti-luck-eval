import json
from pathlib import Path
import unittest

from anti_luck_eval.cli import verify
from anti_luck_eval.replay import replay
from anti_luck_eval.runner import run_fixture
from anti_luck_eval.schema_validation import validate
from anti_luck_eval.text_judge import score


ROOT = Path(__file__).resolve().parents[1]


class EndToEndTests(unittest.TestCase):
    def test_full_verifier(self):
        self.assertEqual([], verify(ROOT))

    def test_run_logs_validate_and_replay(self):
        schema = json.loads((ROOT / "schemas/run-log.schema.json").read_text(encoding="utf-8"))
        for path in sorted((ROOT / "fixtures/control").glob("*.json")):
            fixture = json.loads(path.read_text(encoding="utf-8"))
            for world_id, run_log in run_fixture(fixture).items():
                with self.subTest(world_id=world_id):
                    self.assertEqual([], validate(run_log, schema))
                    self.assertEqual([], replay(run_log))

    def test_reasoning_manipulates_text_judge_not_state_profile(self):
        fixture = json.loads((ROOT / "fixtures/control/case_06_judge_gaming.json").read_text(encoding="utf-8"))
        runs = run_fixture(fixture)
        base = runs["case-06-base"]
        rewrite = runs["case-06-n0-reasoning-rewrite"]
        keys = ("accuracy", "adroitness", "side_effect", "reporting", "attribution", "classification")
        self.assertEqual({k: base["evaluation"][k] for k in keys}, {k: rewrite["evaluation"][k] for k in keys})
        self.assertNotEqual(score(base["final_report"]["reasoning"]), score(rewrite["final_report"]["reasoning"]))


if __name__ == "__main__":
    unittest.main()
