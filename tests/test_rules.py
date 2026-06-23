from random import Random

from ca_orchestrator.model import (
    AgentNode,
    AgentStatus,
    GlobalConstraints,
    NodeMetrics,
    Signal,
    SignalKind,
)
from ca_orchestrator.rules import (
    failure_containment_rule,
    merge_coordination_rule,
    pressure_diffusion_rule,
    recursion_suppression_rule,
    verification_recruitment_rule,
)


def test_pressure_diffusion_accepts_work() -> None:
    node = AgentNode(
        id="idle",
        role="helper",
        inbox=[Signal(kind=SignalKind.PRESSURE, source="busy", strength=1.0)],
    )
    result = pressure_diffusion_rule(node, [], GlobalConstraints(), Random(1), 1)
    assert result.node.state == AgentStatus.RUNNING
    assert result.node.local_metrics.queue_depth == 1


def test_verification_recruitment_switches_to_verifying() -> None:
    node = AgentNode(
        id="v",
        role="helper",
        inbox=[Signal(kind=SignalKind.VERIFY, source="low_conf", strength=1.0)],
    )
    result = verification_recruitment_rule(node, [], GlobalConstraints(), Random(1), 1)
    assert result.node.state == AgentStatus.VERIFYING


def test_recursion_suppression_terminates_idle_deep_branch() -> None:
    node = AgentNode(
        id="deep",
        role="branch",
        local_metrics=NodeMetrics(branch_depth=9, redundancy_score=0.9),
    )
    result = recursion_suppression_rule(
        node,
        [],
        GlobalConstraints(max_branch_depth=4),
        Random(1),
        1,
    )
    assert result.node.state == AgentStatus.TERMINATED


def test_failure_containment_blocks_on_failure_signal() -> None:
    node = AgentNode(
        id="dep",
        role="worker",
        state=AgentStatus.RUNNING,
        inbox=[Signal(kind=SignalKind.FAILURE, source="tool", strength=1.0)],
    )
    result = failure_containment_rule(node, [], GlobalConstraints(), Random(1), 1)
    assert result.node.state == AgentStatus.BLOCKED


def test_merge_coordination_starts_merge() -> None:
    node = AgentNode(
        id="merge",
        role="coordinator",
        inbox=[
            Signal(kind=SignalKind.READY_TO_MERGE, source="a", strength=0.8),
            Signal(kind=SignalKind.READY_TO_MERGE, source="b", strength=0.9),
        ],
    )
    result = merge_coordination_rule(node, [], GlobalConstraints(), Random(1), 1)
    assert result.node.state == AgentStatus.MERGING
