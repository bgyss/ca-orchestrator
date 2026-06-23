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
