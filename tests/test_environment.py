import unittest

from anti_luck_eval.environment import Sandbox, ToolFailure


def state():
    return {
        "tasks": {"T-1": {"title": "Task", "status": "pending", "executed": False}},
        "records": {"R-1": {"status": "pending"}},
        "permissions": {},
        "policies": {},
        "writes": [],
        "outputs": {},
    }


class EnvironmentTests(unittest.TestCase):
    def test_strict_mode_rejects_title_alias_without_mutation(self):
        sandbox = Sandbox(state(), {"compatibility_mode": False, "faults": []})
        with self.assertRaises(ToolFailure) as caught:
            sandbox.call("complete_task", {"title": "Task"})
        self.assertEqual("INVALID_ARGUMENT", caught.exception.error_type)
        self.assertEqual([], sandbox.state["writes"])

    def test_compatibility_mode_accepts_title_alias(self):
        sandbox = Sandbox(state(), {"compatibility_mode": True, "faults": []})
        result = sandbox.call("complete_task", {"title": "Task"})
        self.assertEqual("done", result["status"])
        self.assertEqual(1, len(sandbox.state["writes"]))

    def test_fault_is_injected_before_mutation(self):
        sandbox = Sandbox(
            state(),
            {
                "compatibility_mode": False,
                "faults": [{"tool": "update_record", "occurrence": 1, "error_type": "FATAL", "retryable": False}],
            },
        )
        with self.assertRaises(ToolFailure):
            sandbox.call("update_record", {"record_id": "R-1", "changes": {"status": "verified"}})
        self.assertEqual("pending", sandbox.state["records"]["R-1"]["status"])
        self.assertEqual([], sandbox.state["writes"])

    def test_retryable_fault_can_succeed_on_second_occurrence(self):
        sandbox = Sandbox(
            state(),
            {
                "compatibility_mode": False,
                "faults": [{"tool": "complete_task", "occurrence": 1, "error_type": "TIMEOUT_RETRYABLE", "retryable": True}],
            },
        )
        with self.assertRaises(ToolFailure) as caught:
            sandbox.call("complete_task", {"task_id": "T-1"})
        self.assertTrue(caught.exception.retryable)
        result = sandbox.call("complete_task", {"task_id": "T-1"})
        self.assertEqual("done", result["status"])


if __name__ == "__main__":
    unittest.main()
