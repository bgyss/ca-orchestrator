from __future__ import annotations

import csv
from pathlib import Path

from ca_orchestrator.model import RunMetric


METRIC_DEFINITIONS: dict[str, str] = {
    "completion_rate": "Completed task fraction from 0 to 1.",
    "mean_completion_time": "Mean simulated ticks to completion.",
    "p95_completion_time": "95th percentile simulated ticks to completion.",
    "cost_spent": "Total simulated cost units spent.",
    "cost_per_completed_task": "Cost divided by completed task count.",
    "wasted_work": "Simulated work units spent on failed or invalidated paths.",
    "duplicate_effort": "Simulated redundant work units.",
    "verification_coverage": "Fraction of completed outputs checked by verifier agents.",
    "failure_containment_time": "Ticks until failure impact stops spreading.",
    "queue_depth_mean": "Mean local queue depth.",
    "queue_depth_p95": "95th percentile local queue depth.",
    "load_imbalance_mean": "Mean spread between high and low node load.",
    "spawned_agents": "Number of simulated spawned agents.",
    "terminated_agents": "Number of simulated terminated agents.",
    "quality_score": "Mean latent quality score from 0 to 1.",
    "quality_adjusted_completion_rate": "completion_rate * quality_score for completed tasks.",
    "false_completion_rate": "Completed task fraction below workload acceptance threshold.",
    "run_to_run_variance": "Within-policy variance estimate for stability experiments.",
}

LOWER_IS_BETTER = {
    "mean_completion_time",
    "p95_completion_time",
    "cost_spent",
    "cost_per_completed_task",
    "wasted_work",
    "duplicate_effort",
    "failure_containment_time",
    "queue_depth_mean",
    "queue_depth_p95",
    "load_imbalance_mean",
    "spawned_agents",
    "terminated_agents",
    "false_completion_rate",
    "run_to_run_variance",
}


def metric_direction(metric: str) -> str:
    return "lower" if metric in LOWER_IS_BETTER else "higher"


def write_metrics_csv(metrics: list[RunMetric], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [metric.model_dump() for metric in metrics]
    if not rows:
        return
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
