"""Core state models for graph-based agent orchestration."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AgentStatus(StrEnum):
    IDLE = "idle"
    RUNNING = "running"
    BLOCKED = "blocked"
    VERIFYING = "verifying"
    MERGING = "merging"
    FAILED = "failed"
    COMPLETE = "complete"
    TERMINATED = "terminated"


class SignalKind(StrEnum):
    PRESSURE = "pressure"
    DELEGATE = "delegate"
    VERIFY = "verify"
    FAILURE = "failure"
    READY_TO_MERGE = "ready_to_merge"
    SUPPRESS = "suppress"
    QUALITY = "quality"


class NeighborhoodKind(StrEnum):
    PARENT_CHILD = "parent_child"
    PEER = "peer"
    SAME_TASK_REGION = "same_task_region"
    SAME_TOOL_DEPENDENCY = "same_tool_dependency"
    SAME_COST_BUDGET = "same_cost_budget"
    SAME_DEADLINE = "same_deadline"


VALID_TRANSITIONS: dict[AgentStatus, set[AgentStatus]] = {
    AgentStatus.IDLE: {
        AgentStatus.RUNNING,
        AgentStatus.VERIFYING,
        AgentStatus.MERGING,
        AgentStatus.TERMINATED,
    },
    AgentStatus.RUNNING: {
        AgentStatus.IDLE,
        AgentStatus.BLOCKED,
        AgentStatus.VERIFYING,
        AgentStatus.MERGING,
        AgentStatus.FAILED,
        AgentStatus.COMPLETE,
        AgentStatus.TERMINATED,
    },
    AgentStatus.BLOCKED: {
        AgentStatus.IDLE,
        AgentStatus.RUNNING,
        AgentStatus.FAILED,
        AgentStatus.TERMINATED,
    },
    AgentStatus.VERIFYING: {
        AgentStatus.IDLE,
        AgentStatus.RUNNING,
        AgentStatus.MERGING,
        AgentStatus.FAILED,
        AgentStatus.COMPLETE,
    },
    AgentStatus.MERGING: {
        AgentStatus.IDLE,
        AgentStatus.RUNNING,
        AgentStatus.FAILED,
        AgentStatus.COMPLETE,
    },
    AgentStatus.FAILED: {
        AgentStatus.IDLE,
        AgentStatus.RUNNING,
        AgentStatus.TERMINATED,
    },
    AgentStatus.COMPLETE: {AgentStatus.TERMINATED},
    AgentStatus.TERMINATED: set(),
}


class Signal(BaseModel):
    kind: SignalKind
    source: str
    target: str | None = None
    strength: float = Field(default=1.0, ge=0.0)
    ttl: int = Field(default=1, ge=0)
    payload: dict[str, Any] = Field(default_factory=dict)


class NodeMetrics(BaseModel):
    load: float = Field(default=0.0, ge=0.0)
    queue_depth: int = Field(default=0, ge=0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    quality_score: float = Field(default=1.0, ge=0.0, le=1.0)
    cost_spent: float = Field(default=0.0, ge=0.0)
    cost_rate: float = Field(default=0.01, ge=0.0)
    deadline_pressure: float = Field(default=0.0, ge=0.0, le=1.0)
    memory_pressure: float = Field(default=0.0, ge=0.0, le=1.0)
    tool_health: float = Field(default=1.0, ge=0.0, le=1.0)
    retry_count: int = Field(default=0, ge=0)
    blocked_dependencies: int = Field(default=0, ge=0)
    redundancy_score: float = Field(default=0.0, ge=0.0, le=1.0)
    verification_debt: float = Field(default=0.0, ge=0.0)
    branch_depth: int = Field(default=0, ge=0)
    progress: float = Field(default=0.0, ge=0.0, le=1.0)


class StateSnapshot(BaseModel):
    tick: int
    status: AgentStatus
    metrics: NodeMetrics


class AgentNode(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    id: str
    role: str
    state: AgentStatus = AgentStatus.IDLE
    neighbors: list[str] = Field(default_factory=list)
    local_metrics: NodeMetrics = Field(default_factory=NodeMetrics)
    inbox: list[Signal] = Field(default_factory=list)
    outbox: list[Signal] = Field(default_factory=list)
    policy: str = "composed"
    history: list[StateSnapshot] = Field(default_factory=list)

    @field_validator("neighbors")
    @classmethod
    def unique_neighbors(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(value))

    def transition(self, next_state: AgentStatus, tick: int) -> None:
        if next_state != self.state and next_state not in VALID_TRANSITIONS[self.state]:
            raise ValueError(f"invalid transition for {self.id}: {self.state} -> {next_state}")
        self.state = next_state
        self.history.append(StateSnapshot(tick=tick, status=self.state, metrics=self.local_metrics))

    def emit(
        self,
        kind: SignalKind,
        *,
        target: str | None = None,
        strength: float = 1.0,
        ttl: int = 1,
        payload: dict[str, Any] | None = None,
    ) -> Signal:
        signal = Signal(
            kind=kind,
            source=self.id,
            target=target,
            strength=strength,
            ttl=ttl,
            payload=payload or {},
        )
        self.outbox.append(signal)
        return signal


class GlobalConstraints(BaseModel):
    budget_limit: float = Field(default=100.0, gt=0.0)
    deadline_ticks: int = Field(default=100, gt=0)
    max_branch_depth: int = Field(default=4, ge=1)
    max_retries: int = Field(default=3, ge=0)


class RuleResult(BaseModel):
    node: AgentNode
    metrics: dict[str, float] = Field(default_factory=dict)


class WorkloadName(StrEnum):
    RESEARCH_TREE = "research_tree"
    SOFTWARE_BUILD_SWARM = "software_build_swarm"
    INCIDENT_RESPONSE = "incident_response"


class BenchmarkSize(StrEnum):
    SMOKE = "smoke"
    FINAL = "final"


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
