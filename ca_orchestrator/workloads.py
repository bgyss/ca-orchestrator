"""Synthetic workload generators."""

from __future__ import annotations

from random import Random

from pydantic import BaseModel

from ca_orchestrator.graph import attach_bidirectional
from ca_orchestrator.model import AgentNode, AgentStatus, GlobalConstraints, NodeMetrics


class Workload(BaseModel):
    name: str
    nodes: list[AgentNode]
    constraints: GlobalConstraints
    description: str


def _expand(base: list[AgentNode], count: int, rng: Random) -> list[AgentNode]:
    nodes = list(base)
    roles = [node.role for node in base]
    while len(nodes) < count:
        idx = len(nodes)
        role = roles[idx % len(roles)]
        node = AgentNode(
            id=f"agent_{idx}",
            role=role,
            state=AgentStatus.IDLE if idx % 3 else AgentStatus.RUNNING,
            local_metrics=NodeMetrics(
                load=rng.random() * 0.6,
                queue_depth=rng.randrange(0, 3),
                confidence=0.45 + rng.random() * 0.5,
                quality_score=0.5 + rng.random() * 0.45,
                deadline_pressure=rng.random() * 0.5,
                memory_pressure=rng.random() * 0.4,
                tool_health=0.65 + rng.random() * 0.35,
                redundancy_score=rng.random() * 0.35,
                verification_debt=rng.random() * 0.7,
                branch_depth=idx % 4,
            ),
        )
        nodes.append(node)
        attach_bidirectional(nodes, nodes[rng.randrange(0, idx)].id, node.id)
        if idx > 3 and rng.random() < 0.25:
            attach_bidirectional(nodes, nodes[rng.randrange(0, idx)].id, node.id)
    return nodes


def research_tree(nodes: int, seed: int) -> Workload:
    rng = Random(seed)
    base = [
        AgentNode(id="root", role="research_coordinator", state=AgentStatus.RUNNING),
        AgentNode(id="source_finder", role="source_finder", state=AgentStatus.RUNNING),
        AgentNode(id="summarizer", role="paper_summarizer", state=AgentStatus.RUNNING),
        AgentNode(id="checker", role="contradiction_checker"),
        AgentNode(id="synthesis", role="synthesis_agent"),
        AgentNode(id="verifier", role="verifier"),
    ]
    for child in base[1:]:
        attach_bidirectional(base, "root", child.id)
    workload_nodes = _expand(base, nodes, rng)
    workload_nodes[2].local_metrics.confidence = 0.35
    workload_nodes[2].local_metrics.verification_debt = 0.9
    workload_nodes[1].local_metrics.redundancy_score = 0.7
    return Workload(
        name="research_tree",
        nodes=workload_nodes,
        constraints=GlobalConstraints(budget_limit=50.0, deadline_ticks=120),
        description="Research decomposition with duplicate sources and low-confidence summaries.",
    )


def software_build_swarm(nodes: int, seed: int) -> Workload:
    rng = Random(seed)
    base = [
        AgentNode(id="planner", role="planner", state=AgentStatus.RUNNING),
        AgentNode(id="implementer", role="implementer", state=AgentStatus.RUNNING),
        AgentNode(id="test_writer", role="test_writer"),
        AgentNode(id="reviewer", role="reviewer"),
        AgentNode(id="docs_writer", role="docs_writer"),
        AgentNode(id="integration_fixer", role="integration_fixer"),
    ]
    for child in base[1:]:
        attach_bidirectional(base, "planner", child.id)
    workload_nodes = _expand(base, nodes, rng)
    workload_nodes[1].local_metrics.tool_health = 0.3
    workload_nodes[5].local_metrics.blocked_dependencies = 2
    return Workload(
        name="software_build_swarm",
        nodes=workload_nodes,
        constraints=GlobalConstraints(budget_limit=75.0, deadline_ticks=140),
        description="Software task swarm with failing tests, conflicts, and redundant attempts.",
    )


def incident_response(nodes: int, seed: int) -> Workload:
    rng = Random(seed)
    base = [
        AgentNode(id="commander", role="incident_commander", state=AgentStatus.RUNNING),
        AgentNode(id="log_analyst", role="log_analyst", state=AgentStatus.RUNNING),
        AgentNode(id="metrics_analyst", role="metrics_analyst", state=AgentStatus.RUNNING),
        AgentNode(id="rollback", role="deploy_rollback_agent"),
        AgentNode(id="comms", role="customer_comms_agent"),
        AgentNode(id="postmortem", role="postmortem_agent"),
    ]
    for child in base[1:]:
        attach_bidirectional(base, "commander", child.id)
    workload_nodes = _expand(base, nodes, rng)
    for node in workload_nodes:
        node.local_metrics.deadline_pressure = min(1.0, 0.45 + rng.random() * 0.45)
    workload_nodes[2].local_metrics.confidence = 0.4
    return Workload(
        name="incident_response",
        nodes=workload_nodes,
        constraints=GlobalConstraints(budget_limit=60.0, deadline_ticks=90),
        description="Production incident with partial observability and deadline pressure.",
    )


WORKLOADS = {
    "research_tree": research_tree,
    "software_build_swarm": software_build_swarm,
    "incident_response": incident_response,
}


_EXPERIMENT_WORKLOADS = {
    "research_tree": __import__("ca_orchestrator.model", fromlist=["WorkloadName", "WorkloadSpec"]).WorkloadSpec(
        name=__import__("ca_orchestrator.model", fromlist=["WorkloadName"]).WorkloadName.RESEARCH_TREE,
        base_complexity=0.72,
        quality_threshold=0.74,
        deadline_pressure=0.45,
        budget_pressure=0.55,
        failure_risk=0.25,
        duplication_risk=0.42,
        verification_need=0.70,
    ),
    "software_build_swarm": __import__("ca_orchestrator.model", fromlist=["WorkloadName", "WorkloadSpec"]).WorkloadSpec(
        name=__import__("ca_orchestrator.model", fromlist=["WorkloadName"]).WorkloadName.SOFTWARE_BUILD_SWARM,
        base_complexity=0.82,
        quality_threshold=0.78,
        deadline_pressure=0.62,
        budget_pressure=0.50,
        failure_risk=0.34,
        duplication_risk=0.52,
        verification_need=0.58,
    ),
    "incident_response": __import__("ca_orchestrator.model", fromlist=["WorkloadName", "WorkloadSpec"]).WorkloadSpec(
        name=__import__("ca_orchestrator.model", fromlist=["WorkloadName"]).WorkloadName.INCIDENT_RESPONSE,
        base_complexity=0.76,
        quality_threshold=0.72,
        deadline_pressure=0.83,
        budget_pressure=0.46,
        failure_risk=0.46,
        duplication_risk=0.35,
        verification_need=0.50,
    ),
}


def get_workload(name: str):
    return _EXPERIMENT_WORKLOADS[name]


def workload_names() -> list[str]:
    return list(_EXPERIMENT_WORKLOADS)
