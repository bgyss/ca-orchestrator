"""Mock worker that executes local task events."""

from __future__ import annotations

from ca_orchestrator.model import AgentStatus
from ca_orchestrator.runtime.event_bus import Event, InMemoryEventBus
from ca_orchestrator.runtime.state_store import MemoryStateStore


class AgentWorker:
    def __init__(self, bus: InMemoryEventBus, store: MemoryStateStore) -> None:
        self.bus = bus
        self.store = store

    def step(self) -> int:
        handled = 0
        for event in self.bus.poll("task", limit=25):
            node_id = str(event.payload["node_id"])
            node = self.store.get_node(node_id)
            if node is None:
                continue
            if node.state == AgentStatus.IDLE:
                node.transition(AgentStatus.RUNNING, int(event.payload.get("tick", 0)))
            node.local_metrics.progress = min(1.0, node.local_metrics.progress + 0.25)
            if node.local_metrics.progress >= 1.0:
                node.transition(AgentStatus.COMPLETE, int(event.payload.get("tick", 0)))
            self.store.save_node(node)
            self.bus.publish(
                Event(topic="state", payload={"node_id": node.id, "state": node.state.value})
            )
            handled += 1
        return handled
