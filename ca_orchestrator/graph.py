"""Graph construction helpers."""

from __future__ import annotations

import networkx as nx

from ca_orchestrator.model import AgentNode, NeighborhoodKind


def build_agent_graph(nodes: list[AgentNode]) -> nx.Graph:
    graph = nx.Graph()
    for node in nodes:
        graph.add_node(node.id, node=node)
    for node in nodes:
        for neighbor in node.neighbors:
            if neighbor in graph:
                graph.add_edge(node.id, neighbor, kind=NeighborhoodKind.PEER.value)
    return graph


def attach_bidirectional(nodes: list[AgentNode], left: str, right: str) -> None:
    lookup = {node.id: node for node in nodes}
    lookup[left].neighbors.append(right)
    lookup[right].neighbors.append(left)
    lookup[left].neighbors = list(dict.fromkeys(lookup[left].neighbors))
    lookup[right].neighbors = list(dict.fromkeys(lookup[right].neighbors))
