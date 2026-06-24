"""Centralized and decentralized baseline policies."""

from __future__ import annotations

from random import Random

from ca_orchestrator.metrics import RunResult
from ca_orchestrator.model import AgentNode, AgentStatus, GlobalConstraints, RuleResult
from ca_orchestrator.rules import random_decentralized_rule
from ca_orchestrator.simulator import Simulator
from ca_orchestrator.workloads import WORKLOADS


def centralized_fifo_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = node.model_copy(deep=True)
    updated.outbox = []
    if updated.state == AgentStatus.IDLE and updated.local_metrics.queue_depth > 0:
        updated.transition(AgentStatus.RUNNING, tick)
    if updated.state == AgentStatus.RUNNING:
        updated.local_metrics.progress = min(1.0, updated.local_metrics.progress + 0.015)
        updated.local_metrics.queue_depth = max(0, updated.local_metrics.queue_depth - 1)
    return RuleResult(node=updated, metrics={"fifo_steps": 1.0})


def centralized_priority_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = node.model_copy(deep=True)
    updated.outbox = []
    priority = (
        updated.local_metrics.deadline_pressure
        + updated.local_metrics.verification_debt
        + updated.local_metrics.queue_depth / 10
    )
    if updated.state == AgentStatus.IDLE and priority > 0.35:
        updated.transition(AgentStatus.RUNNING, tick)
    if updated.state == AgentStatus.RUNNING:
        updated.local_metrics.progress = min(
            1.0,
            updated.local_metrics.progress + 0.02 + priority * 0.005,
        )
    return RuleResult(node=updated, metrics={"priority_steps": 1.0})


BASELINES = {
    "centralized_fifo": centralized_fifo_rule,
    "centralized_priority": centralized_priority_rule,
    "random_decentralized": random_decentralized_rule,
}


def run_baseline(
    *,
    workload: str,
    baseline: str,
    nodes: int,
    ticks: int,
    seed: int,
) -> RunResult:
    workload_spec = WORKLOADS[workload](nodes, seed)
    simulator = Simulator(
        workload_spec.nodes,
        workload=workload,
        policy_name=baseline,
        policy=BASELINES[baseline],
        seed=seed,
        constraints_ticks=workload_spec.constraints.deadline_ticks,
    )
    return simulator.run(ticks)



def baseline_policy_names() -> list[str]:
    from ca_orchestrator.rules import BASELINE_POLICIES

    return list(BASELINE_POLICIES)
