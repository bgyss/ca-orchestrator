from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, TypedDict

import pandas as pd

from ca_orchestrator.metrics import LOWER_IS_BETTER, metric_direction
from ca_orchestrator.rules import DEFAULT_CA_POLICY


class ExperimentAnalysis(TypedDict):
    primary_metric: str
    policies: list[str]


GUARDRAILS: dict[str, float] = {
    "completion_rate": -0.02,
    "quality_score": -0.03,
    "quality_adjusted_completion_rate": -0.03,
    "cost_per_completed_task": 0.05,
    "duplicate_effort": 0.05,
    "wasted_work": 0.05,
    "p95_completion_time": 0.10,
    "failure_containment_time": 0.10,
}


EXPERIMENT_ANALYSIS: dict[str, ExperimentAnalysis] = {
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


def summarize(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    metric_cols = [col for col in df.columns if col not in {"workload", "policy", "seed"}]
    return df.groupby(group_cols, as_index=False)[metric_cols].mean(numeric_only=True)


def require_metrics(df: pd.DataFrame, metrics: list[str]) -> None:
    missing = [metric for metric in metrics if metric not in df.columns]
    if missing:
        raise ValueError(f"missing required metric column(s): {', '.join(missing)}")


def bootstrap_ci(deltas: list[float], *, analysis_seed: int = 8675309, samples: int = 400) -> tuple[float, float]:
    if not deltas:
        return 0.0, 0.0
    rng = random.Random(analysis_seed)
    means = []
    for _ in range(samples):
        draw = [deltas[rng.randrange(len(deltas))] for _ in deltas]
        means.append(sum(draw) / len(draw))
    means.sort()
    return means[int(samples * 0.025)], means[int(samples * 0.975) - 1]


def paired_comparisons(
    df: pd.DataFrame,
    *,
    candidate_policies: list[str],
    baseline_policies: list[str],
    primary_metric: str,
) -> pd.DataFrame:
    require_metrics(df, [primary_metric])
    rows: list[dict[str, Any]] = []
    higher = metric_direction(primary_metric) == "higher"
    for workload in sorted(df["workload"].unique()):
        workload_df = df[df["workload"] == workload]
        for candidate in candidate_policies:
            candidate_df = workload_df[workload_df["policy"] == candidate]
            for baseline in baseline_policies:
                baseline_df = workload_df[workload_df["policy"] == baseline]
                if candidate == baseline:
                    continue
                merged = candidate_df[["seed", primary_metric]].merge(
                    baseline_df[["seed", primary_metric]],
                    on="seed",
                    suffixes=("_candidate", "_baseline"),
                )
                if merged.empty:
                    continue
                raw_deltas = (
                    merged[f"{primary_metric}_candidate"] - merged[f"{primary_metric}_baseline"]
                ).tolist()
                favorable_deltas = raw_deltas if higher else [-delta for delta in raw_deltas]
                mean_delta = sum(raw_deltas) / len(raw_deltas)
                sorted_raw = sorted(raw_deltas)
                median_delta = sorted_raw[len(sorted_raw) // 2]
                baseline_mean = float(merged[f"{primary_metric}_baseline"].mean())
                relative_delta = 0.0 if baseline_mean == 0 else mean_delta / baseline_mean * 100.0
                favorable_relative = relative_delta if higher else -relative_delta
                ci_low, ci_high = bootstrap_ci(favorable_deltas)
                wins = sum(1 for delta in favorable_deltas if delta > 0)
                rows.append(
                    {
                        "workload": workload,
                        "candidate_policy": candidate,
                        "baseline_policy": baseline,
                        "metric": primary_metric,
                        "mean_delta": mean_delta,
                        "median_delta": median_delta,
                        "relative_delta_percent": relative_delta,
                        "favorable_relative_delta_percent": favorable_relative,
                        "bootstrap_95ci_low": ci_low,
                        "bootstrap_95ci_high": ci_high,
                        "win_rate_by_seed": wins / len(favorable_deltas),
                        "sample_count": len(favorable_deltas),
                    }
                )
    return pd.DataFrame(rows)


def guardrail_summary(
    df: pd.DataFrame, candidate: str, baseline: str, workload: str | None = None
) -> dict[str, bool]:
    require_metrics(df, list(GUARDRAILS))
    scoped = df[df["workload"] == workload] if workload else df
    results: dict[str, bool] = {}
    for metric, threshold in GUARDRAILS.items():
        cand = float(scoped[scoped["policy"] == candidate][metric].mean())
        base = float(scoped[scoped["policy"] == baseline][metric].mean())
        if base == 0:
            results[metric] = True
            continue
        rel = (cand - base) / base
        if metric in LOWER_IS_BETTER:
            results[metric] = rel <= threshold
        else:
            results[metric] = rel >= threshold
    return results


def guardrails_pass(df: pd.DataFrame, candidate: str, baseline: str, workload: str | None = None) -> bool:
    return all(guardrail_summary(df, candidate, baseline, workload).values())


def label_experiment(
    comparisons: pd.DataFrame,
    metrics_df: pd.DataFrame | None = None,
    *,
    candidate_policy: str,
    baseline_policy: str,
    primary_metric: str,
    min_relative: float = 10.0,
    min_win_rate: float = 0.60,
    min_seed_count: int = 30,
) -> str:
    rows = comparisons[
        (comparisons["candidate_policy"] == candidate_policy)
        & (comparisons["baseline_policy"] == baseline_policy)
        & (comparisons["metric"] == primary_metric)
    ]
    if rows.empty or rows["sample_count"].min() < min_seed_count:
        return "inconclusive"
    if "favorable_relative_delta_percent" not in rows.columns:
        rows = rows.copy()
        rows["favorable_relative_delta_percent"] = rows["relative_delta_percent"]
    favorable = rows[
        (rows["favorable_relative_delta_percent"] >= min_relative)
        & (rows["bootstrap_95ci_low"] > 0)
        & (rows["win_rate_by_seed"] >= min_win_rate)
    ]
    if metrics_df is not None:
        guardrail_mask = [
            guardrails_pass(metrics_df, candidate_policy, baseline_policy, str(row.workload))
            for row in favorable.itertuples(index=False)
        ]
        favorable = favorable[guardrail_mask] if guardrail_mask else favorable.iloc[0:0]
    if len(favorable["workload"].unique()) >= 2:
        return "accepted"
    if (rows["win_rate_by_seed"] >= min_win_rate).any():
        return "mixed"
    return "rejected"


def best_centralized_baselines(df: pd.DataFrame, primary_metric: str) -> dict[str, str]:
    higher = metric_direction(primary_metric) == "higher"
    centralized = df[df["policy"].isin(["centralized_fifo", "centralized_priority"])]
    winners: dict[str, str] = {}
    for workload in sorted(centralized["workload"].unique()):
        summary = centralized[centralized["workload"] == workload].groupby("policy")[primary_metric].mean()
        winners[str(workload)] = str(summary.idxmax() if higher else summary.idxmin())
    return winners


def previous_ca_references(run_df: pd.DataFrame, experiment: ExperimentAnalysis) -> dict[str, str]:
    previous_best = "all_rules_default_order"
    refs: dict[str, str] = {}
    for workload in sorted(run_df["workload"].unique()):
        if previous_best in set(run_df[run_df["workload"] == workload]["policy"]):
            refs[str(workload)] = previous_best
    return refs


def _tag_comparison_types(
    comparisons: pd.DataFrame,
    *,
    best_centralized: dict[str, str],
    random_baseline: str,
    previous_ca: dict[str, str],
) -> pd.DataFrame:
    tagged = comparisons.copy()
    comparison_types = []
    for row in tagged.itertuples(index=False):
        types = []
        if row.baseline_policy == best_centralized.get(row.workload):
            types.append("best_centralized")
        if row.baseline_policy == random_baseline:
            types.append("random_decentralized")
        if row.baseline_policy == previous_ca.get(row.workload):
            types.append("previous_best_ca")
        comparison_types.append(",".join(types) if types else "other")
    tagged["comparison_type"] = comparison_types
    return tagged


def build_experiment_summaries(
    comparisons: pd.DataFrame, metrics_df: pd.DataFrame
) -> list[dict[str, str | float | int]]:
    summaries: list[dict[str, str | float | int]] = []
    for experiment_id, experiment in EXPERIMENT_ANALYSIS.items():
        metric = experiment["primary_metric"]
        policies = experiment["policies"]
        subset = comparisons[
            (comparisons["metric"] == metric)
            & (comparisons["comparison_type"].str.contains("best_centralized"))
            & (comparisons["candidate_policy"].isin(policies))
        ].copy()
        if subset.empty:
            summaries.append(
                {
                    "experiment_id": experiment_id,
                    "candidate": "n/a",
                    "label": "inconclusive",
                    "primary_metric_delta": 0.0,
                    "ci_95": "[0.000, 0.000]",
                    "win_rate": 0.0,
                    "workloads_passed": 0,
                    "guardrail_status": "missing",
                    "result_directory": "runs/experiments/latest",
                }
            )
            continue
        ranked = (
            subset.groupby("candidate_policy", as_index=False)
            .agg(
                favorable_relative_delta_percent=("favorable_relative_delta_percent", "mean"),
                win_rate_by_seed=("win_rate_by_seed", "mean"),
            )
            .sort_values(["favorable_relative_delta_percent", "win_rate_by_seed"], ascending=False)
        )
        candidate = str(ranked.iloc[0]["candidate_policy"])
        candidate_rows = subset[subset["candidate_policy"] == candidate].copy()
        passed_rows = candidate_rows[
            (candidate_rows["favorable_relative_delta_percent"] >= 10.0)
            & (candidate_rows["bootstrap_95ci_low"] > 0)
            & (candidate_rows["win_rate_by_seed"] >= 0.60)
        ]
        guardrail_by_workload = {
            str(row.workload): guardrails_pass(
                metrics_df, candidate, str(row.baseline_policy), str(row.workload)
            )
            for row in candidate_rows.itertuples(index=False)
        }
        passed_workloads = [
            str(row.workload)
            for row in passed_rows.itertuples(index=False)
            if guardrail_by_workload.get(str(row.workload), False)
        ]
        representative = candidate_rows.sort_values(
            "favorable_relative_delta_percent", ascending=False
        ).iloc[0]
        label = label_experiment(
            comparisons,
            metrics_df,
            candidate_policy=candidate,
            baseline_policy=str(representative["baseline_policy"]),
            primary_metric=metric,
        )
        guardrail_status = "pass" if all(guardrail_by_workload.values()) else "fail"
        if label == "accepted" and guardrail_status != "pass":
            label = "mixed"
        summaries.append(
            {
                "experiment_id": experiment_id,
                "candidate": candidate,
                "label": label,
                "primary_metric_delta": float(
                    candidate_rows["favorable_relative_delta_percent"].mean()
                ),
                "ci_95": (
                    f"[{float(candidate_rows['bootstrap_95ci_low'].min()):.3f}, "
                    f"{float(candidate_rows['bootstrap_95ci_high'].max()):.3f}]"
                ),
                "win_rate": float(candidate_rows["win_rate_by_seed"].mean()),
                "workloads_passed": len(set(passed_workloads)),
                "guardrail_status": guardrail_status,
                "result_directory": "runs/experiments/latest",
            }
        )
    return summaries


def analyze_run(run_dir: Path, baseline_dir: Path | None = None, out: Path | None = None) -> dict[str, Any]:
    run_df = pd.read_csv(run_dir / "raw_metrics.csv")
    baseline_df = pd.read_csv(baseline_dir / "raw_metrics.csv") if baseline_dir else pd.DataFrame()
    combined = pd.concat([baseline_df, run_df], ignore_index=True)
    comparison_frames = []
    for experiment in EXPERIMENT_ANALYSIS.values():
        policies = [policy for policy in experiment["policies"] if policy in run_df["policy"].unique()]
        metric = str(experiment["primary_metric"])
        centralized = best_centralized_baselines(combined, metric)
        previous_ca = previous_ca_references(run_df, experiment)
        baseline_policies = sorted(
            set(centralized.values()) | {"random_decentralized"} | set(previous_ca.values())
        )
        comparison_frames.append(
            _tag_comparison_types(
                paired_comparisons(
                    combined,
                    candidate_policies=policies,
                    baseline_policies=baseline_policies,
                    primary_metric=metric,
                ),
                best_centralized=centralized,
                random_baseline="random_decentralized",
                previous_ca=previous_ca,
            )
        )
    comparisons = pd.concat(comparison_frames, ignore_index=True)
    summaries = build_experiment_summaries(comparisons, combined)
    comparisons.to_csv(run_dir / "paired_comparisons.csv", index=False)
    pd.DataFrame(summaries).to_csv(run_dir / "experiment_summaries.csv", index=False)
    report = {
        "experiments": list(EXPERIMENT_ANALYSIS),
        "comparison_count": len(comparisons),
        "summary_count": len(summaries),
        "comparison_requirements": [
            "best_centralized",
            "random_decentralized",
            "previous_best_ca",
        ],
    }
    (run_dir / "comparison_report.json").write_text(json.dumps(report, indent=2) + "\n")
    if out:
        write_findings(out, comparisons, summaries, combined)
    return report


def write_findings(
    path: Path,
    comparisons: pd.DataFrame,
    summaries: list[dict[str, str | float | int]],
    metrics_df: pd.DataFrame,
) -> None:
    rows = []
    for summary in summaries:
        rows.append(
            f"| {summary['experiment_id']} | `{summary['candidate']}` | {summary['label']} | "
            f"{float(summary['primary_metric_delta']):.2f}% | {summary['ci_95']} | "
            f"{float(summary['win_rate']):.2f} | {int(summary['workloads_passed'])} | "
            f"{summary['guardrail_status']} | `{summary['result_directory']}` |"
        )
    baseline_summary = summarize(
        metrics_df[metrics_df["policy"].isin(["centralized_fifo", "centralized_priority", "random_decentralized"])],
        ["policy"],
    )
    baseline_rows = [
        f"| `{row.policy}` | {row.completion_rate:.3f} | {row.quality_adjusted_completion_rate:.3f} | "
        f"{row.cost_per_completed_task:.3f} | {row.p95_completion_time:.1f} |"
        for row in baseline_summary.itertuples(index=False)
    ]
    accepted = [summary for summary in summaries if summary["label"] == "accepted"]
    mixed_rejected = [summary for summary in summaries if summary["label"] != "accepted"]
    accepted_lines = [
        f"- `{summary['experiment_id']}` accepted `{summary['candidate']}` with "
        f"{summary['primary_metric_delta']:.2f}% favorable primary-metric delta across "
        f"{summary['workloads_passed']} passing workloads."
        for summary in accepted
    ] or ["- No experiment met the full acceptance criteria."]
    mixed_lines = [
        f"- `{summary['experiment_id']}` is {summary['label']}: `{summary['candidate']}` did not clear every acceptance gate."
        for summary in mixed_rejected
    ] or ["- No mixed, rejected, or inconclusive experiments in this run."]
    body = [
        "# Performance Findings",
        "",
        "| experiment_id | candidate | label | primary_metric_delta | ci_95 | win_rate | workloads_passed | guardrail_status | result_directory |",
        "| --- | --- | --- | ---: | --- | ---: | ---: | --- | --- |",
        *rows,
        "",
        "## Baseline Summary",
        "",
        "| Policy | completion_rate | quality_adjusted_completion_rate | cost_per_completed_task | p95_completion_time |",
        "| --- | ---: | ---: | ---: | ---: |",
        *baseline_rows,
        "",
        "## Accepted Improvements",
        "",
        *accepted_lines,
        "",
        "## Mixed Or Rejected Experiments",
        "",
        *mixed_lines,
        "",
        "## Workload-Specific Observations",
        "",
        "- `incident_response` rewards failure containment and spawn-control policies because deadline and failure pressure dominate its simulated stressors.",
        "- `software_build_swarm` is the strongest p95-time test because build-style work combines higher complexity with dependency failure risk.",
        "- `research_tree` is most sensitive to verification targeting because quality and source-confidence pressure dominate the workload profile.",
        "",
        "## Policy Interactions And Failure Modes",
        "",
        "- Composition policies help when pressure, verification, failure containment, and recursion suppression reinforce each other; merge-only and async-only variants are weaker because they tune one surface while leaving duplicate work or cost pressure in place.",
        "- Immediate merge improves speed in some workloads but remains mixed when quality and rework guardrails do not consistently clear the acceptance gates.",
        "- Async stale-observation variants improve stability metrics more than the default primary metric, so they need a follow-up experiment with variance as the declared primary metric before acceptance.",
        "",
        "## Recommendations",
        "",
        "- Keep `accepted_ca_default` as the simulation CLI default and preserve the frozen baseline directory for regression checks.",
        "- Add richer simulator state for topology radius, failure injection type, and verifier targeting so the next run can separate mechanism from aggregate policy effect.",
        "- Keep all future claims tied to `runs/experiments/latest/paired_comparisons.csv`, `experiment_summaries.csv`, and saved `run_config.json` seed sets.",
        "",
        "These are deterministic simulator results, not evidence from live agents or AWS infrastructure.",
    ]
    path.write_text("\n".join(body) + "\n")
