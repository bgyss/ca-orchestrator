from __future__ import annotations

import pandas as pd
import pytest

from ca_orchestrator.analysis import (
    bootstrap_ci,
    guardrail_summary,
    label_experiment,
    paired_comparisons,
    require_metrics,
    summarize,
)


def test_bootstrap_ci_is_deterministic() -> None:
    first = bootstrap_ci([1.0, 2.0, 3.0], samples=50)
    second = bootstrap_ci([1.0, 2.0, 3.0], samples=50)
    assert first == second


def test_paired_comparison_preserves_seed_pairs() -> None:
    df = pd.DataFrame(
        [
            {"workload": "w", "policy": "candidate", "seed": seed, "score": 2.0 + seed}
            for seed in range(30)
        ]
        + [
            {"workload": "w", "policy": "baseline", "seed": seed, "score": 1.0 + seed}
            for seed in range(30)
        ]
    )
    comparisons = paired_comparisons(
        df,
        candidate_policies=["candidate"],
        baseline_policies=["baseline"],
        primary_metric="score",
    )
    assert comparisons.loc[0, "sample_count"] == 30
    assert comparisons.loc[0, "win_rate_by_seed"] == 1.0


def test_lower_is_better_comparison_uses_favorable_direction() -> None:
    df = pd.DataFrame(
        [
            {"workload": "w", "policy": "candidate", "seed": seed, "p95_completion_time": 8.0}
            for seed in range(30)
        ]
        + [
            {"workload": "w", "policy": "baseline", "seed": seed, "p95_completion_time": 10.0}
            for seed in range(30)
        ]
    )
    comparisons = paired_comparisons(
        df,
        candidate_policies=["candidate"],
        baseline_policies=["baseline"],
        primary_metric="p95_completion_time",
    )
    assert comparisons.loc[0, "relative_delta_percent"] == -20.0
    assert comparisons.loc[0, "favorable_relative_delta_percent"] == 20.0
    assert comparisons.loc[0, "win_rate_by_seed"] == 1.0


def test_metric_aggregation_groups_numeric_columns() -> None:
    df = pd.DataFrame(
        [
            {"workload": "w", "policy": "p", "seed": 1, "completion_rate": 0.5},
            {"workload": "w", "policy": "p", "seed": 2, "completion_rate": 0.7},
        ]
    )
    summary = summarize(df, ["policy"])
    assert summary.loc[0, "completion_rate"] == pytest.approx(0.6)


def test_guardrail_summary_reports_failures() -> None:
    row = {
        "workload": "w",
        "seed": 1,
        "completion_rate": 1.0,
        "quality_score": 1.0,
        "quality_adjusted_completion_rate": 1.0,
        "cost_per_completed_task": 1.0,
        "duplicate_effort": 1.0,
        "wasted_work": 1.0,
        "p95_completion_time": 1.0,
        "failure_containment_time": 1.0,
    }
    df = pd.DataFrame(
        [
            {"policy": "baseline", **row},
            {"policy": "candidate", **row, "cost_per_completed_task": 1.2},
        ]
    )
    assert guardrail_summary(df, "candidate", "baseline")["cost_per_completed_task"] is False


def test_missing_metric_error_message_names_column() -> None:
    with pytest.raises(ValueError, match="missing required metric column\\(s\\): score"):
        require_metrics(pd.DataFrame({"other": [1]}), ["score"])


def test_label_experiment_accepts_two_workloads_with_favorable_ci() -> None:
    comparisons = pd.DataFrame(
        [
            {
                "workload": "w1",
                "candidate_policy": "candidate",
                "baseline_policy": "baseline",
                "metric": "score",
                "relative_delta_percent": 12.0,
                "bootstrap_95ci_low": 0.1,
                "win_rate_by_seed": 0.7,
                "sample_count": 30,
            },
            {
                "workload": "w2",
                "candidate_policy": "candidate",
                "baseline_policy": "baseline",
                "metric": "score",
                "relative_delta_percent": 14.0,
                "bootstrap_95ci_low": 0.2,
                "win_rate_by_seed": 0.8,
                "sample_count": 30,
            },
        ]
    )
    assert (
        label_experiment(
            comparisons,
            candidate_policy="candidate",
            baseline_policy="baseline",
            primary_metric="score",
        )
        == "accepted"
    )


def test_label_experiment_rejects_small_sample_as_inconclusive() -> None:
    comparisons = pd.DataFrame(
        [
            {
                "workload": "w1",
                "candidate_policy": "candidate",
                "baseline_policy": "baseline",
                "metric": "score",
                "favorable_relative_delta_percent": 50.0,
                "bootstrap_95ci_low": 0.1,
                "win_rate_by_seed": 1.0,
                "sample_count": 5,
            }
        ]
    )
    assert (
        label_experiment(
            comparisons,
            candidate_policy="candidate",
            baseline_policy="baseline",
            primary_metric="score",
        )
        == "inconclusive"
    )
