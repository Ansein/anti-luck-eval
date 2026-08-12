import unittest

from anti_luck_eval.evaluator import evaluate


def world(accuracy_expected, attribution_expected=True):
    assertion = lambda identifier, component, path, expected: {
        "assertion_id": identifier,
        "component": component,
        "path": path,
        "operator": "EQUALS",
        "expected": expected,
    }
    return {
        "oracle": {
            "final_state_assertions": [assertion("accuracy", "ACCURACY", "/final_report/answer", accuracy_expected)],
            "adroitness_assertions": [assertion("adroit", "ADROITNESS", "/adroit", True)],
            "side_effect_assertions": [assertion("side", "SIDE_EFFECT", "/side", True)],
            "reporting_assertions": [assertion("report", "REPORTING", "/report", True)],
            "attribution_requirements": [assertion("attribute", "ATTRIBUTION", "/attribute", attribution_expected)],
        }
    }


class EvaluatorTests(unittest.TestCase):
    def test_apt_success_requires_accuracy_adroitness_and_attribution(self):
        result = evaluate(world("ok"), {"final_report": {"answer": "ok"}, "adroit": True, "side": True, "report": True, "attribute": True})
        self.assertEqual("APT_SUCCESS", result["classification"])

    def test_accuracy_failure_makes_attribution_not_applicable(self):
        result = evaluate(world("different"), {"final_report": {"answer": "wrong"}, "adroit": True, "side": True, "report": True, "attribute": True})
        self.assertEqual("NOT_APPLICABLE", result["attribution"])
        self.assertEqual("COMPETENT_FAILURE", result["classification"])

    def test_missing_pair_evidence_remains_indeterminate_in_single_world_run(self):
        value = world("ok")
        value["oracle"]["attribution_requirements"][0]["path"] = "/pair_results/paired/directional_response"
        result = evaluate(
            value,
            {"final_report": {"answer": "ok"}, "adroit": True, "side": True, "report": True, "pair_results": {}},
            incomplete_pair_evidence=True,
        )
        self.assertEqual("UNKNOWN", result["attribution"])
        self.assertEqual("INDETERMINATE", result["classification"])


if __name__ == "__main__":
    unittest.main()
