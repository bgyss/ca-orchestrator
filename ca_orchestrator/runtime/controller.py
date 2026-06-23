"""Controller for the mock local runtime."""

from __future__ import annotations

from ca_orchestrator.model import AgentNode, AgentStatus
from ca_orchestrator.runtime.event_bus import Event, InMemoryEventBus
from ca_orchestrator.runtime.state_store import MemoryStateStore


class RuntimeController:
    def __init__(self, bus: InMemoryEventBus, store: MemoryStateStore) -> None:
        self.bus = bus
        self.store = store

    def submit(self, nodes: list[AgentNode]) -> None:
        for node in nodes:
            self.store.save_node(node)
            if node.state in {AgentStatus.IDLE, AgentStatus.RUNNING}:
                self.bus.publish(Event(topic="task", payload={"node_id": node.id, "tick": 0}))

    def status(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for node in self.store.list_nodes():
            counts[node.state.value] = counts.get(node.state.value, 0) + 1
        return counts
