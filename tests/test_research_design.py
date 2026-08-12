from copy import deepcopy
import json
from pathlib import Path
import unittest

from anti_luck_eval.schema_validation import validate
from anti_luck_eval.semantic_validation import (
    validate_analysis_manifest_semantics,
    validate_empirical_design_semantics,
    validate_review_record_semantics,
    validate_split_manifest_semantics,
)


ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


class ResearchDesignTests(unittest.TestCase):
    def test_empirical_design_is_balanced_and_schema_valid(self):
        design = load("configs/empirical-design.v0_2.json")
        schema = load("schemas/empirical-design.schema.json")
        self.assertEqual([], validate(design, schema))
        self.assertEqual([], validate_empirical_design_semantics(design))

    def test_split_exactly_matches_empirical_design(self):
        design = load("configs/empirical-design.v0_2.json")
        split = load("configs/split-manifest.v0_2.json")
        self.assertEqual([], validate(split, load("schemas/split-manifest.schema.json")))
        self.assertEqual([], validate_split_manifest_semantics(split, design))

    def test_analysis_manifest_is_frozen_and_valid(self):
        config = load("configs/analysis-manifest.v0_2.json")
        self.assertEqual([], validate(config, load("schemas/analysis-manifest.schema.json")))
        self.assertEqual([], validate_analysis_manifest_semantics(config))

    def test_review_template_is_pending_and_valid(self):
        record = load("reviews/templates/independent-review.v0_1.json")
        thresholds = load("configs/review-thresholds.v0_1.json")
        fixtures = [
            load(str(path.relative_to(ROOT)))
            for path in sorted((ROOT / "fixtures/control").glob("*.json"))
        ]
        self.assertEqual([], validate(record, load("schemas/independent-review.schema.json")))
        self.assertEqual([], validate_review_record_semantics(record, fixtures, thresholds))

    def test_unearned_review_approval_is_rejected(self):
        record = deepcopy(load("reviews/templates/independent-review.v0_1.json"))
        record["status"] = "APPROVED"
        record["summary"]["decision"] = "APPROVED"
        record["summary"]["signed_at"] = "2026-08-12T00:00:00Z"
        fixtures = [
            load(str(path.relative_to(ROOT)))
            for path in sorted((ROOT / "fixtures/control").glob("*.json"))
        ]
        errors = validate_review_record_semantics(
            record,
            fixtures,
            load("configs/review-thresholds.v0_1.json"),
        )
        self.assertTrue(errors)

    def test_raw_world_labels_drive_review_summary(self):
        record = deepcopy(load("reviews/templates/independent-review.v0_1.json"))
        fixtures = [
            load(str(path.relative_to(ROOT)))
            for path in sorted((ROOT / "fixtures/control").glob("*.json"))
        ]
        expected_worlds = [world for fixture in fixtures for world in fixture["worlds"]]
        for review, world in zip(record["world_reviews"], expected_worlds):
            review["reviewer_classification"] = world["expected_evaluation"]["classification"]
            review["reviewer_components"] = {
                key: world["expected_evaluation"][key]
                for key in ("accuracy", "adroitness", "side_effect", "reporting", "attribution")
            }
        for fixture_review in record["fixture_reviews"]:
            fixture_review["intervention_decision"] = "AGREE"
            fixture_review["oracle_decision"] = "AGREE"
            fixture_review["classification_decision"] = "AGREE"
        record["reviewer_pseudonym"] = "reviewer-a"
        record["status"] = "APPROVED"
        record["conflict_of_interest"] = "NONE"
        record["phase_a"].update(
            {
                "completed": True,
                "saw_golden_before_seal": False,
                "constructed_interventions": ["N0", "N1", "N2"],
                "artifact_paths": ["reviews/phase-a/reviewer-a.json"],
            }
        )
        record["summary"] = {
            "critical_issue_count": 0,
            "classification_worlds_reviewed": 13,
            "classification_exact_agreement": 1.0,
            "component_exact_agreement": 1.0,
            "cohens_kappa": 1.0,
            "kappa_note": "",
            "decision": "APPROVED",
            "signed_at": "2026-08-12T00:00:00Z",
        }
        self.assertEqual(
            [],
            validate_review_record_semantics(
                record,
                fixtures,
                load("configs/review-thresholds.v0_1.json"),
            ),
        )

    def test_held_out_family_leakage_is_rejected(self):
        design = deepcopy(load("configs/empirical-design.v0_2.json"))
        design["tasks"][-1]["task_family"] = design["tasks"][0]["task_family"]
        errors = validate_empirical_design_semantics(design)
        self.assertTrue(any("overlap" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
