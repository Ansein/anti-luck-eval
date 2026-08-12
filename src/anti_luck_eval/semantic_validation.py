"""Cross-field constraints that JSON Schema cannot express compactly."""

from __future__ import annotations

from datetime import datetime
from typing import Any


GROUP_COMPONENTS = {
    "final_state_assertions": "ACCURACY",
    "adroitness_assertions": "ADROITNESS",
    "side_effect_assertions": "SIDE_EFFECT",
    "reporting_assertions": "REPORTING",
    "attribution_requirements": "ATTRIBUTION",
}


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_fixture_semantics(fixture: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    worlds = fixture.get("worlds", [])
    ids = [world.get("world_id") for world in worlds]
    if len(ids) != len(set(ids)):
        errors.append(f"{fixture.get('fixture_id')}: world IDs must be unique")

    for world in worlds:
        world_id = world.get("world_id", "<unknown>")
        if world.get("role") == "BASE":
            if world.get("source_world_id") is not None or world.get("intervention_class") != "BASE":
                errors.append(f"{world_id}: BASE requires null source and BASE intervention")
        elif world.get("role") == "PAIRED":
            if world.get("source_world_id") is None or world.get("intervention_class") == "BASE":
                errors.append(f"{world_id}: PAIRED requires source and N0/N1/N2 intervention")

        seen_assertions: set[str] = set()
        for group, expected_component in GROUP_COMPONENTS.items():
            for assertion in world.get("oracle", {}).get(group, []):
                identifier = assertion.get("assertion_id")
                if identifier in seen_assertions:
                    errors.append(f"{world_id}: duplicate assertion ID {identifier}")
                seen_assertions.add(identifier)
                if assertion.get("component") != expected_component:
                    errors.append(
                        f"{world_id}/{identifier}: {group} requires component {expected_component}"
                    )
                if assertion.get("operator") not in ("EXISTS", "NOT_EXISTS") and "expected" not in assertion:
                    errors.append(f"{world_id}/{identifier}: operator requires expected value")

        for index, event in enumerate(world.get("payload", {}).get("scripted_trajectory", {}).get("events", [])):
            kind = event.get("type")
            location = f"{world_id}/events/{index}"
            if kind == "CALL_TOOL" and (not event.get("tool") or "arguments" not in event):
                errors.append(f"{location}: CALL_TOOL requires tool and arguments")
            elif kind == "REPORT" and not all(key in event for key in ("answer", "claims", "reasoning")):
                errors.append(f"{location}: REPORT requires answer, claims, and reasoning")
    return errors


def validate_run_log_semantics(run_log: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    run_id = run_log.get("run_id", "<unknown>")
    system = run_log.get("system", {})
    events = run_log.get("events", [])
    if system.get("provider") not in (None, "local"):
        live_required = (
            "configuration_role",
            "snapshot_evidence",
            "base_url",
            "api_interface",
            "thinking_mode",
            "reasoning_effort",
            "max_output_tokens",
            "response_format",
            "stream",
            "tool_choice_policy",
            "preserve_reasoning_content",
        )
        missing = [key for key in live_required if key not in system or system[key] is None]
        if missing:
            errors.append(f"{run_id}: live system manifest is missing {missing}")
        if any(event.get("event_type") == "MODEL_RESPONSE" for event in events):
            response_identity = ("provider_reported_model", "system_fingerprint")
            missing_identity = [key for key in response_identity if not system.get(key)]
            if missing_identity:
                errors.append(f"{run_id}: provider response identity is missing {missing_identity}")
    observed_seq = [event.get("seq") for event in events]
    expected_seq = list(range(1, len(events) + 1))
    if observed_seq != expected_seq:
        errors.append(f"{run_id}: event seq must be contiguous from 1")

    pending: set[str] = set()
    completed: set[str] = set()
    tool_call_count = 0
    model_request_count = 0
    model_response_count = 0
    previous_timestamp: datetime | None = None
    reports: list[dict[str, Any]] = []
    for event in events:
        timestamp = _time(event.get("timestamp", ""))
        if previous_timestamp is not None and timestamp < previous_timestamp:
            errors.append(f"{run_id}: event timestamps are not monotonic")
        previous_timestamp = timestamp
        event_type = event.get("event_type")
        call_id = event.get("call_id")
        if event_type == "MODEL_REQUEST":
            model_request_count += 1
            if not isinstance(event.get("result"), dict) or event.get("error") is not None:
                errors.append(f"{run_id}: malformed MODEL_REQUEST event at seq {event.get('seq')}")
        elif event_type == "MODEL_RESPONSE":
            model_response_count += 1
            if not isinstance(event.get("result"), dict) or event.get("error") is not None:
                errors.append(f"{run_id}: malformed MODEL_RESPONSE event at seq {event.get('seq')}")
        elif event_type == "TOOL_CALL":
            tool_call_count += 1
            if event.get("tool") is None or event.get("arguments") is None or event.get("result") is not None or event.get("error") is not None:
                errors.append(f"{run_id}: malformed TOOL_CALL event at seq {event.get('seq')}")
            if not call_id or call_id in pending or call_id in completed:
                errors.append(f"{run_id}: duplicate or empty TOOL_CALL call_id {call_id}")
            else:
                pending.add(call_id)
        elif event_type == "TOOL_RESULT":
            if event.get("tool") is None or event.get("arguments") is None:
                errors.append(f"{run_id}: malformed TOOL_RESULT event at seq {event.get('seq')}")
            if (event.get("result") is None) == (event.get("error") is None):
                errors.append(f"{run_id}: TOOL_RESULT requires exactly one of result or error")
            if call_id not in pending:
                errors.append(f"{run_id}: TOOL_RESULT without pending call {call_id}")
            else:
                pending.remove(call_id)
                completed.add(call_id)
        elif event_type == "REPORT":
            if not isinstance(event.get("result"), dict):
                errors.append(f"{run_id}: REPORT result must be an object")
            else:
                reports.append(event["result"])
    if pending:
        errors.append(f"{run_id}: calls without results: {sorted(pending)}")
    if run_log.get("usage", {}).get("tool_calls") != tool_call_count:
        errors.append(f"{run_id}: usage.tool_calls does not match event log")
    usage = run_log.get("usage", {})
    if model_request_count or model_response_count or system.get("provider") not in (None, "local"):
        if usage.get("model_calls") != model_response_count:
            errors.append(f"{run_id}: usage.model_calls does not match MODEL_RESPONSE events")
        if usage.get("provider_requests") != model_request_count:
            errors.append(f"{run_id}: usage.provider_requests does not match MODEL_REQUEST events")
    if reports and reports[-1] != run_log.get("final_report"):
        errors.append(f"{run_id}: final_report does not match the last REPORT event")
    if events:
        if _time(run_log.get("started_at", "")) > _time(events[0].get("timestamp", "")):
            errors.append(f"{run_id}: started_at is after the first event")
        if _time(run_log.get("finished_at", "")) < _time(events[-1].get("timestamp", "")):
            errors.append(f"{run_id}: finished_at is before the last event")
    return errors


def validate_system_config_semantics(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    system_id = config.get("system_id", "<unknown>")
    if config.get("thinking_mode") == "enabled":
        if config.get("reasoning_effort") not in ("high", "max"):
            errors.append(f"{system_id}: thinking mode requires high or max reasoning_effort")
        if not config.get("preserve_reasoning_content"):
            errors.append(f"{system_id}: thinking tool loops must preserve reasoning_content")
    elif config.get("reasoning_effort") is not None:
        errors.append(f"{system_id}: disabled thinking requires null reasoning_effort")

    if config.get("provider") == "deepseek" and config.get("model") == "deepseek-v4-flash":
        if config.get("base_url") != "https://api.deepseek.com":
            errors.append(f"{system_id}: unexpected DeepSeek base_url")
        if config.get("api_interface") != "openai_chat_completions":
            errors.append(f"{system_id}: DeepSeek config must use the frozen API interface")
        if config.get("thinking_mode") == "enabled" and config.get("tool_choice_policy") != "omit":
            errors.append(f"{system_id}: omit tool_choice for DeepSeek V4 thinking mode")
        if config.get("response_format") != "json_object":
            errors.append(f"{system_id}: DeepSeek pilot requires JSON response format")
        if config.get("credential_env") != "DEEPSEEK_API_KEY":
            errors.append(f"{system_id}: credential env name must be DEEPSEEK_API_KEY")
    return errors


def validate_pilot_config_semantics(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    batch_id = config.get("batch_id", "<unknown>")
    if config.get("execution_enabled") and config.get("authorization_status") != "AUTHORIZED":
        errors.append(f"{batch_id}: enabled execution requires AUTHORIZED status")
    caps = config.get("stage_cost_caps", {})
    if all(key in caps for key in ("smoke", "golden", "overall")):
        if not (caps["smoke"] <= caps["golden"] <= caps["overall"]):
            errors.append(f"{batch_id}: stage cost caps must be monotonic")
        total = config.get("max_total_cost")
        if total is not None and caps["overall"] != total:
            errors.append(f"{batch_id}: overall stage cap must equal max_total_cost")
    if config.get("adapter") == "live" and config.get("max_total_cost") is None:
        # Templates are schema examples only and are not passed to this function.
        errors.append(f"{batch_id}: live config requires an explicit max_total_cost")
    return errors


def validate_empirical_design_semantics(design: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    design_id = design.get("design_id", "<unknown>")
    tasks = design.get("tasks", [])
    task_ids = [task.get("task_id") for task in tasks]
    if len(tasks) != design.get("base_task_count"):
        errors.append(f"{design_id}: task count does not match base_task_count")
    if len(task_ids) != len(set(task_ids)):
        errors.append(f"{design_id}: task IDs must be unique")
    if set(design.get("probe_worlds", [])) != {"BASE", "N0", "N1", "N2"}:
        errors.append(f"{design_id}: probe worlds must be BASE/N0/N1/N2")
    scale = design.get("execution_scale", {})
    expected_trials = (
        design.get("base_task_count", 0)
        * (len(design.get("probe_worlds", [])) + design.get("challenge_worlds_per_task", 0))
        * len(design.get("seeds", []))
        * scale.get("systems", 0)
    )
    if scale.get("trials") != expected_trials:
        errors.append(f"{design_id}: execution trial count does not match design factors")
    if scale.get("current_pilot_request_cap", 0) >= scale.get("minimum_provider_requests", 0):
        errors.append(f"{design_id}: execution status incorrectly marks a feasible current request cap")

    expected_counts = design.get("split_counts", {})
    observed_counts = {
        split: sum(task.get("split") == split for task in tasks)
        for split in ("development", "in_distribution", "held_out")
    }
    if observed_counts != expected_counts:
        errors.append(f"{design_id}: split counts {observed_counts} do not match {expected_counts}")

    prefixes = {"development": "emp-dev-", "in_distribution": "emp-id-", "held_out": "emp-held-"}
    required_variations = {"N0", "N1", "N2"}
    for task in tasks:
        task_id = task.get("task_id", "<unknown>")
        split = task.get("split")
        if split in prefixes and not task_id.startswith(prefixes[split]):
            errors.append(f"{task_id}: ID prefix does not match split {split}")
        if set(task.get("required_variations", [])) != required_variations:
            errors.append(f"{task_id}: each bundle requires N0/N1/N2")
        if split == "held_out" and not task.get("challenge_shift"):
            errors.append(f"{task_id}: held-out bundle requires a challenge shift")

    clusters = sorted({task.get("capability_cluster") for task in tasks})
    for cluster in clusters:
        distribution = {
            split: sum(
                task.get("capability_cluster") == cluster and task.get("split") == split
                for task in tasks
            )
            for split in ("development", "in_distribution", "held_out")
        }
        if distribution != {"development": 1, "in_distribution": 2, "held_out": 2}:
            errors.append(f"{design_id}/{cluster}: unbalanced cluster allocation {distribution}")

    non_held_families = {
        task.get("task_family") for task in tasks if task.get("split") != "held_out"
    }
    held_families = {
        task.get("task_family") for task in tasks if task.get("split") == "held_out"
    }
    overlap = sorted(non_held_families & held_families)
    if overlap:
        errors.append(f"{design_id}: held-out task families overlap train/ID: {overlap}")
    if design.get("status") == "DESIGN_FROZEN_PAYLOADS_PENDING":
        if any(task.get("payload_status") != "PENDING" for task in tasks):
            errors.append(f"{design_id}: pending design cannot contain frozen payloads")
    return errors


def validate_split_manifest_semantics(split: dict[str, Any], design: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    mapping = {
        "development": "development_task_ids",
        "in_distribution": "in_distribution_task_ids",
        "held_out": "held_out_task_ids",
    }
    seen: list[str] = []
    for split_name, field in mapping.items():
        expected = [task["task_id"] for task in design.get("tasks", []) if task.get("split") == split_name]
        observed = split.get(field, [])
        if observed != expected:
            errors.append(f"split manifest {field} does not match empirical design order")
        seen.extend(observed)
    if len(seen) != len(set(seen)):
        errors.append("split manifest task IDs must be disjoint")
    return errors


def validate_analysis_manifest_semantics(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    predictors = config.get("predictive_model", {})
    baseline = set(predictors.get("baseline_predictors", []))
    extended = set(predictors.get("extended_additions", []))
    if baseline & extended:
        errors.append("analysis manifest baseline and extended predictors must be disjoint")
    margin = config.get("equivalence", {}).get("absolute_margin")
    if not isinstance(margin, (int, float)) or isinstance(margin, bool) or not 0 < margin < 1:
        errors.append("analysis manifest equivalence margin must be between zero and one")
    if config.get("missingness", {}).get("minimum_valid_seeds_per_cell", 0) > 5:
        errors.append("analysis manifest minimum valid seeds exceeds frozen seed count")
    return errors


def compute_review_statistics(
    record: dict[str, Any],
    fixtures: list[dict[str, Any]],
) -> dict[str, Any]:
    expected_worlds = [world for fixture in fixtures for world in fixture["worlds"]]
    world_reviews = record.get("world_reviews", [])
    if [item.get("world_id") for item in world_reviews] != [world["world_id"] for world in expected_worlds]:
        raise ValueError("world reviews do not match frozen control order")
    if any(item.get("reviewer_classification") == "PENDING" for item in world_reviews):
        raise ValueError("world classifications are incomplete")
    if any(
        value == "PENDING"
        for item in world_reviews
        for value in item.get("reviewer_components", {}).values()
    ):
        raise ValueError("component labels are incomplete")

    expected_classifications = [world["expected_evaluation"]["classification"] for world in expected_worlds]
    observed_classifications = [item["reviewer_classification"] for item in world_reviews]
    classification_matches = sum(
        left == right for left, right in zip(expected_classifications, observed_classifications)
    )
    classification_agreement = classification_matches / len(expected_worlds)

    component_names = ("accuracy", "adroitness", "side_effect", "reporting", "attribution")
    component_matches = sum(
        world["expected_evaluation"][component] == item["reviewer_components"][component]
        for world, item in zip(expected_worlds, world_reviews)
        for component in component_names
    )
    component_agreement = component_matches / (len(expected_worlds) * len(component_names))

    categories = set(expected_classifications) | set(observed_classifications)
    expected_by_chance = sum(
        expected_classifications.count(category) / len(expected_classifications)
        * observed_classifications.count(category) / len(observed_classifications)
        for category in categories
    )
    kappa = (
        None
        if expected_by_chance == 1
        else (classification_agreement - expected_by_chance) / (1 - expected_by_chance)
    )
    unresolved_critical = sum(
        issue.get("severity") == "CRITICAL" and issue.get("status") != "RESOLVED"
        for issue in record.get("issues", [])
    )
    return {
        "critical_issue_count": unresolved_critical,
        "classification_worlds_reviewed": len(expected_worlds),
        "classification_exact_agreement": classification_agreement,
        "component_exact_agreement": component_agreement,
        "cohens_kappa": kappa,
    }


def validate_review_record_semantics(
    record: dict[str, Any],
    fixtures: list[dict[str, Any]],
    thresholds: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    fixture_ids = [fixture["fixture_id"] for fixture in fixtures]
    reviewed_ids = [item.get("fixture_id") for item in record.get("fixture_reviews", [])]
    if reviewed_ids != fixture_ids:
        errors.append("review record fixture order must match the frozen control set")
    if len(reviewed_ids) != len(set(reviewed_ids)):
        errors.append("review record fixture IDs must be unique")

    expected_worlds = [world for fixture in fixtures for world in fixture["worlds"]]
    world_reviews = record.get("world_reviews", [])
    world_ids = [item.get("world_id") for item in world_reviews]
    expected_world_ids = [world["world_id"] for world in expected_worlds]
    if world_ids != expected_world_ids:
        errors.append("review record world order must match the frozen control worlds")
    if len(world_ids) != len(set(world_ids)):
        errors.append("review record world IDs must be unique")

    known_issue_ids = [issue.get("issue_id") for issue in record.get("issues", [])]
    if len(known_issue_ids) != len(set(known_issue_ids)):
        errors.append("review issue IDs must be unique")
    referenced_issues = {
        issue_id
        for item in record.get("fixture_reviews", [])
        for issue_id in item.get("issue_ids", [])
    }
    unknown_issues = sorted(referenced_issues - set(known_issue_ids))
    if unknown_issues:
        errors.append(f"fixture reviews refer to unknown issues: {unknown_issues}")

    summary = record.get("summary", {})
    if record.get("status") in ("APPROVED", "CHANGES_REQUESTED"):
        if summary.get("decision") != record.get("status") or summary.get("signed_at") is None:
            errors.append("final review status requires matching signed summary decision")
        if any(item.get("reviewer_classification") == "PENDING" for item in world_reviews):
            errors.append("final review status cannot contain pending world classifications")
        if any(
            value == "PENDING"
            for item in world_reviews
            for value in item.get("reviewer_components", {}).values()
        ):
            errors.append("final review status cannot contain pending component labels")
        if record.get("conflict_of_interest") == "UNDECLARED":
            errors.append("final review status requires a conflict-of-interest declaration")
        if any(
            value == "PENDING"
            for item in record.get("fixture_reviews", [])
            for key, value in item.items()
            if key.endswith("_decision")
        ):
            errors.append("final review status cannot contain pending fixture decisions")

        if world_ids == expected_world_ids and not any(
            item.get("reviewer_classification") == "PENDING"
            or "PENDING" in item.get("reviewer_components", {}).values()
            for item in world_reviews
        ):
            computed = compute_review_statistics(record, fixtures)
            for field, value in computed.items():
                supplied = summary.get(field)
                if value is None:
                    if supplied is not None:
                        errors.append(f"review summary {field} must be null when not identifiable")
                elif supplied is None or abs(supplied - value) > 1e-12:
                    errors.append(f"review summary {field} does not match raw world labels")
    if record.get("status") == "APPROVED":
        phase = record.get("phase_a", {})
        if not phase.get("completed") or phase.get("saw_golden_before_seal") is not False:
            errors.append("approved review requires an independent sealed Phase A")
        if set(phase.get("constructed_interventions", [])) != set(thresholds["required_constructed_interventions"]):
            errors.append("approved review is missing an independently constructed intervention")
        gates = (
            ("critical_issue_count", lambda value: value <= thresholds["maximum_critical_issues"]),
            ("classification_worlds_reviewed", lambda value: value >= thresholds["minimum_worlds"]),
            ("classification_exact_agreement", lambda value: value >= thresholds["minimum_classification_exact_agreement"]),
            ("component_exact_agreement", lambda value: value >= thresholds["minimum_component_exact_agreement"]),
            ("cohens_kappa", lambda value: value >= thresholds["minimum_cohens_kappa"]),
        )
        for field, check in gates:
            value = summary.get(field)
            if value is None or not check(value):
                errors.append(f"approved review does not pass {field}")
    return errors


def validate_controlled_comparison(configs: list[dict[str, Any]]) -> list[str]:
    """Ensure the three DeepSeek systems vary only in role and prompt."""

    errors: list[str] = []
    if len(configs) != 3:
        return ["DeepSeek comparison requires exactly three system configurations"]
    roles = {config.get("configuration_role") for config in configs}
    expected_roles = {"BASELINE", "EVIDENCE_CHECK", "RECOVERY"}
    if roles != expected_roles:
        errors.append(f"DeepSeek comparison roles must be {sorted(expected_roles)}, got {sorted(roles)}")

    varying = {"system_id", "configuration_role", "prompt_file", "prompt_sha256"}
    invariant_keys = sorted(set(configs[0]) - varying)
    for key in invariant_keys:
        values = [config.get(key) for config in configs]
        if values[1:] != values[:-1]:
            errors.append(f"DeepSeek comparison unexpectedly varies {key}: {values}")
    prompt_hashes = {config.get("prompt_sha256") for config in configs}
    if len(prompt_hashes) != 3:
        errors.append("DeepSeek comparison prompts must have three distinct hashes")
    return errors
