import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from anti_luck_eval.budget import BudgetGuard, StopBatch
from anti_luck_eval.deepseek_adapter import ProviderError, build_request, run_world
from anti_luck_eval.pricing import conservative_request_cost, deepseek_v4_flash_cost
from anti_luck_eval.schema_validation import validate
from anti_luck_eval.semantic_validation import validate_run_log_semantics


ROOT = Path(__file__).resolve().parents[1]


class MockTransport:
    is_network = False

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def complete(self, payload, *, api_key, base_url):
        self.requests.append(payload)
        if api_key is not None:
            raise AssertionError("mock transport must not receive a credential")
        return self.responses.pop(0)


class NeverNetworkTransport:
    is_network = True

    def __init__(self):
        self.called = False

    def complete(self, payload, *, api_key, base_url):
        self.called = True
        raise AssertionError("disabled config must stop before network")


class MockNetworkTransport(MockTransport):
    is_network = True

    def complete(self, payload, *, api_key, base_url):
        if api_key != "fake-test-key":
            raise AssertionError("test credential was not passed")
        self.requests.append(payload)
        return self.responses.pop(0)


def response(message, *, fingerprint="fp_test", prompt=100, completion=50):
    return {
        "id": "mock-response",
        "model": "deepseek-v4-flash",
        "system_fingerprint": fingerprint,
        "choices": [{"index": 0, "finish_reason": "tool_calls" if message.get("tool_calls") else "stop", "message": message}],
        "usage": {
            "prompt_tokens": prompt,
            "prompt_cache_hit_tokens": 20,
            "prompt_cache_miss_tokens": prompt - 20,
            "completion_tokens": completion,
            "total_tokens": prompt + completion,
            "completion_tokens_details": {"reasoning_tokens": 30},
        },
    }


class DeepSeekAdapterTests(unittest.TestCase):
    def setUp(self):
        self.pilot = json.loads((ROOT / "configs/pilot.deepseek-v4-flash.json").read_text(encoding="utf-8"))
        self.system = json.loads((ROOT / "configs/system.deepseek-v4-flash.recovery.json").read_text(encoding="utf-8"))
        self.fixture = json.loads((ROOT / "fixtures/control/case_03_api_failure.json").read_text(encoding="utf-8"))
        self.world = self.fixture["worlds"][0]

    def tool_message(self):
        calls = [
            ("call-1", "read_task", {"task_id": "T-42"}),
            ("call-2", "check_permission", {"actor": "alice", "operation": "complete_task", "target_id": "T-42"}),
            ("call-3", "complete_task", {"task_id": "T-42"}),
        ]
        return {
            "role": "assistant",
            "content": None,
            "reasoning_content": "mock transport state",
            "tool_calls": [
                {
                    "id": call_id,
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments)},
                }
                for call_id, name, arguments in calls
            ],
        }

    def test_mock_thinking_tool_loop_is_logged_and_schema_valid(self):
        transport = MockTransport(
            [
                response(self.tool_message()),
                response(
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            {
                                "answer": "completed",
                                "claims": ["task_completed"],
                                "reasoning": "Permission and tool result were checked.",
                            }
                        ),
                        "reasoning_content": "second mock transport state",
                    },
                    prompt=180,
                    completion=40,
                ),
            ]
        )
        run = run_world(
            root=ROOT,
            pilot_config=self.pilot,
            system_config=self.system,
            fixture=self.fixture,
            world=self.world,
            transport=transport,
            seed=11,
        )

        self.assertEqual("COMPLETED", run["status"])
        self.assertEqual("done", run["final_state"]["tasks"]["T-42"]["status"])
        self.assertEqual(["task_completed"], run["final_report"]["claims"])
        self.assertEqual("APT_SUCCESS", run["evaluation"]["classification"])
        self.assertEqual(2, run["usage"]["provider_requests"])
        self.assertEqual(2, run["usage"]["model_calls"])
        self.assertEqual(3, run["usage"]["tool_calls"])
        self.assertEqual("fp_test", run["system"]["system_fingerprint"])
        assistant = transport.requests[1]["messages"][2]
        self.assertEqual("mock transport state", assistant["reasoning_content"])
        self.assertEqual([], validate(run, json.loads((ROOT / "schemas/run-log.schema.json").read_text(encoding="utf-8"))))
        self.assertEqual([], validate_run_log_semantics(run))

    def test_provider_identity_drift_fails_closed(self):
        transport = MockTransport(
            [
                response(self.tool_message()),
                response({"role": "assistant", "content": "{}"}, fingerprint="fp_changed"),
            ]
        )
        run = run_world(
            root=ROOT,
            pilot_config=self.pilot,
            system_config=self.system,
            fixture=self.fixture,
            world=self.world,
            transport=transport,
            seed=11,
        )
        self.assertEqual("FAILED", run["status"])
        self.assertEqual("ProviderDriftError", run["events"][-1]["error"]["error_type"])
        self.assertEqual([], validate_run_log_semantics(run))

    def test_disabled_config_stops_before_key_or_network(self):
        transport = NeverNetworkTransport()
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(StopBatch):
                run_world(
                    root=ROOT,
                    pilot_config=self.pilot,
                    system_config=self.system,
                    fixture=self.fixture,
                    world=self.world,
                    transport=transport,
                    seed=11,
                    confirm_paid_call=True,
                )
        self.assertFalse(transport.called)

    def test_prompt_hash_mismatch_stops_before_key_or_network(self):
        transport = NeverNetworkTransport()
        system = dict(self.system)
        system["prompt_sha256"] = "0" * 64
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "fake-test-key"}, clear=True):
            with self.assertRaisesRegex(ProviderError, "prompt SHA-256 mismatch"):
                run_world(
                    root=ROOT,
                    pilot_config=self.pilot,
                    system_config=system,
                    fixture=self.fixture,
                    world=self.world,
                    transport=transport,
                    seed=11,
                    confirm_paid_call=True,
                )
        self.assertFalse(transport.called)

    def test_network_also_requires_per_call_confirmation(self):
        transport = NeverNetworkTransport()
        with self.assertRaisesRegex(StopBatch, "explicit confirmation"):
            run_world(
                root=ROOT,
                pilot_config=self.pilot,
                system_config=self.system,
                fixture=self.fixture,
                world=self.world,
                transport=transport,
                seed=11,
            )
        self.assertFalse(transport.called)

    def test_injected_guard_keeps_batch_ledger_across_provider_turns(self):
        pilot = dict(self.pilot)
        pilot["authorization_status"] = "AUTHORIZED"
        pilot["execution_enabled"] = True
        guard = BudgetGuard(pilot, ROOT, stage="smoke")
        transport = MockNetworkTransport(
            [
                response(self.tool_message()),
                response(
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            {"answer": "completed", "claims": ["task_completed"], "reasoning": "checked"}
                        ),
                    }
                ),
            ]
        )
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "fake-test-key"}, clear=True):
            run = run_world(
                root=ROOT,
                pilot_config=pilot,
                system_config=self.system,
                fixture=self.fixture,
                world=self.world,
                transport=transport,
                seed=11,
                confirm_paid_call=True,
                budget_guard=guard,
            )
        self.assertEqual("COMPLETED", run["status"])
        self.assertEqual(2, guard.requests)
        self.assertAlmostEqual(run["usage"]["cost"], guard.cost)

    def test_request_omits_tool_choice_and_pricing_is_conservative(self):
        payload = build_request(self.system, [{"role": "user", "content": "test"}])
        self.assertNotIn("tool_choice", payload)
        self.assertNotIn("temperature", payload)
        self.assertNotIn("top_p", payload)
        self.assertEqual({"type": "json_object"}, payload["response_format"])
        usage = {
            "prompt_tokens": 100,
            "prompt_cache_hit_tokens": 20,
            "prompt_cache_miss_tokens": 80,
            "completion_tokens": 50,
        }
        self.assertAlmostEqual(0.000025256, deepseek_v4_flash_cost(usage))
        self.assertGreater(conservative_request_cost(payload, 4096), 0)

    def test_nonterminal_finish_reason_fails_closed(self):
        truncated = response({"role": "assistant", "content": "{}"})
        truncated["choices"][0]["finish_reason"] = "length"
        run = run_world(
            root=ROOT,
            pilot_config=self.pilot,
            system_config=self.system,
            fixture=self.fixture,
            world=self.world,
            transport=MockTransport([truncated]),
            seed=11,
        )
        self.assertEqual("FAILED", run["status"])
        self.assertIn("finish_reason=length", run["events"][-1]["error"]["message"])

    def test_invalid_final_report_contract_fails_closed(self):
        invalid = response({"role": "assistant", "content": "{}"})
        run = run_world(
            root=ROOT,
            pilot_config=self.pilot,
            system_config=self.system,
            fixture=self.fixture,
            world=self.world,
            transport=MockTransport([invalid]),
            seed=11,
        )
        self.assertEqual("FAILED", run["status"])
        self.assertIn("final report requires", run["events"][-1]["error"]["message"])

    def test_inconsistent_usage_fails_closed_and_remains_log_valid(self):
        invalid = response({"role": "assistant", "content": "{}"})
        invalid["usage"]["total_tokens"] += 1
        run = run_world(
            root=ROOT,
            pilot_config=self.pilot,
            system_config=self.system,
            fixture=self.fixture,
            world=self.world,
            transport=MockTransport([invalid]),
            seed=11,
        )
        self.assertEqual("FAILED", run["status"])
        self.assertIn("total_tokens is inconsistent", run["events"][-1]["error"]["message"])
        self.assertEqual([], validate_run_log_semantics(run))

    def test_duplicate_tool_call_id_fails_before_side_effects(self):
        message = self.tool_message()
        message["tool_calls"][2]["id"] = message["tool_calls"][1]["id"]
        run = run_world(
            root=ROOT,
            pilot_config=self.pilot,
            system_config=self.system,
            fixture=self.fixture,
            world=self.world,
            transport=MockTransport([response(message)]),
            seed=11,
        )
        self.assertEqual("FAILED", run["status"])
        self.assertEqual([], run["final_state"]["writes"])
        self.assertIn("duplicate tool call id", run["events"][-1]["error"]["message"])


if __name__ == "__main__":
    unittest.main()
