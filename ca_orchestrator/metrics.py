"""Metrics collection and export."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from statistics import mean

from pydantic import BaseModel, Field

from ca_orchestrator.model import AgentNode, AgentStatus


class TickMetrics(BaseModel):
    tick: int
    completion_rate: float
    mean_progress: float
    cost_spent: float
    duplicate_effort: float
    verification_coverage: float
    queue_depth: int
    load_imbalance: float
    spawned_agents: int
    terminated_agents: int
    quality_score: float
    failed_agents: int
    custom: dict[str, float] = Field(default_factory=dict)


class RunResult(BaseModel):
    workload: str
    policy: str
    seed: int
    ticks: int
    final: TickMetrics
    series: list[TickMetrics]


def collect_tick_metrics(
    tick: int,
    nodes: list[AgentNode],
    custom: dict[str, float],
) -> TickMetrics:
    loads = [node.local_metrics.load for node in nodes]
    completed = sum(node.state == AgentStatus.COMPLETE for node in nodes)
    verifying = sum(node.state == AgentStatus.VERIFYING for node in nodes)
    return TickMetrics(
        tick=tick,
        completion_rate=completed / max(1, len(nodes)),
        mean_progress=mean(node.local_metrics.progress for node in nodes),
        cost_spent=sum(node.local_metrics.cost_spent for node in nodes),
        duplicate_effort=sum(node.local_metrics.redundancy_score for node in nodes),
        verification_coverage=verifying / max(1, len(nodes)),
        queue_depth=sum(node.local_metrics.queue_depth for node in nodes),
        load_imbalance=max(loads) - min(loads) if loads else 0.0,
        spawned_agents=len(nodes),
        terminated_agents=sum(node.state == AgentStatus.TERMINATED for node in nodes),
        quality_score=mean(node.local_metrics.quality_score for node in nodes),
        failed_agents=sum(node.state == AgentStatus.FAILED for node in nodes),
        custom=custom,
    )


def write_run_json(result: RunResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")


def write_summary_csv(results: list[RunResult], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "workload",
        "policy",
        "seed",
        "ticks",
        "completion_rate",
        "mean_progress",
        "cost_spent",
        "duplicate_effort",
        "verification_coverage",
        "queue_depth",
        "load_imbalance",
        "quality_score",
        "terminated_agents",
        "failed_agents",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            row = result.final.model_dump()
            writer.writerow(
                {
                    "workload": result.workload,
                    "policy": result.policy,
                    "seed": result.seed,
                    "ticks": result.ticks,
                    **{key: row[key] for key in fieldnames[4:]},
                }
            )


def write_summary_json(results: list[RunResult], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [result.model_dump(mode="json") for result in results]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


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


def write_metrics_csv(metrics: list[object], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [metric.model_dump() for metric in metrics]
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
