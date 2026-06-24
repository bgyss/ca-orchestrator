"""Discrete graph simulator."""

from __future__ import annotations

from copy import deepcopy
from random import Random

from ca_orchestrator.metrics import RunResult, collect_tick_metrics
from ca_orchestrator.model import AgentNode, AgentStatus, Signal
from ca_orchestrator.rules import RULES, RulePolicy, decay_signals
from ca_orchestrator.workloads import WORKLOADS


class Simulator:
    def __init__(
        self,
        nodes: list[AgentNode],
        *,
        workload: str,
        policy_name: str,
        policy: RulePolicy,
        seed: int,
        constraints_ticks: int,
        synchronous: bool = True,
    ) -> None:
        self.nodes = {node.id: deepcopy(node) for node in nodes}
        self.workload = workload
        self.policy_name = policy_name
        self.policy = policy
        self.rng = Random(seed)
        self.seed = seed
        self.constraints_ticks = constraints_ticks
        self.synchronous = synchronous

    def run(self, ticks: int) -> RunResult:
        from ca_orchestrator.workloads import WORKLOADS as _unused  # noqa: F401

        series = []
        constraints = None
        for factory_name, factory in WORKLOADS.items():
            if factory_name == self.workload:
                constraints = factory(len(self.nodes), self.seed).constraints
                break
        if constraints is None:
            raise ValueError(f"unknown workload: {self.workload}")
        constraints.deadline_ticks = self.constraints_ticks

        for tick in range(ticks):
            self._advance_intrinsic_state(tick)
            custom: dict[str, float] = {}
            if self.synchronous:
                next_nodes: dict[str, AgentNode] = {}
                for node in self.nodes.values():
                    result = self.policy(
                        node,
                        [self.nodes[nid] for nid in node.neighbors if nid in self.nodes],
                        constraints,
                        self.rng,
                        tick,
                    )
                    next_nodes[node.id] = result.node
                    for key, value in result.metrics.items():
                        custom[key] = custom.get(key, 0.0) + value
                self.nodes = next_nodes
            else:
                ids = list(self.nodes)
                self.rng.shuffle(ids)
                for node_id in ids:
                    node = self.nodes[node_id]
                    result = self.policy(
                        node,
                        [self.nodes[nid] for nid in node.neighbors if nid in self.nodes],
                        constraints,
                        self.rng,
                        tick,
                    )
                    self.nodes[node_id] = result.node
                    for key, value in result.metrics.items():
                        custom[key] = custom.get(key, 0.0) + value
            self._deliver_signals()
            metric = collect_tick_metrics(tick, list(self.nodes.values()), custom)
            series.append(metric)
        return RunResult(
            workload=self.workload,
            policy=self.policy_name,
            seed=self.seed,
            ticks=ticks,
            final=series[-1],
            series=series,
        )

    def _advance_intrinsic_state(self, tick: int) -> None:
        for node in self.nodes.values():
            node.inbox = decay_signals(node.inbox)
            if node.state in {AgentStatus.RUNNING, AgentStatus.VERIFYING, AgentStatus.MERGING}:
                node.local_metrics.progress = min(1.0, node.local_metrics.progress + 0.02)
                node.local_metrics.cost_spent += node.local_metrics.cost_rate
                node.local_metrics.load = max(0.0, min(1.0, node.local_metrics.load + 0.01))
            elif node.state == AgentStatus.IDLE:
                node.local_metrics.load = max(0.0, node.local_metrics.load - 0.03)
            if node.local_metrics.progress >= 1.0 and node.state in {
                AgentStatus.RUNNING,
                AgentStatus.VERIFYING,
                AgentStatus.MERGING,
            }:
                node.transition(AgentStatus.COMPLETE, tick)

    def _deliver_signals(self) -> None:
        deliveries: dict[str, list[Signal]] = {node_id: [] for node_id in self.nodes}
        for node in self.nodes.values():
            for signal in node.outbox:
                if signal.target:
                    if signal.target in deliveries:
                        deliveries[signal.target].append(signal)
                else:
                    for neighbor in node.neighbors:
                        if neighbor in deliveries:
                            deliveries[neighbor].append(signal)
            node.outbox = []
        for node_id, signals in deliveries.items():
            self.nodes[node_id].inbox.extend(signals)


def run_simulation(
    *,
    workload: str,
    rule: str,
    nodes: int,
    ticks: int,
    seed: int,
    mode: str = "sync",
) -> RunResult:
    workload_factory = WORKLOADS[workload]
    workload_spec = workload_factory(nodes, seed)
    policy = RULES[rule]
    simulator = Simulator(
        workload_spec.nodes,
        workload=workload,
        policy_name=rule,
        policy=policy,
        seed=seed,
        constraints_ticks=workload_spec.constraints.deadline_ticks,
        synchronous=mode == "sync",
    )
    return simulator.run(ticks)


# Synthetic matrix simulator used by the performance experiment harness.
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
