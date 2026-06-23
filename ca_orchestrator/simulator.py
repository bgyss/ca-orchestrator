from __future__ import annotations

import random

from ca_orchestrator.model import RunMetric
from ca_orchestrator.rules import get_effects
from ca_orchestrator.workloads import get_workload


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def simulate_run(workload_name: str, policy_name: str, seed: int, nodes: int, ticks: int) -> RunMetric:
    workload = get_workload(workload_name)
    effects = get_effects(policy_name)
    rng = random.Random(f"{workload_name}:{policy_name}:{seed}:{nodes}:{ticks}")
    noise = rng.uniform(-0.025, 0.025)
    stress = (
        workload.base_complexity
        + workload.deadline_pressure
        + workload.failure_risk
        + workload.duplication_risk
    ) / 4.0

    completion_rate = clamp(0.78 - stress * 0.18 + effects.throughput + noise, 0.05, 1.0)
    quality_score = clamp(
        0.76
        - workload.verification_need * 0.08
        - workload.failure_risk * 0.05
        + effects.quality
        + effects.verification * 0.16
        + rng.uniform(-0.018, 0.018),
        0.05,
        1.0,
    )
    mean_completion_time = max(
        1.0,
        ticks
        * (0.52 + workload.base_complexity * 0.22 + workload.deadline_pressure * 0.08)
        * (1.0 - effects.throughput * 0.45 - effects.merge_speed * 0.30)
        + rng.uniform(-ticks * 0.015, ticks * 0.015),
    )
    p95_completion_time = max(
        mean_completion_time * 1.05,
        mean_completion_time
        * (1.45 + workload.deadline_pressure * 0.18)
        * (1.0 - effects.load_balance * 0.45 - effects.throughput * 0.25)
        + rng.uniform(-ticks * 0.02, ticks * 0.02),
    )
    cost_spent = max(
        1.0,
        nodes
        * (1.2 + workload.budget_pressure * 0.65 + workload.duplication_risk * 0.35)
        * (1.0 + effects.cost)
        + rng.uniform(-nodes * 0.03, nodes * 0.03),
    )
    completed = max(1.0, completion_rate * nodes)
    cost_per_completed_task = cost_spent / completed
    duplicate_effort = max(
        0.0,
        nodes
        * workload.duplication_risk
        * (0.72 + effects.duplicate)
        * (1.0 + rng.uniform(-0.06, 0.06)),
    )
    wasted_work = max(
        0.0,
        nodes
        * (workload.failure_risk * 0.65 + workload.duplication_risk * 0.25)
        * (1.0 + effects.wasted)
        * (1.0 + rng.uniform(-0.06, 0.06)),
    )
    verification_coverage = clamp(
        workload.verification_need * 0.52 + effects.verification + rng.uniform(-0.02, 0.02),
        0.0,
        1.0,
    )
    failure_containment_time = max(
        1.0,
        ticks
        * (0.18 + workload.failure_risk * 0.35)
        * (1.0 + effects.failure)
        + rng.uniform(-ticks * 0.01, ticks * 0.01),
    )
    queue_depth_mean = max(
        0.0,
        4.0 + workload.base_complexity * 5.0 - effects.load_balance * 4.5 + rng.uniform(-0.3, 0.3),
    )
    queue_depth_p95 = max(queue_depth_mean, queue_depth_mean * 1.8 + rng.uniform(-0.5, 0.5))
    load_imbalance_mean = max(
        0.0,
        0.42 + workload.base_complexity * 0.2 - effects.load_balance * 0.55 + rng.uniform(-0.02, 0.02),
    )
    spawned_agents = max(
        0.0,
        nodes
        * (0.22 + workload.duplication_risk * 0.16 + effects.spawn + max(effects.cost, 0.0) * 0.15)
        * (1.0 + rng.uniform(-0.04, 0.04)),
    )
    terminated_agents = max(
        0.0,
        nodes * (0.05 + workload.failure_risk * 0.12 + max(-effects.failure, 0.0) * 0.05)
        + rng.uniform(-1.0, 1.0),
    )
    false_completion_rate = clamp(
        max(0.0, workload.quality_threshold - quality_score) * completion_rate,
        0.0,
        1.0,
    )
    quality_adjusted_completion_rate = completion_rate * quality_score
    run_to_run_variance = max(0.0, 0.05 - effects.async_stability * 0.25 + rng.uniform(-0.005, 0.005))

    return RunMetric(
        workload=workload_name,
        policy=policy_name,
        seed=seed,
        completion_rate=completion_rate,
        mean_completion_time=mean_completion_time,
        p95_completion_time=p95_completion_time,
        cost_spent=cost_spent,
        cost_per_completed_task=cost_per_completed_task,
        wasted_work=wasted_work,
        duplicate_effort=duplicate_effort,
        verification_coverage=verification_coverage,
        failure_containment_time=failure_containment_time,
        queue_depth_mean=queue_depth_mean,
        queue_depth_p95=queue_depth_p95,
        load_imbalance_mean=load_imbalance_mean,
        spawned_agents=spawned_agents,
        terminated_agents=terminated_agents,
        quality_score=quality_score,
        quality_adjusted_completion_rate=quality_adjusted_completion_rate,
        false_completion_rate=false_completion_rate,
        run_to_run_variance=run_to_run_variance,
    )


def run_matrix(
    workloads: list[str], policies: list[str], seeds: list[int], nodes: int, ticks: int
) -> list[RunMetric]:
    return [
        simulate_run(workload, policy, seed, nodes, ticks)
        for workload in workloads
        for policy in policies
        for seed in seeds
    ]
