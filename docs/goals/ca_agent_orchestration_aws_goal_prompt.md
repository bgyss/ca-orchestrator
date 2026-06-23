# Codex Goal Prompt: CA-Inspired Orchestration for Cloud Agent Organizations on AWS

## Objective

Build a research-backed prototype of a **cellular-automata-inspired orchestration layer for agent organizations**, suitable for local simulation first and later deployment on AWS.

The system should explore whether distributed agent teams can be coordinated using **local state-transition rules** over a graph of agent nodes, rather than relying entirely on a centralized planner or scheduler.

The end result should be:

1. A concise research brief.
2. A local simulation engine.
3. A minimal agent orchestration runtime.
4. A test workload suite.
5. Observability and evaluation metrics.
6. An AWS deployment path using infrastructure-as-code.
7. Documentation explaining what was learned and what should be built next.

## Background

Cellular automata have been studied as models of distributed computation, where local rules over local neighborhoods generate global behavior. There is also prior work applying cellular automata to cloud job scheduling, such as CA-JS, an online cost-based job scheduling method for cloud environments.

Recent work has also examined cellular automata as decentralized network topologies, arguing that CA-like models may help with load balancing, fault tolerance, scalability, and information propagation in distributed systems.

This project should not attempt to replace Kubernetes, Ray, or AWS schedulers. Instead, it should build a higher-level **agent coordination layer** where CA-like local rules govern agent behaviors such as:

- spawning helper agents;
- delegating work;
- pausing or throttling;
- requesting verification;
- merging partial results;
- escalating failures;
- checkpointing progress;
- terminating redundant branches.

The prototype should treat cloud resources as the substrate and focus on **agent organization dynamics**.

## Reference Links

Use these sources in the research phase and expand them with additional primary sources:

- Ray actors are stateful workers/services whose methods can mutate worker state: <https://docs.ray.io/en/latest/ray-core/actors.html>
- AWS CDK defines cloud infrastructure in code and provisions through CloudFormation: <https://docs.aws.amazon.com/cdk/>
- Amazon EKS is AWS's managed Kubernetes service: <https://docs.aws.amazon.com/eks/>
- Kubernetes Scheduling Framework is a pluggable architecture for scheduler plugins: <https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/>
- Kubernetes kube-scheduler overview: <https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/>
- Ray paper: *Ray: A Distributed Framework for Emerging AI Applications*: <https://arxiv.org/abs/1712.05889>
- Cellular automata job scheduling example: *CA-JS: Cellular Automata Based Job Scheduling for Cloud Computing*: <https://link.springer.com/article/10.1007/s11277-019-06128-0>
- Cellular automata decentralized topology example: <https://arxiv.org/html/2407.05048v1>

## Working Hypothesis

A graph-based cellular automaton can coordinate multi-agent workloads by allowing each agent node to update its state based on:

- its own current state;
- neighboring agent states;
- local queue pressure;
- dependency status;
- confidence/quality signals;
- cost and budget pressure;
- tool health;
- deadline pressure;
- failure/retry signals.

This may produce useful emergent orchestration behavior such as:

- distributed load balancing;
- local failure recovery;
- automatic verifier recruitment;
- suppression of runaway recursion;
- adaptive work splitting;
- decentralized progress propagation;
- graceful degradation under cost or capacity pressure.

## Non-Goals

Do **not** build a full replacement for Kubernetes, Ray, Airflow, Temporal, or Slurm.

Do **not** build a production-grade scheduler.

Do **not** require real LLM API calls for the initial prototype. Simulated agents are acceptable and preferred for repeatable testing.

Do **not** depend on expensive AWS GPU infrastructure in the first version.

Do **not** optimize for UI polish. A CLI, logs, metrics, and optional lightweight dashboard are sufficient.

---

# Technical Direction

## Core Abstraction

Model the agent organization as a dynamic graph:

```python
AgentNode:
    id: str
    role: str
    state: AgentState
    neighbors: list[str]
    local_metrics: Metrics
    inbox: list[Signal]
    outbox: list[Signal]
    policy: LocalRulePolicy
```

Each node should update by applying a local rule:

```python
next_state = rule(
    self_state=current_state,
    neighbor_states=observed_neighbor_states,
    inbox=recent_signals,
    global_constraints=bounded_context,
)
```

The graph should support multiple neighborhood types:

```text
parent / child
peer
same-task-region
same-tool-dependency
same-data-shard
same-cost-budget
same-deadline
```

This is intentionally closer to a **graph cellular automaton** than a literal 2D grid.

---

# Required Implementation Phases

## Phase 1 — Research Brief

Create:

```text
docs/research_brief.md
```

The brief should summarize:

1. Cellular automata as distributed computation.
2. CA/cloud scheduling precedents.
3. CA/decentralized network topology work.
4. Related concepts:
   - amorphous computing;
   - swarm intelligence;
   - stigmergy;
   - multi-agent systems;
   - graph cellular automata;
   - asynchronous cellular automata;
   - distributed load balancing;
   - Ray actors;
   - Kubernetes scheduling concepts.
5. Why agent organizations are different from normal batch jobs.
6. Why a CA-inspired layer may be useful above existing cloud schedulers.

Include citations and links. Prioritize primary papers and official docs.

Acceptance criteria:

- `docs/research_brief.md` exists.
- It includes at least 10 sources.
- It distinguishes clearly between:
  - literal CA;
  - graph CA;
  - swarm systems;
  - cloud schedulers;
  - agent orchestration.
- It identifies at least 5 research questions the prototype can test.

---

## Phase 2 — Local Simulator

Create a Python package:

```text
ca_orchestrator/
    __init__.py
    model.py
    rules.py
    simulator.py
    workloads.py
    metrics.py
    visualization.py
tests/
```

Use Python 3.11+.

The simulator should support:

- graph of agent nodes;
- discrete simulation ticks;
- synchronous and asynchronous update modes;
- configurable local rules;
- seeded deterministic runs;
- workload injection;
- failure injection;
- budget/cost constraints;
- deadline constraints;
- task dependency graph;
- metrics export.

Suggested libraries:

```text
networkx
pydantic
numpy
pandas
typer
rich
pytest
```

Optional:

```text
matplotlib
plotly
fastapi
prometheus-client
```

Acceptance criteria:

- `pytest` passes.
- A local CLI can run a simulation.
- Runs are deterministic when a seed is supplied.
- Simulation outputs a JSON or CSV metrics file.
- At least three workloads are implemented.

Example CLI:

```zsh
uv run ca-orchestrator simulate \
  --workload research_tree \
  --rule pressure_diffusion \
  --nodes 64 \
  --ticks 500 \
  --seed 42 \
  --out runs/research_tree_seed42.json
```

---

## Phase 3 — Agent State Model

Implement a state model with at least these fields:

```python
from enum import Enum

class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    BLOCKED = "blocked"
    VERIFYING = "verifying"
    MERGING = "merging"
    FAILED = "failed"
    COMPLETE = "complete"
    TERMINATED = "terminated"
```

Each node should track:

```python
load: float
queue_depth: int
confidence: float
quality_score: float
cost_spent: float
cost_rate: float
deadline_pressure: float
memory_pressure: float
tool_health: float
retry_count: int
blocked_dependencies: int
redundancy_score: float
verification_debt: float
```

Acceptance criteria:

- State transitions are explicit and testable.
- Invalid state transitions are rejected or logged.
- State history is retained for analysis.
- Each node can emit signals to neighbors.

---

## Phase 4 — Local Rule Policies

Implement at least five local rule policies.

### 1. Pressure Diffusion Rule

Purpose: move work away from overloaded nodes.

Behavior:

- overloaded nodes emit pressure;
- underloaded neighbors accept delegated work;
- pressure decays over graph distance;
- nodes avoid accepting work if deadline pressure or memory pressure is too high.

### 2. Verification Recruitment Rule

Purpose: recruit verifier agents when output confidence is low or verification debt is high.

Behavior:

- low-confidence result creates verifier demand;
- nearby idle or low-load nodes become verifier agents;
- verification results increase or decrease quality score;
- failed verification can trigger retry or escalation.

### 3. Recursion Suppression Rule

Purpose: prevent runaway agent spawning.

Behavior:

- each node tracks branch depth and redundancy score;
- local neighborhoods estimate duplicate effort;
- high redundancy suppresses additional spawning;
- budget pressure increases suppression.

### 4. Failure Containment Rule

Purpose: isolate repeated failures.

Behavior:

- repeated tool failures propagate local warning signals;
- nodes depending on unhealthy tools pause or reroute;
- failure signals decay after recovery;
- nodes exceeding retry limits terminate or escalate.

### 5. Merge Coordination Rule

Purpose: consolidate partial results.

Behavior:

- sibling agents working on related subtasks emit readiness signals;
- a merge agent is activated when enough partials are ready;
- duplicate or low-quality partials are discarded;
- merged result propagates upward.

Acceptance criteria:

- Each rule is isolated and unit-tested.
- Rules can be composed.
- Each rule has documented expected behavior.
- Each rule emits metrics.

---

## Phase 5 — Workload Suite

Implement synthetic workloads that approximate real agent organizations.

### Workload A: Research Tree

A root agent decomposes a research question into branches:

```text
research coordinator
  ├── source finder
  ├── paper summarizer
  ├── contradiction checker
  ├── synthesis agent
  └── verifier
```

Stressors:

- duplicate sources;
- low-confidence summaries;
- unavailable tools;
- token budget pressure.

### Workload B: Software Build Swarm

Agents collaborate on a software task:

```text
planner
  ├── implementer
  ├── test writer
  ├── reviewer
  ├── docs writer
  └── integration fixer
```

Stressors:

- failing tests;
- merge conflicts;
- redundant implementation attempts;
- slow tool calls.

### Workload C: Cloud Operations Incident

Agents respond to a simulated production incident:

```text
incident commander
  ├── log analyst
  ├── metrics analyst
  ├── deploy rollback agent
  ├── customer comms agent
  └── postmortem agent
```

Stressors:

- partial observability;
- false alarms;
- dependency failures;
- deadline pressure.

Acceptance criteria:

- Each workload can run locally.
- Each workload has baseline centralized behavior.
- Each workload has CA-inspired behavior.
- The simulation compares both approaches.

---

## Phase 6 — Baselines

Implement at least three baselines:

1. **Centralized FIFO scheduler**
2. **Centralized priority scheduler**
3. **Random decentralized policy**

Compare CA-inspired policies against these baselines.

Metrics should include:

```text
completion rate
mean time to completion
p95 time to completion
cost spent
wasted work
duplicate effort
verification coverage
failure containment speed
queue depth
load imbalance
number of spawned agents
number of terminated agents
quality score
```

Acceptance criteria:

- A benchmark command runs all baselines and CA policies.
- Results are written to `runs/`.
- A summary table is generated.
- At least one visualization is generated.

Example:

```zsh
uv run ca-orchestrator benchmark \
  --workload research_tree \
  --nodes 128 \
  --ticks 1000 \
  --seeds 10 \
  --out runs/benchmark_research_tree/
```

---

## Phase 7 — Minimal Runtime

After the simulator works, implement a minimal runtime that can execute real “agent-like” tasks.

Use fake/mock LLM calls by default. Real model calls should be optional.

Runtime components:

```text
controller
agent worker
state store
event bus
metrics exporter
```

Suggested local stack:

```text
FastAPI
Redis or Valkey
NATS or Redis Streams
PostgreSQL or SQLite
Prometheus metrics
```

Agent workers should:

- poll or subscribe for events;
- update local state;
- execute simple task functions;
- emit state updates;
- apply local rules;
- checkpoint progress.

Acceptance criteria:

- Runtime runs with Docker Compose or local processes.
- At least one workload executes end-to-end.
- The runtime can recover from killing a worker.
- Metrics remain available after recovery.
- No real LLM/API key is required.

---

## Phase 8 — AWS-Hostable Deployment

Create an AWS deployment path using AWS CDK.

AWS CDK is appropriate because it lets the project define cloud infrastructure with general-purpose programming languages and keep infrastructure, application code, and configuration together.

Target architecture:

```text
Amazon EKS
  ├── controller deployment
  ├── agent worker deployment
  ├── Redis/Valkey-compatible state/event layer
  ├── metrics stack
  └── optional Ray cluster
```

Use Amazon EKS as the Kubernetes substrate. EKS is a managed service for running Kubernetes on AWS without operating the Kubernetes control plane directly.

Optional Ray path:

- Use Ray for distributed stateful agent workers.
- Ray is a strong fit because actors are stateful workers/services whose methods can access and mutate worker state.

Deployment files:

```text
infra/
    cdk/
        app.py
        stacks/
            network_stack.py
            eks_stack.py
            app_stack.py
    k8s/
        namespace.yaml
        controller-deployment.yaml
        worker-deployment.yaml
        service.yaml
        configmap.yaml
        hpa.yaml
```

Acceptance criteria:

- CDK synth succeeds.
- Kubernetes manifests are generated or provided.
- README documents deployment steps.
- Local simulation remains runnable without AWS.
- AWS deployment can be disabled by default to avoid cost.

Suggested AWS deployment command:

```zsh
cd infra/cdk
uv run cdk synth
```

Do not deploy automatically unless explicitly requested.

---

## Phase 9 — Optional Kubernetes Scheduler Extension Study

Investigate whether any part of the CA-inspired policy belongs near Kubernetes scheduling.

Kubernetes Scheduling Framework provides plugin APIs for scheduler behavior while keeping the scheduler core lightweight.

Create:

```text
docs/k8s_scheduler_extension_study.md
```

Answer:

1. Which decisions belong in the agent orchestration layer?
2. Which decisions belong in Kubernetes scheduling?
3. Could a scheduler plugin consume CA-derived pressure signals?
4. Would this be useful, or would it overfit the infrastructure layer?
5. What would a proof-of-concept scheduler plugin look like?

Acceptance criteria:

- Clear recommendation.
- No scheduler plugin implementation required unless the study argues strongly for one.
- Include a minimal design sketch if useful.

---

# Repository Structure

Create this structure:

```text
.
├── README.md
├── pyproject.toml
├── docs/
│   ├── research_brief.md
│   ├── architecture.md
│   ├── evaluation_plan.md
│   ├── aws_deployment.md
│   └── k8s_scheduler_extension_study.md
├── ca_orchestrator/
│   ├── __init__.py
│   ├── model.py
│   ├── graph.py
│   ├── rules.py
│   ├── simulator.py
│   ├── workloads.py
│   ├── baselines.py
│   ├── metrics.py
│   ├── runtime/
│   │   ├── controller.py
│   │   ├── worker.py
│   │   ├── event_bus.py
│   │   └── state_store.py
│   └── cli.py
├── tests/
│   ├── test_model.py
│   ├── test_rules.py
│   ├── test_simulator.py
│   ├── test_workloads.py
│   └── test_metrics.py
├── examples/
│   ├── research_tree.yaml
│   ├── software_build_swarm.yaml
│   └── incident_response.yaml
├── runs/
│   └── .gitkeep
├── infra/
│   ├── cdk/
│   └── k8s/
└── Makefile
```

---

# Engineering Requirements

## Python

Use:

```text
Python 3.11+
uv
pytest
ruff
mypy
pydantic
typer
rich
networkx
numpy
pandas
```

## Code Quality

Requirements:

- type hints for public APIs;
- Pydantic models for config/state;
- unit tests for local rules;
- deterministic simulation support;
- no hardcoded AWS credentials;
- no required paid API keys;
- clear separation between simulation and runtime;
- benchmark results saved as machine-readable files.

## Commands

Implement these commands:

```zsh
uv run ca-orchestrator simulate --help
uv run ca-orchestrator benchmark --help
uv run ca-orchestrator run-runtime --help
uv run pytest
uv run ruff check .
uv run mypy ca_orchestrator
```

Optional Makefile targets:

```makefile
test
lint
typecheck
simulate
benchmark
docs
cdk-synth
```

---

# Evaluation Plan

Create:

```text
docs/evaluation_plan.md
```

The evaluation should compare:

```text
centralized FIFO
centralized priority
random decentralized
CA pressure diffusion
CA verification recruitment
CA composed policy
```

For each workload, run multiple seeds and report:

```text
completion rate
mean completion time
p95 completion time
cost spent
duplicate work
quality score
failure recovery time
verification coverage
agent count over time
load imbalance over time
```

Acceptance criteria:

- At least 10 seeds per policy per workload.
- Summary CSV generated.
- At least 3 charts generated.
- Interpretation section explains where CA-inspired orchestration helps or fails.

---

# Research Questions

The prototype should help answer:

1. Can local rules reduce duplicate agent work?
2. Can verification agents be recruited without centralized planning?
3. Can failure signals propagate fast enough to prevent cascading waste?
4. Can pressure diffusion improve load balance without harming quality?
5. Can local throttling prevent runaway recursive spawning?
6. Are graph neighborhoods more useful than grid neighborhoods?
7. What global constraints still require a central controller?
8. What metrics reveal emergent coordination pathologies?
9. Does CA-inspired behavior remain interpretable?
10. Which parts would be useful in a real cloud agent platform?

---

# Definition of Done

The project is complete when:

1. `README.md` explains the project and how to run it.
2. `docs/research_brief.md` exists with citations.
3. Local simulator works.
4. At least five local rules are implemented.
5. At least three workloads are implemented.
6. At least three baselines are implemented.
7. Benchmark command produces comparative results.
8. Tests pass.
9. AWS deployment path exists but does not auto-deploy.
10. Final notes identify whether the approach seems promising.

---

# Deliverables

Produce:

```text
README.md
docs/research_brief.md
docs/architecture.md
docs/evaluation_plan.md
docs/aws_deployment.md
ca_orchestrator/ package
tests/
examples/
infra/cdk/
infra/k8s/
```

Also produce a final summary:

```text
docs/findings.md
```

The findings document should answer:

- What worked?
- What failed?
- Which rule policies were most useful?
- Which workloads benefited?
- What should be tested next?
- What would be required for production use?
- Should this become a Ray-native runtime, Kubernetes-native controller, or standalone orchestration layer?

---

# Preferred Implementation Order

1. Create project skeleton.
2. Write research brief.
3. Implement state model.
4. Implement graph simulator.
5. Implement simple workload.
6. Implement one baseline.
7. Implement pressure diffusion rule.
8. Add metrics.
9. Add remaining rules.
10. Add benchmark runner.
11. Add runtime skeleton.
12. Add AWS/CDK skeleton.
13. Add docs and findings.

---

# Important Design Constraint

Keep the **CA-inspired orchestration logic separate from cloud resource scheduling**.

The CA layer should decide things like:

```text
which agent should verify?
which branch should be suppressed?
which partial result should merge?
which task should be delegated?
which failure should propagate?
```

The cloud scheduler should decide things like:

```text
which pod runs on which node?
which worker gets CPU or memory?
which availability zone hosts the workload?
```

This separation keeps the project realistic. Kubernetes, EKS, Ray, and AWS should be used as substrate, not replaced.

---

# Stretch Goals

Only attempt after the core system works:

1. Ray actor implementation.
2. FastAPI dashboard.
3. Prometheus metrics.
4. Grafana dashboard manifests.
5. Kubernetes operator/controller.
6. LLM-backed agents.
7. Reinforcement-learned local rules.
8. Graph neural network local policy.
9. Cost-aware AWS autoscaling simulation.
10. Scheduler-plugin proof of concept.

---

# Compact Codex Instruction

Use this as the one-line Codex instruction if you want a shorter entry point:

```text
Build a Python research prototype of a cellular-automata-inspired orchestration layer for cloud agent organizations. Start with a research brief, then implement a graph-based local-rule simulator, three synthetic multi-agent workloads, five CA-inspired policies, centralized baselines, benchmark metrics, and an AWS-hostable deployment skeleton using CDK/EKS. Keep the CA layer above infrastructure scheduling: it coordinates agent behaviors such as spawning, delegation, verification, merging, throttling, and failure recovery, while Kubernetes/Ray/AWS remain the execution substrate.
```
