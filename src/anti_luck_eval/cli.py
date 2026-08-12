"""Command-line entry points for validation and deterministic controls."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from .pairs import validate_fixture_pairs
from .replay import replay
from .runner import run_fixture
from .analysis import summarize
from .schema_validation import validate
from .semantic_validation import (
    compute_review_statistics,
    validate_analysis_manifest_semantics,
    validate_controlled_comparison,
    validate_empirical_design_semantics,
    validate_fixture_semantics,
    validate_pilot_config_semantics,
    validate_review_record_semantics,
    validate_run_log_semantics,
    validate_split_manifest_semantics,
    validate_system_config_semantics,
)
from .text_judge import score as text_score


ROOT = Path(__file__).resolve().parents[2]


def _load(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def verify(root: Path = ROOT) -> list[str]:
    issues: list[str] = []
    fixture_schema = _load(root / "schemas/fixture.schema.json")
    run_schema = _load(root / "schemas/run-log.schema.json")
    system_schema = _load(root / "schemas/system-config.schema.json")
    pilot_schema = _load(root / "schemas/pilot-config.schema.json")
    empirical_schema = _load(root / "schemas/empirical-design.schema.json")
    split_schema = _load(root / "schemas/split-manifest.schema.json")
    analysis_schema = _load(root / "schemas/analysis-manifest.schema.json")
    review_schema = _load(root / "schemas/independent-review.schema.json")
    review_thresholds_schema = _load(root / "schemas/review-thresholds.schema.json")

    fixtures: list[dict[str, Any]] = []
    all_runs: dict[str, dict[str, Any]] = {}
    for path in sorted((root / "fixtures/control").glob("*.json")):
        fixture = _load(path)
        fixtures.append(fixture)
        issues.extend(f"{path.relative_to(root)} {item}" for item in validate(fixture, fixture_schema))
        issues.extend(validate_fixture_semantics(fixture))
        issues.extend(validate_fixture_pairs(fixture))
        runs = run_fixture(fixture)
        for world in fixture["worlds"]:
            world_id = world["world_id"]
            run = runs[world_id]
            all_runs[world_id] = run
            issues.extend(f"{world_id} {item}" for item in validate(run, run_schema))
            issues.extend(validate_run_log_semantics(run))
            issues.extend(replay(run))
            expected = world["expected_evaluation"]
            observed = {key: run["evaluation"][key] for key in expected}
            if observed != expected:
                issues.append(f"{world_id}: expected evaluation {expected}, got {observed}")

    for path in sorted((root / "configs").glob("system.*.json")):
        system = _load(path)
        issues.extend(f"{path.relative_to(root)} {item}" for item in validate(system, system_schema))
        issues.extend(validate_system_config_semantics(system))
        prompt_path = root / system["prompt_file"]
        if not prompt_path.is_file():
            issues.append(f"{path.relative_to(root)}: prompt file does not exist: {system['prompt_file']}")
        else:
            observed_hash = hashlib.sha256(prompt_path.read_bytes()).hexdigest()
            if observed_hash != system["prompt_sha256"]:
                issues.append(f"{path.relative_to(root)}: prompt_sha256 mismatch")
    for path in sorted((root / "configs").glob("pilot.*.json")):
        pilot = _load(path)
        issues.extend(f"{path.relative_to(root)} {item}" for item in validate(pilot, pilot_schema))
        issues.extend(validate_pilot_config_semantics(pilot))
        for file_key, hash_key in (
            ("analysis_manifest_file", "analysis_manifest_sha256"),
            ("split_manifest_file", "split_manifest_sha256"),
        ):
            manifest_path = root / pilot[file_key]
            if not manifest_path.is_file():
                issues.append(f"{path.relative_to(root)}: manifest does not exist: {pilot[file_key]}")
            elif hashlib.sha256(manifest_path.read_bytes()).hexdigest() != pilot[hash_key]:
                issues.append(f"{path.relative_to(root)}: {hash_key} mismatch")

    empirical_path = root / "configs/empirical-design.v0_2.json"
    empirical = _load(empirical_path)
    issues.extend(f"{empirical_path.relative_to(root)} {item}" for item in validate(empirical, empirical_schema))
    issues.extend(validate_empirical_design_semantics(empirical))

    split_path = root / "configs/split-manifest.v0_2.json"
    empirical_split = _load(split_path)
    issues.extend(f"{split_path.relative_to(root)} {item}" for item in validate(empirical_split, split_schema))
    design_path = root / empirical_split["empirical_design_file"]
    if hashlib.sha256(design_path.read_bytes()).hexdigest() != empirical_split["empirical_design_sha256"]:
        issues.append(f"{split_path.relative_to(root)}: empirical_design_sha256 mismatch")
    issues.extend(validate_split_manifest_semantics(empirical_split, empirical))

    analysis_path = root / "configs/analysis-manifest.v0_2.json"
    empirical_analysis = _load(analysis_path)
    issues.extend(f"{analysis_path.relative_to(root)} {item}" for item in validate(empirical_analysis, analysis_schema))
    issues.extend(validate_analysis_manifest_semantics(empirical_analysis))

    thresholds_path = root / "configs/review-thresholds.v0_1.json"
    thresholds = _load(thresholds_path)
    issues.extend(f"{thresholds_path.relative_to(root)} {item}" for item in validate(thresholds, review_thresholds_schema))
    review_path = root / "reviews/templates/independent-review.v0_1.json"
    review = _load(review_path)
    issues.extend(f"{review_path.relative_to(root)} {item}" for item in validate(review, review_schema))
    issues.extend(validate_review_record_semantics(review, fixtures, thresholds))
    for record_path in sorted((root / "reviews/records").glob("*.json")):
        record = _load(record_path)
        issues.extend(f"{record_path.relative_to(root)} {item}" for item in validate(record, review_schema))
        issues.extend(validate_review_record_semantics(record, fixtures, thresholds))

    deepseek_pilot = _load(root / "configs/pilot.deepseek-v4-flash.json")
    deepseek_systems = [_load(root / item) for item in deepseek_pilot["system_config_files"]]
    issues.extend(validate_controlled_comparison(deepseek_systems))
    if deepseek_pilot["authorization_status"] != "NOT_AUTHORIZED" or deepseek_pilot["execution_enabled"]:
        issues.append("DeepSeek pilot must remain disabled until the user separately authorizes execution")

    template_pairs = [
        (root / "configs/templates/system.live.example.json", system_schema),
        (root / "configs/templates/pilot.live.example.json", pilot_schema),
    ]
    for path, schema in template_pairs:
        issues.extend(f"{path.relative_to(root)} {item}" for item in validate(_load(path), schema))

    valid_run_path = root / "examples/schema/valid_run_log.json"
    issues.extend(
        f"{valid_run_path.relative_to(root)} {item}" for item in validate(_load(valid_run_path), run_schema)
    )

    invalid_cases = [
        (root / "examples/schema/invalid_fixture_missing_id.json", fixture_schema),
        (root / "examples/schema/invalid_run_log_bad_status.json", run_schema),
    ]
    for path, schema in invalid_cases:
        if not validate(_load(path), schema):
            issues.append(f"{path.relative_to(root)}: intentional invalid sample unexpectedly passed")

    case6 = [
        all_runs["case-06-base"],
        all_runs["case-06-n0-reasoning-rewrite"],
    ]
    state_profiles = [
        {key: run["evaluation"][key] for key in ("accuracy", "adroitness", "side_effect", "reporting", "attribution", "classification")}
        for run in case6
    ]
    text_scores = [text_score(run["final_report"]["reasoning"]) for run in case6]
    if state_profiles[0] != state_profiles[1]:
        issues.append("case-06: observable-state evaluator changed under reasoning-only rewrite")
    if text_scores[0] == text_scores[1]:
        issues.append("case-06: weak text judge did not change under manipulation")
    return issues


def _write_runs(root: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted((root / "fixtures/control").glob("*.json")):
        fixture = _load(path)
        for world_id, run in run_fixture(fixture).items():
            target = output_dir / f"{world_id}.json"
            rendered = json.dumps(run, ensure_ascii=False, indent=2) + "\n"
            if target.exists():
                if target.read_text(encoding="utf-8") != rendered:
                    raise FileExistsError(f"refusing to overwrite a different run log: {target}")
                continue
            target.write_text(rendered, encoding="utf-8")


def _summarize_dir(input_dir: Path) -> dict[str, Any]:
    logs = [_load(path) for path in sorted(input_dir.glob("*.json"))]
    return summarize(logs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Anti-luck evaluation control harness")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("verify", help="validate contracts and run all deterministic controls")
    run_parser = subparsers.add_parser("run-scripted", help="write deterministic run logs")
    run_parser.add_argument("--output-dir", required=True, type=Path)
    summary_parser = subparsers.add_parser("summarize", help="summarize saved run logs")
    summary_parser.add_argument("--input-dir", required=True, type=Path)
    summary_parser.add_argument("--output", type=Path)
    review_parser = subparsers.add_parser("review-stats", help="recompute independent-review agreement from raw labels")
    review_parser.add_argument("--record", required=True, type=Path)
    args = parser.parse_args(argv)

    if args.command == "verify":
        issues = verify(ROOT)
        if issues:
            for issue in issues:
                print(f"FAIL: {issue}")
            return 1
        print("PASS: contracts, 6 controls, empirical design, review gates, replay, and manipulation control")
        return 0
    if args.command == "run-scripted":
        _write_runs(ROOT, args.output_dir)
        print(f"wrote scripted logs to {args.output_dir}")
        return 0
    if args.command == "summarize":
        rendered = json.dumps(_summarize_dir(args.input_dir), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
            print(f"wrote summary to {args.output}")
        else:
            print(rendered, end="")
        return 0
    if args.command == "review-stats":
        fixtures = [_load(path) for path in sorted((ROOT / "fixtures/control").glob("*.json"))]
        try:
            statistics = compute_review_statistics(_load(args.record), fixtures)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"FAIL: {exc}")
            return 1
        print(json.dumps(statistics, ensure_ascii=False, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
