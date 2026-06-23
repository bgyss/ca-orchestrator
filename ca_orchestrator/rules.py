"""Local rule policies for CA-inspired agent coordination."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from random import Random

from ca_orchestrator.model import (
    AgentNode,
    AgentStatus,
    GlobalConstraints,
    RuleResult,
    Signal,
    SignalKind,
)

RulePolicy = Callable[[AgentNode, list[AgentNode], GlobalConstraints, Random, int], RuleResult]


def _copy(node: AgentNode) -> AgentNode:
    clone = deepcopy(node)
    clone.outbox = []
    return clone


def pressure_diffusion_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = _copy(node)
    metrics: dict[str, float] = {}
    if node.local_metrics.load > 0.78 or node.local_metrics.queue_depth >= 4:
        updated.emit(SignalKind.PRESSURE, strength=node.local_metrics.load, ttl=2)
        metrics["pressure_emitted"] = 1.0
    incoming_pressure = sum(s.strength for s in node.inbox if s.kind == SignalKind.PRESSURE)
    can_accept = (
        node.state in {AgentStatus.IDLE, AgentStatus.RUNNING}
        and node.local_metrics.load < 0.55
        and node.local_metrics.deadline_pressure < 0.85
        and node.local_metrics.memory_pressure < 0.85
    )
    if incoming_pressure and can_accept:
        updated.local_metrics.queue_depth += 1
        updated.local_metrics.load = min(1.0, updated.local_metrics.load + 0.18)
        updated.emit(SignalKind.DELEGATE, strength=min(1.0, incoming_pressure * 0.5), ttl=1)
        updated.transition(AgentStatus.RUNNING, tick)
        metrics["delegated_work_accepted"] = 1.0
    elif updated.local_metrics.queue_depth > 0 and rng.random() < 0.18:
        updated.local_metrics.queue_depth -= 1
    return RuleResult(node=updated, metrics=metrics)


def verification_recruitment_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = _copy(node)
    metrics: dict[str, float] = {}
    needs_verifier = (
        node.local_metrics.confidence < 0.55 or node.local_metrics.verification_debt > 0.6
    )
    if needs_verifier:
        updated.emit(
            SignalKind.VERIFY,
            strength=max(0.4, node.local_metrics.verification_debt),
            ttl=2,
        )
        metrics["verification_requested"] = 1.0
    demand = sum(s.strength for s in node.inbox if s.kind == SignalKind.VERIFY)
    if (
        demand
        and node.local_metrics.load < 0.65
        and node.state in {AgentStatus.IDLE, AgentStatus.RUNNING}
    ):
        updated.transition(AgentStatus.VERIFYING, tick)
        updated.local_metrics.load = min(1.0, updated.local_metrics.load + 0.12)
        updated.local_metrics.verification_debt = max(
            0.0,
            updated.local_metrics.verification_debt - 0.25,
        )
        updated.emit(SignalKind.QUALITY, strength=0.2 + rng.random() * 0.2, ttl=1)
        metrics["verifier_recruited"] = 1.0
    quality_signal = sum(s.strength for s in node.inbox if s.kind == SignalKind.QUALITY)
    if quality_signal:
        updated.local_metrics.quality_score = min(
            1.0,
            node.local_metrics.quality_score + quality_signal,
        )
        updated.local_metrics.confidence = min(
            1.0,
            node.local_metrics.confidence + quality_signal / 2,
        )
    return RuleResult(node=updated, metrics=metrics)


def recursion_suppression_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = _copy(node)
    neighbor_redundancy = sum(n.local_metrics.redundancy_score for n in neighbors) / max(
        1,
        len(neighbors),
    )
    budget_pressure = node.local_metrics.cost_spent / constraints.budget_limit
    suppression = max(node.local_metrics.redundancy_score, neighbor_redundancy, budget_pressure)
    metrics: dict[str, float] = {"suppression_pressure": suppression}
    if node.local_metrics.branch_depth >= constraints.max_branch_depth or suppression > 0.72:
        updated.emit(SignalKind.SUPPRESS, strength=suppression, ttl=2)
        updated.local_metrics.queue_depth = max(0, updated.local_metrics.queue_depth - 1)
        if node.state == AgentStatus.IDLE:
            updated.transition(AgentStatus.TERMINATED, tick)
        metrics["spawn_suppressed"] = 1.0
    return RuleResult(node=updated, metrics=metrics)


def failure_containment_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = _copy(node)
    metrics: dict[str, float] = {}
    if node.local_metrics.tool_health < 0.35 or node.state == AgentStatus.FAILED:
        updated.emit(SignalKind.FAILURE, strength=1.0 - node.local_metrics.tool_health, ttl=2)
        metrics["failure_warning_emitted"] = 1.0
    failure_pressure = sum(s.strength for s in node.inbox if s.kind == SignalKind.FAILURE)
    if failure_pressure:
        updated.local_metrics.tool_health = max(
            0.0,
            node.local_metrics.tool_health - 0.08 * failure_pressure,
        )
        if updated.local_metrics.retry_count >= constraints.max_retries:
            updated.transition(AgentStatus.TERMINATED, tick)
            metrics["failure_terminated"] = 1.0
        elif node.state in {AgentStatus.RUNNING, AgentStatus.IDLE}:
            updated.local_metrics.retry_count += 1
            updated.transition(AgentStatus.BLOCKED, tick)
            metrics["failure_contained"] = 1.0
    elif node.state == AgentStatus.BLOCKED and node.local_metrics.tool_health > 0.55:
        updated.transition(AgentStatus.RUNNING, tick)
    return RuleResult(node=updated, metrics=metrics)


def merge_coordination_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = _copy(node)
    metrics: dict[str, float] = {}
    if node.local_metrics.progress >= 0.92 and node.local_metrics.quality_score >= 0.5:
        updated.emit(SignalKind.READY_TO_MERGE, strength=node.local_metrics.quality_score, ttl=2)
        metrics["partial_ready"] = 1.0
    ready = [s for s in node.inbox if s.kind == SignalKind.READY_TO_MERGE and s.strength >= 0.5]
    if len(ready) >= 2 and node.state in {AgentStatus.IDLE, AgentStatus.RUNNING}:
        updated.transition(AgentStatus.MERGING, tick)
        updated.local_metrics.quality_score = min(
            1.0,
            node.local_metrics.quality_score + 0.08 * len(ready),
        )
        updated.local_metrics.progress = min(1.0, node.local_metrics.progress + 0.2)
        metrics["merge_started"] = 1.0
    if node.state == AgentStatus.MERGING and node.local_metrics.progress >= 0.98:
        updated.transition(AgentStatus.COMPLETE, tick)
        metrics["merge_completed"] = 1.0
    return RuleResult(node=updated, metrics=metrics)


def composed_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    current = node
    totals: dict[str, float] = {}
    for rule in (
        failure_containment_rule,
        recursion_suppression_rule,
        pressure_diffusion_rule,
        verification_recruitment_rule,
        merge_coordination_rule,
    ):
        result = rule(current, neighbors, constraints, rng, tick)
        current = result.node
        for key, value in result.metrics.items():
            totals[key] = totals.get(key, 0.0) + value
    return RuleResult(node=current, metrics=totals)


def random_decentralized_rule(
    node: AgentNode,
    neighbors: list[AgentNode],
    constraints: GlobalConstraints,
    rng: Random,
    tick: int,
) -> RuleResult:
    updated = _copy(node)
    if node.state == AgentStatus.IDLE and rng.random() < 0.2:
        updated.transition(AgentStatus.RUNNING, tick)
    if node.state == AgentStatus.RUNNING and rng.random() < 0.08:
        updated.local_metrics.progress = min(1.0, node.local_metrics.progress + rng.random() * 0.2)
    return RuleResult(node=updated, metrics={"random_moves": 1.0})


RULES: dict[str, RulePolicy] = {
    "pressure_diffusion": pressure_diffusion_rule,
    "verification_recruitment": verification_recruitment_rule,
    "recursion_suppression": recursion_suppression_rule,
    "failure_containment": failure_containment_rule,
    "merge_coordination": merge_coordination_rule,
    "composed": composed_rule,
    "random_decentralized": random_decentralized_rule,
}


def decay_signals(signals: list[Signal]) -> list[Signal]:
    return [
        signal.model_copy(update={"ttl": signal.ttl - 1})
        for signal in signals
        if signal.ttl > 1
    ]
