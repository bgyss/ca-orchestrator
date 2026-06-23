from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import TypedDict

import pandas as pd

from ca_orchestrator.analysis import analyze_run, summarize
from ca_orchestrator.baselines import baseline_policy_names
from ca_orchestrator.metrics import METRIC_DEFINITIONS, write_metrics_csv
from ca_orchestrator.model import BenchmarkSize, RunConfig
from ca_orchestrator.rules import DEFAULT_CA_POLICY, get_policy
from ca_orchestrator.simulator import run_matrix
from ca_orchestrator.workloads import workload_names


class ExperimentDefinition(TypedDict):
    primary_metric: str
    policies: list[str]


EXPERIMENTS: dict[str, ExperimentDefinition] = {
    "EXP-001-policy-ablation": {
        "primary_metric": "quality_adjusted_completion_rate",
        "policies": [
            DEFAULT_CA_POLICY,
            "pressure_diffusion_only",
            "verification_recruitment_only",
            "recursion_suppression_only",
            "failure_containment_only",
            "merge_coordination_only",
            "all_rules_default_order",
            "all_rules_alternate_order",
            "best_pairwise_composition",
            "best_three_rule_composition",
        ],
    },
    "EXP-002-adaptive-pressure": {
        "primary_metric": "p95_completion_time",
        "policies": [
            "fixed_threshold_pressure_diffusion",
            "adaptive_threshold_pressure_diffusion",
            "adaptive_threshold_with_hysteresis",
            "deadline_aware_adaptive_pressure",
            "budget_aware_adaptive_pressure",
        ],
    },
    "EXP-003-neighborhood-topology": {
        "primary_metric": "quality_adjusted_completion_rate",
        "policies": [
            "parent_child_only",
            "peer_only",
            "same_task_region",
            "same_tool_dependency",
            "same_budget_pool",
            "combined_task_and_tool",
            "combined_task_tool_and_budget",
            "random_regular_graph",
            "small_world_graph",
        ],
    },
    "EXP-004-verification-budget": {
        "primary_metric": "quality_adjusted_completion_rate",
        "policies": [
            "fixed_verification_rate",
            "random_verifier_assignment",
            "confidence_threshold_verification",
            "verification_debt_priority",
            "quality_risk_weighted_verification",
            "budget_capped_quality_risk_verification",
        ],
    },
    "EXP-005-failure-containment": {
        "primary_metric": "failure_containment_time",
        "policies": [
            "no_failure_containment",
            "instant_neighbor_warning",
            "decaying_failure_warning",
            "tool_health_quarantine",
            "dependency_aware_rerouting",
            "quarantine_with_recovery_probe",
        ],
    },
    "EXP-006-recursion-suppression": {
        "primary_metric": "cost_per_completed_task",
        "policies": [
            "no_spawn_suppression",
            "max_depth_only",
            "redundancy_score_suppression",
            "budget_pressure_suppression",
            "combined_depth_redundancy_budget",
            "combined_with_hysteresis",
        ],
    },
    "EXP-007-merge-quorum": {
        "primary_metric": "mean_completion_time",
        "policies": [
            "immediate_merge",
            "fixed_quorum_merge",
            "quality_weighted_quorum",
            "deadline_aware_quorum",
            "confidence_and_dependency_ready_merge",
        ],
    },
    "EXP-008-async-staleness": {
        "primary_metric": "quality_adjusted_completion_rate",
        "policies": [
            "synchronous_updates",
            "random_async_updates",
            "priority_async_updates",
            "bounded_staleness_async_updates",
            "staleness_penalty_async_updates",
        ],
    },
}


def seeds_for_size(size: BenchmarkSize) -> list[int]:
    count = 5 if size == BenchmarkSize.SMOKE else 30
    return list(range(1000, 1000 + count))


def ticks_for_size(size: BenchmarkSize) -> int:
    return 120 if size == BenchmarkSize.SMOKE else 500


def parse_experiment_plan(path: Path) -> list[str]:
    text = path.read_text()
    found = [experiment_id for experiment_id in EXPERIMENTS if experiment_id in text]
    missing = [experiment_id for experiment_id in EXPERIMENTS if experiment_id not in found]
    if missing:
        raise ValueError(f"experiment plan missing id(s): {', '.join(missing)}")
    return found


def current_git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return None


def write_run_outputs(
    out_dir: Path,
    *,
    workloads: list[str],
    policies: list[str],
    seeds: list[int],
    nodes: int,
    ticks: int,
    size: BenchmarkSize,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    metrics = run_matrix(workloads, policies, seeds, nodes, ticks)
    config = RunConfig(
        workloads=workloads,
        policies=policies,
        seeds=seeds,
        nodes=nodes,
        ticks=ticks,
        size=size,
        rule_parameters={policy: get_policy(policy).params for policy in policies},
        metric_definitions=METRIC_DEFINITIONS,
        git_commit=current_git_commit(),
    )
    (out_dir / "run_config.json").write_text(config.model_dump_json(indent=2) + "\n")
    write_metrics_csv(metrics, out_dir / "raw_metrics.csv")
    df = pd.DataFrame([metric.model_dump() for metric in metrics])
    summarize(df, ["policy"]).to_csv(out_dir / "summary_by_policy.csv", index=False)
    summarize(df, ["workload"]).to_csv(out_dir / "summary_by_workload.csv", index=False)
    (out_dir / "charts").mkdir(exist_ok=True)
    (out_dir / "charts" / "README.md").write_text(
        "# Charts\n\nCSV summaries are the canonical chart source for this prototype.\n"
    )
    if any(policy not in baseline_policy_names() for policy in policies):
        analyze_run(out_dir)
    else:
        (out_dir / "paired_comparisons.csv").write_text("")
        (out_dir / "comparison_report.json").write_text(json.dumps({"baseline_only": True}, indent=2) + "\n")


def run_baseline(out_dir: Path, *, size: BenchmarkSize, nodes: int = 64) -> None:
    write_run_outputs(
        out_dir,
        workloads=workload_names(),
        policies=baseline_policy_names(),
        seeds=seeds_for_size(size),
        nodes=nodes,
        ticks=ticks_for_size(size),
        size=size,
    )


def run_experiments(out_dir: Path, *, size: BenchmarkSize, nodes: int = 64) -> None:
    policies = sorted({policy for exp in EXPERIMENTS.values() for policy in exp["policies"]})
    write_run_outputs(
        out_dir,
        workloads=workload_names(),
        policies=policies,
        seeds=seeds_for_size(size),
        nodes=nodes,
        ticks=ticks_for_size(size),
        size=size,
    )
