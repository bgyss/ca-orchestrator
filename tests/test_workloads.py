from ca_orchestrator.workloads import WORKLOADS


def test_all_workloads_build_requested_node_count() -> None:
    for name, factory in WORKLOADS.items():
        workload = factory(14, 1)
        assert workload.name == name
        assert len(workload.nodes) == 14
        assert all(node.neighbors for node in workload.nodes[1:6])
