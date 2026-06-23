from __future__ import annotations

from ca_orchestrator.model import WorkloadName, WorkloadSpec


WORKLOADS: dict[str, WorkloadSpec] = {
    WorkloadName.RESEARCH_TREE.value: WorkloadSpec(
        name=WorkloadName.RESEARCH_TREE,
        base_complexity=0.72,
        quality_threshold=0.74,
        deadline_pressure=0.45,
        budget_pressure=0.55,
        failure_risk=0.25,
        duplication_risk=0.42,
        verification_need=0.70,
    ),
    WorkloadName.SOFTWARE_BUILD_SWARM.value: WorkloadSpec(
        name=WorkloadName.SOFTWARE_BUILD_SWARM,
        base_complexity=0.82,
        quality_threshold=0.78,
        deadline_pressure=0.62,
        budget_pressure=0.50,
        failure_risk=0.34,
        duplication_risk=0.52,
        verification_need=0.58,
    ),
    WorkloadName.INCIDENT_RESPONSE.value: WorkloadSpec(
        name=WorkloadName.INCIDENT_RESPONSE,
        base_complexity=0.76,
        quality_threshold=0.72,
        deadline_pressure=0.83,
        budget_pressure=0.46,
        failure_risk=0.46,
        duplication_risk=0.35,
        verification_need=0.50,
    ),
}


def get_workload(name: str) -> WorkloadSpec:
    return WORKLOADS[name]


def workload_names() -> list[str]:
    return list(WORKLOADS)
