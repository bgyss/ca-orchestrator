from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    BLOCKED = "blocked"
    VERIFYING = "verifying"
    MERGING = "merging"
    FAILED = "failed"
    COMPLETE = "complete"
    TERMINATED = "terminated"


class WorkloadName(str, Enum):
    RESEARCH_TREE = "research_tree"
    SOFTWARE_BUILD_SWARM = "software_build_swarm"
    INCIDENT_RESPONSE = "incident_response"


class BenchmarkSize(str, Enum):
    SMOKE = "smoke"
    FINAL = "final"


class AgentNode(BaseModel):
    id: str
    role: str
    state: AgentStatus = AgentStatus.IDLE
    neighbors: list[str] = Field(default_factory=list)
    load: float = 0.0
    queue_depth: int = 0
    confidence: float = 0.5
    quality_score: float = 0.5
    cost_spent: float = 0.0
    cost_rate: float = 1.0
    deadline_pressure: float = 0.0
    memory_pressure: float = 0.0
    tool_health: float = 1.0
    retry_count: int = 0
    blocked_dependencies: int = 0
    redundancy_score: float = 0.0
    verification_debt: float = 0.0
    branch_depth: int = 0
    history: list[AgentStatus] = Field(default_factory=list)

    def transition(self, next_state: AgentStatus) -> None:
        allowed = {
            AgentStatus.IDLE: {AgentStatus.RUNNING, AgentStatus.VERIFYING, AgentStatus.TERMINATED},
            AgentStatus.RUNNING: {
                AgentStatus.BLOCKED,
                AgentStatus.VERIFYING,
                AgentStatus.MERGING,
                AgentStatus.COMPLETE,
                AgentStatus.FAILED,
            },
            AgentStatus.BLOCKED: {AgentStatus.RUNNING, AgentStatus.FAILED, AgentStatus.TERMINATED},
            AgentStatus.VERIFYING: {AgentStatus.RUNNING, AgentStatus.COMPLETE, AgentStatus.FAILED},
            AgentStatus.MERGING: {AgentStatus.COMPLETE, AgentStatus.RUNNING, AgentStatus.FAILED},
            AgentStatus.FAILED: {AgentStatus.RUNNING, AgentStatus.TERMINATED},
            AgentStatus.COMPLETE: {AgentStatus.TERMINATED},
            AgentStatus.TERMINATED: set(),
        }
        if next_state not in allowed[self.state] and next_state != self.state:
            raise ValueError(f"invalid transition {self.state.value} -> {next_state.value}")
        self.history.append(self.state)
        self.state = next_state


class WorkloadSpec(BaseModel):
    name: WorkloadName
    base_complexity: float
    quality_threshold: float
    deadline_pressure: float
    budget_pressure: float
    failure_risk: float
    duplication_risk: float
    verification_need: float


class PolicySpec(BaseModel):
    name: str
    family: str
    params: dict[str, float | str | int | bool] = Field(default_factory=dict)


class RunConfig(BaseModel):
    workloads: list[str]
    policies: list[str]
    seeds: list[int]
    nodes: int
    ticks: int
    size: BenchmarkSize
    rule_parameters: dict[str, dict[str, float | str | int | bool]]
    metric_definitions: dict[str, str]
    git_commit: str | None = None


class RunMetric(BaseModel):
    workload: str
    policy: str
    seed: int
    completion_rate: float
    mean_completion_time: float
    p95_completion_time: float
    cost_spent: float
    cost_per_completed_task: float
    wasted_work: float
    duplicate_effort: float
    verification_coverage: float
    failure_containment_time: float
    queue_depth_mean: float
    queue_depth_p95: float
    load_imbalance_mean: float
    spawned_agents: float
    terminated_agents: float
    quality_score: float
    quality_adjusted_completion_rate: float
    false_completion_rate: float
    run_to_run_variance: float = 0.0


MetricDirection = Literal["higher", "lower"]
