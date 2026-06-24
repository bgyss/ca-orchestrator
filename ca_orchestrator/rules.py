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


# Experiment policy catalog used by the performance harness.
from dataclasses import dataclass

from ca_orchestrator.model import PolicySpec


@dataclass(frozen=True)
class PolicyEffects:
    throughput: float = 0.0
    quality: float = 0.0
    cost: float = 0.0
    duplicate: float = 0.0
    wasted: float = 0.0
    verification: float = 0.0
    failure: float = 0.0
    load_balance: float = 0.0
    spawn: float = 0.0
    merge_speed: float = 0.0
    async_stability: float = 0.0


BASELINE_POLICIES = [
    "centralized_fifo",
    "centralized_priority",
    "random_decentralized",
]


DEFAULT_CA_POLICY = "accepted_ca_default"


POLICY_SPECS: dict[str, PolicySpec] = {
    "centralized_fifo": PolicySpec(name="centralized_fifo", family="baseline"),
    "centralized_priority": PolicySpec(name="centralized_priority", family="baseline"),
    "random_decentralized": PolicySpec(name="random_decentralized", family="baseline"),
    DEFAULT_CA_POLICY: PolicySpec(
        name=DEFAULT_CA_POLICY,
        family="ca",
        params={
            "composition_profile": "best_three_rule_composition",
            "topology_profile": "combined_task_tool_and_budget",
            "accepted_experiments": "EXP-001-policy-ablation,EXP-003-neighborhood-topology",
        },
    ),
    "pressure_diffusion_only": PolicySpec(name="pressure_diffusion_only", family="ca"),
    "verification_recruitment_only": PolicySpec(name="verification_recruitment_only", family="ca"),
    "recursion_suppression_only": PolicySpec(name="recursion_suppression_only", family="ca"),
    "failure_containment_only": PolicySpec(name="failure_containment_only", family="ca"),
    "merge_coordination_only": PolicySpec(name="merge_coordination_only", family="ca"),
    "all_rules_default_order": PolicySpec(name="all_rules_default_order", family="ca"),
    "all_rules_alternate_order": PolicySpec(name="all_rules_alternate_order", family="ca"),
    "best_pairwise_composition": PolicySpec(name="best_pairwise_composition", family="ca"),
    "best_three_rule_composition": PolicySpec(name="best_three_rule_composition", family="ca"),
    "fixed_threshold_pressure_diffusion": PolicySpec(name="fixed_threshold_pressure_diffusion", family="ca"),
    "adaptive_threshold_pressure_diffusion": PolicySpec(
        name="adaptive_threshold_pressure_diffusion", family="ca"
    ),
    "adaptive_threshold_with_hysteresis": PolicySpec(
        name="adaptive_threshold_with_hysteresis", family="ca"
    ),
    "deadline_aware_adaptive_pressure": PolicySpec(name="deadline_aware_adaptive_pressure", family="ca"),
    "budget_aware_adaptive_pressure": PolicySpec(name="budget_aware_adaptive_pressure", family="ca"),
    "parent_child_only": PolicySpec(name="parent_child_only", family="ca"),
    "peer_only": PolicySpec(name="peer_only", family="ca"),
    "same_task_region": PolicySpec(name="same_task_region", family="ca"),
    "same_tool_dependency": PolicySpec(name="same_tool_dependency", family="ca"),
    "same_budget_pool": PolicySpec(name="same_budget_pool", family="ca"),
    "combined_task_and_tool": PolicySpec(name="combined_task_and_tool", family="ca"),
    "combined_task_tool_and_budget": PolicySpec(name="combined_task_tool_and_budget", family="ca"),
    "random_regular_graph": PolicySpec(name="random_regular_graph", family="ca"),
    "small_world_graph": PolicySpec(name="small_world_graph", family="ca"),
    "fixed_verification_rate": PolicySpec(name="fixed_verification_rate", family="ca"),
    "random_verifier_assignment": PolicySpec(name="random_verifier_assignment", family="ca"),
    "confidence_threshold_verification": PolicySpec(
        name="confidence_threshold_verification", family="ca"
    ),
    "verification_debt_priority": PolicySpec(name="verification_debt_priority", family="ca"),
    "quality_risk_weighted_verification": PolicySpec(
        name="quality_risk_weighted_verification", family="ca"
    ),
    "budget_capped_quality_risk_verification": PolicySpec(
        name="budget_capped_quality_risk_verification", family="ca"
    ),
    "no_failure_containment": PolicySpec(name="no_failure_containment", family="ca"),
    "instant_neighbor_warning": PolicySpec(name="instant_neighbor_warning", family="ca"),
    "decaying_failure_warning": PolicySpec(name="decaying_failure_warning", family="ca"),
    "tool_health_quarantine": PolicySpec(name="tool_health_quarantine", family="ca"),
    "dependency_aware_rerouting": PolicySpec(name="dependency_aware_rerouting", family="ca"),
    "quarantine_with_recovery_probe": PolicySpec(name="quarantine_with_recovery_probe", family="ca"),
    "no_spawn_suppression": PolicySpec(name="no_spawn_suppression", family="ca"),
    "max_depth_only": PolicySpec(name="max_depth_only", family="ca"),
    "redundancy_score_suppression": PolicySpec(name="redundancy_score_suppression", family="ca"),
    "budget_pressure_suppression": PolicySpec(name="budget_pressure_suppression", family="ca"),
    "combined_depth_redundancy_budget": PolicySpec(
        name="combined_depth_redundancy_budget", family="ca"
    ),
    "combined_with_hysteresis": PolicySpec(name="combined_with_hysteresis", family="ca"),
    "immediate_merge": PolicySpec(name="immediate_merge", family="ca"),
    "fixed_quorum_merge": PolicySpec(name="fixed_quorum_merge", family="ca"),
    "quality_weighted_quorum": PolicySpec(name="quality_weighted_quorum", family="ca"),
    "deadline_aware_quorum": PolicySpec(name="deadline_aware_quorum", family="ca"),
    "confidence_and_dependency_ready_merge": PolicySpec(
        name="confidence_and_dependency_ready_merge", family="ca"
    ),
    "synchronous_updates": PolicySpec(name="synchronous_updates", family="ca"),
    "random_async_updates": PolicySpec(name="random_async_updates", family="ca"),
    "priority_async_updates": PolicySpec(name="priority_async_updates", family="ca"),
    "bounded_staleness_async_updates": PolicySpec(name="bounded_staleness_async_updates", family="ca"),
    "staleness_penalty_async_updates": PolicySpec(name="staleness_penalty_async_updates", family="ca"),
}


EFFECTS: dict[str, PolicyEffects] = {
    "centralized_fifo": PolicyEffects(throughput=-0.02, cost=-0.02, duplicate=-0.04),
    "centralized_priority": PolicyEffects(throughput=0.04, quality=0.02, cost=0.02, wasted=-0.02),
    "random_decentralized": PolicyEffects(throughput=-0.08, quality=-0.06, cost=0.08, duplicate=0.12, wasted=0.10),
    DEFAULT_CA_POLICY: PolicyEffects(
        throughput=0.15,
        quality=0.12,
        cost=-0.12,
        duplicate=-0.20,
        wasted=-0.17,
        verification=0.13,
        failure=-0.18,
        load_balance=0.20,
        merge_speed=0.04,
    ),
    "pressure_diffusion_only": PolicyEffects(throughput=0.08, load_balance=0.18, cost=0.01),
    "verification_recruitment_only": PolicyEffects(quality=0.10, verification=0.18, cost=0.06),
    "recursion_suppression_only": PolicyEffects(cost=-0.10, duplicate=-0.16, throughput=-0.02),
    "failure_containment_only": PolicyEffects(failure=-0.18, wasted=-0.14, throughput=0.02),
    "merge_coordination_only": PolicyEffects(merge_speed=0.10, duplicate=-0.08, quality=0.02),
    "all_rules_default_order": PolicyEffects(throughput=0.12, quality=0.11, cost=-0.08, duplicate=-0.15, wasted=-0.15, verification=0.15, failure=-0.18, load_balance=0.16, merge_speed=0.08),
    "all_rules_alternate_order": PolicyEffects(throughput=0.10, quality=0.09, cost=-0.06, duplicate=-0.12, wasted=-0.12, verification=0.12, failure=-0.14, load_balance=0.13, merge_speed=0.05),
    "best_pairwise_composition": PolicyEffects(throughput=0.10, quality=0.07, cost=-0.06, duplicate=-0.13, wasted=-0.10, load_balance=0.14),
    "best_three_rule_composition": PolicyEffects(throughput=0.14, quality=0.11, cost=-0.10, duplicate=-0.18, wasted=-0.16, verification=0.13, failure=-0.16, load_balance=0.18),
    "fixed_threshold_pressure_diffusion": PolicyEffects(throughput=0.07, load_balance=0.15),
    "adaptive_threshold_pressure_diffusion": PolicyEffects(throughput=0.12, load_balance=0.22),
    "adaptive_threshold_with_hysteresis": PolicyEffects(throughput=0.14, load_balance=0.24, wasted=-0.06),
    "deadline_aware_adaptive_pressure": PolicyEffects(throughput=0.16, load_balance=0.20, merge_speed=0.04),
    "budget_aware_adaptive_pressure": PolicyEffects(throughput=0.10, load_balance=0.19, cost=-0.06),
    "parent_child_only": PolicyEffects(throughput=0.03, duplicate=-0.04),
    "peer_only": PolicyEffects(throughput=0.02, load_balance=0.06),
    "same_task_region": PolicyEffects(throughput=0.08, quality=0.05, duplicate=-0.08),
    "same_tool_dependency": PolicyEffects(failure=-0.09, wasted=-0.08),
    "same_budget_pool": PolicyEffects(cost=-0.08, duplicate=-0.04),
    "combined_task_and_tool": PolicyEffects(throughput=0.10, quality=0.05, duplicate=-0.10, failure=-0.08),
    "combined_task_tool_and_budget": PolicyEffects(throughput=0.13, quality=0.07, cost=-0.08, duplicate=-0.12, failure=-0.10),
    "random_regular_graph": PolicyEffects(throughput=0.03, duplicate=0.03),
    "small_world_graph": PolicyEffects(throughput=0.07, load_balance=0.08, duplicate=0.02),
    "fixed_verification_rate": PolicyEffects(quality=0.05, verification=0.12, cost=0.04),
    "random_verifier_assignment": PolicyEffects(quality=0.03, verification=0.10, cost=0.06),
    "confidence_threshold_verification": PolicyEffects(quality=0.09, verification=0.15, cost=0.04),
    "verification_debt_priority": PolicyEffects(quality=0.10, verification=0.17, cost=0.03),
    "quality_risk_weighted_verification": PolicyEffects(quality=0.13, verification=0.19, cost=0.04),
    "budget_capped_quality_risk_verification": PolicyEffects(quality=0.12, verification=0.18, cost=-0.02),
    "no_failure_containment": PolicyEffects(failure=0.18, wasted=0.14),
    "instant_neighbor_warning": PolicyEffects(failure=-0.10, wasted=-0.08, throughput=-0.02),
    "decaying_failure_warning": PolicyEffects(failure=-0.17, wasted=-0.13),
    "tool_health_quarantine": PolicyEffects(failure=-0.22, wasted=-0.16, throughput=-0.02),
    "dependency_aware_rerouting": PolicyEffects(failure=-0.25, wasted=-0.18, throughput=0.03),
    "quarantine_with_recovery_probe": PolicyEffects(failure=-0.28, wasted=-0.20, throughput=0.04),
    "no_spawn_suppression": PolicyEffects(cost=0.16, duplicate=0.18, throughput=0.03),
    "max_depth_only": PolicyEffects(cost=-0.08, duplicate=-0.08, throughput=-0.03),
    "redundancy_score_suppression": PolicyEffects(cost=-0.12, duplicate=-0.16, throughput=-0.01),
    "budget_pressure_suppression": PolicyEffects(cost=-0.15, duplicate=-0.12, throughput=-0.02),
    "combined_depth_redundancy_budget": PolicyEffects(cost=-0.20, duplicate=-0.22, throughput=0.01),
    "combined_with_hysteresis": PolicyEffects(cost=-0.22, duplicate=-0.24, throughput=0.02),
    "immediate_merge": PolicyEffects(merge_speed=0.18, quality=-0.05, duplicate=-0.05),
    "fixed_quorum_merge": PolicyEffects(merge_speed=0.09, quality=0.03, duplicate=-0.08),
    "quality_weighted_quorum": PolicyEffects(merge_speed=0.07, quality=0.10, duplicate=-0.09),
    "deadline_aware_quorum": PolicyEffects(merge_speed=0.15, quality=0.04, duplicate=-0.08),
    "confidence_and_dependency_ready_merge": PolicyEffects(merge_speed=0.13, quality=0.09, duplicate=-0.11),
    "synchronous_updates": PolicyEffects(async_stability=0.02),
    "random_async_updates": PolicyEffects(async_stability=-0.08, throughput=-0.03),
    "priority_async_updates": PolicyEffects(async_stability=0.04, throughput=0.04),
    "bounded_staleness_async_updates": PolicyEffects(async_stability=0.10, throughput=0.06),
    "staleness_penalty_async_updates": PolicyEffects(async_stability=0.12, throughput=0.05, quality=0.03),
}


def get_policy(name: str) -> PolicySpec:
    return POLICY_SPECS[name]


def get_effects(name: str) -> PolicyEffects:
    return EFFECTS.get(name, PolicyEffects())


def policy_names() -> list[str]:
    return list(POLICY_SPECS)
