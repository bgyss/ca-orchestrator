import pytest

from ca_orchestrator.model import AgentNode, AgentStatus, SignalKind


def test_valid_transition_records_history() -> None:
    node = AgentNode(id="a", role="worker")
    node.transition(AgentStatus.RUNNING, tick=1)
    assert node.state == AgentStatus.RUNNING
    assert node.history[-1].tick == 1


def test_invalid_transition_rejected() -> None:
    node = AgentNode(id="a", role="worker", state=AgentStatus.COMPLETE)
    with pytest.raises(ValueError):
        node.transition(AgentStatus.RUNNING, tick=2)


def test_node_emits_signal() -> None:
    node = AgentNode(id="a", role="worker")
    signal = node.emit(SignalKind.PRESSURE, target="b", strength=0.8)
    assert signal in node.outbox
    assert signal.target == "b"
