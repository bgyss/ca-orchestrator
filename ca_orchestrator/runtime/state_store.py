"""Simple durable-enough state store abstraction for local runtime tests."""

from __future__ import annotations

from ca_orchestrator.model import AgentNode


class MemoryStateStore:
    def __init__(self) -> None:
        self._nodes: dict[str, AgentNode] = {}

    def save_node(self, node: AgentNode) -> None:
        self._nodes[node.id] = node.model_copy(deep=True)

    def get_node(self, node_id: str) -> AgentNode | None:
        node = self._nodes.get(node_id)
        return node.model_copy(deep=True) if node else None

    def list_nodes(self) -> list[AgentNode]:
        return [node.model_copy(deep=True) for node in self._nodes.values()]
