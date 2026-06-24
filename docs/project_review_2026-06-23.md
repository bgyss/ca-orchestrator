# Project Review: CA-Inspired Agent Orchestration

Date: 2026-06-23

## Scope

This review covers the current repository state, the experiment evidence available in the checkout, and recommendations for future experiments based on the project goal prompts and current research on cellular automata, graph cellular automata, cloud scheduling, and multi-agent orchestration.

Local evidence reviewed:

- `AGENTS.md`
- `.mise.toml`
- `flake.nix`
- `docs/goals/ca_agent_orchestration_aws_goal_prompt.md`
- `docs/goals/ca_agent_performance_experiments_goal_prompt.md`
- Git history and tracked-file inventory

## Executive Assessment

The project is currently in a goal-first planning state. The two goal prompts are coherent and research-oriented, and they define a defensible prototype direction: a graph cellular automata inspired layer for coordinating agent behavior above Ray, Kubernetes, and AWS infrastructure scheduling.

No implementation or experiment evidence exists yet in this checkout. There is no `ca_orchestrator/` package, no `pyproject.toml`, no tests, no `runs/` directory, no baseline metrics, and no `docs/experiment_log.md` or `docs/performance_findings.md`. Therefore, every performance claim should be treated as a hypothesis, not as a result.

The most important next step is not to run the full performance experiment suite. It is to build the minimal deterministic simulator, metrics, baselines, and experiment harness needed to make the first experiment result meaningful.

## Current State

### Repository Shape

Tracked files are limited to:

- `.mise.toml`
- `AGENTS.md`
- `flake.nix`
- `docs/goals/ca_agent_orchestration_aws_goal_prompt.md`
- `docs/goals/ca_agent_performance_experiments_goal_prompt.md`

The current branch is `codex/review-project-experiments`. The visible history has three commits:

- `635e3c2 Add performance experiment goal prompt`
- `a3a182e Add CA orchestration goal prompt`
- `93d5a25 Add contributor guide and toolchain config`

### Planning Strengths

- The primary goal prompt correctly separates agent coordination from cloud resource scheduling. This is the core architectural constraint that keeps the project realistic.
- The planned model is a graph cellular automaton rather than a literal grid CA, which matches agent organizations better than a lattice.
- The planned workloads cover three useful stress domains: research decomposition, software build collaboration, and incident response.
- The performance prompt pre-registers a strong evaluation discipline: paired seeds, frozen baselines, bootstrap intervals, guardrails, smoke runs, final runs, and explicit accepted/mixed/rejected/inconclusive labels.

### Main Gaps

- There is no research brief yet, even though the main goal lists it as Phase 1.
- There is no simulator, state model, workload suite, rule policy implementation, metric exporter, CLI, runtime, or AWS skeleton.
- There are no baselines to compare against.
- There are no experiment outputs under `runs/baselines/` or `runs/experiments/`.
- There is no machine-readable experiment plan, despite the performance prompt allowing `docs/experiment_plan.yaml`.
- There is no validation path because `pyproject.toml` and package code do not exist yet.

## Experiment Inventory

No experiments have been run in this checkout.

The performance prompt defines the following planned experiments, but none have code, run directories, raw metrics, summaries, charts, or findings yet:

| Experiment | Status | Evidence Available | Review Note |
| --- | --- | --- | --- |
| EXP-001 policy ablation and composition order | Planned, not run | Goal prompt only | Should wait until all five local rules and at least one composed policy exist. |
| EXP-002 adaptive pressure thresholds | Planned, not run | Goal prompt only | Needs stable pressure metrics and workload-level load imbalance first. |
| EXP-003 neighborhood topology and signal radius | Planned, not run | Goal prompt only | Likely one of the most scientifically valuable experiments because graph structure is central to the hypothesis. |
| EXP-004 verification budget allocation | Planned, not run | Goal prompt only | Requires latent quality and false completion modeling before it can be meaningful. |
| EXP-005 failure containment decay and quarantine | Planned, not run | Goal prompt only | Requires deterministic failure injection and recovery timing metrics. |
| EXP-006 recursion suppression and spawn control | Planned, not run | Goal prompt only | Requires explicit spawn accounting, branch depth, redundancy, and cost modeling. |
| EXP-007 merge timing and quorum strategy | Planned, not run | Goal prompt only | Should follow workload and quality modeling, because merge quality is otherwise artificial. |
| EXP-008 asynchronous updates and stale observations | Planned, not run | Goal prompt only | Should be introduced earlier than the prompt implies, at least as a smoke guardrail, because real distributed systems are not globally synchronous. |

## Current Research Synthesis

### Cellular Automata and Graph CA

Recent CA literature still frames cellular automata as local-rule dynamical systems that can produce large-scale emergent behavior from simple local transitions. A 2026 survey describes CA as discrete-time systems with local update rules and emphasizes transport, correlations, phase behavior, and coarse-graining as useful diagnostic lenses for macroscopic behavior.

The project is not a literal CA project. The closest formal match is graph cellular automata: replacing the fixed lattice with an arbitrary graph while preserving local state transitions. Work on learning graph cellular automata shows that this is a recognized generalization of standard CA, and it is the right conceptual home for agent nodes connected by task, dependency, tool, cost, and deadline neighborhoods.

The CA-JS cloud scheduling paper is relevant but should not be overread. It shows precedent for CA-inspired job scheduling in cloud simulations, comparing against FCFS, Min-Min, and EDF. This project is different because it is coordinating agent organization dynamics, not placing jobs or VMs.

Recent CA work on reading emergent structure from local rules suggests a useful evaluation warning: do not only measure final aggregate performance. Also instrument local coupling, redundancy, propagation, and stability so the project can explain why a rule worked or failed.

### Multi-Agent Orchestration

Recent LLM multi-agent surveys emphasize collaboration structures, agent roles, peer-to-peer versus centralized organization, strategies, and coordination protocols. That aligns well with this project's proposed experimental dimensions: topology, role allocation, verification recruitment, merge coordination, and failure propagation.

Current agent frameworks make state, handoffs, tools, and observability first-class concerns. AutoGen documents stateful agents, teams, workflows, tool use, agent-as-tool patterns, and concurrency risks around stateful agents. OpenAI's Agents SDK documentation similarly separates specialist definitions, runtime state, orchestration and handoffs, guardrails, human review, and observability. These are strong signals that the simulator should model state transitions and coordination decisions explicitly, not just task throughput.

### Cloud Substrate

Ray actors are a natural later runtime candidate because actors are stateful workers whose methods can access and mutate worker state. Kubernetes and EKS remain substrate choices: Kubernetes scheduling places pods onto nodes, and the Scheduling Framework exposes scheduler plugin extension points. AWS CDK is appropriate for a later deployment skeleton because it defines infrastructure in code and provisions through CloudFormation.

The project should keep the current design constraint: CA rules decide agent coordination behavior; Kubernetes, Ray, and AWS decide execution placement and substrate concerns.

## Recommendations for Future Experiments

### 1. Add an EXP-000 calibration run before the required suite

Create a small, explicit experiment before EXP-001:

- Workloads: `research_tree`, `software_build_swarm`, `incident_response`
- Policies: centralized FIFO, centralized priority, random decentralized, one simple CA pressure policy
- Seeds: 5 smoke seeds, then 10 calibration seeds
- Primary metric: `quality_adjusted_completion_rate`
- Required outputs: `run_config.json`, `raw_metrics.csv`, `summary_by_policy.csv`, and a short `docs/calibration_findings.md`

Purpose: prove that the simulator, metrics, CLI, and baselines work before optimizing policy details.

### 2. Promote topology experiments earlier

EXP-003 should be one of the first serious experiments, not a later tuning pass. The core hypothesis depends on whether task-aware graph neighborhoods outperform generic neighborhoods. A CA-inspired agent layer only has a distinctive claim if local graph structure matters.

Recommended first topology comparisons:

- parent-child only
- task-region edges
- tool-dependency edges
- budget-pool edges
- combined task and tool edges
- random regular graph
- small-world graph

Keep signal radius to 1 and 2 hops initially. Avoid 3-hop experiments until there is evidence that wider propagation helps.

### 3. Model asynchronous updates early

Synchronous CA ticks are useful for a first simulator, but they are too favorable to local rules. Add an asynchronous smoke mode before making performance claims:

- random async update order
- bounded stale observations
- delayed neighbor signals
- dropped signals under tool or queue pressure

Any policy that only works with perfect synchronous observation should be treated as fragile.

### 4. Make quality latent, not just reported

Verification experiments need a hidden workload truth variable. Add simulated latent quality per task, then let agents observe noisy confidence, partial evidence, and verifier outputs.

Track at least:

- `latent_quality`
- `reported_confidence`
- `verification_debt`
- `false_completion_rate`
- `quality_adjusted_completion_rate`

This is required before EXP-004 and EXP-007 can produce useful evidence.

### 5. Add contemporary multi-agent baselines

The prompt already includes centralized FIFO, centralized priority, and random decentralized baselines. Add at least two modern orchestration baselines before claiming a CA-specific advantage:

- Supervisor-worker baseline: one central coordinator delegates to specialist workers.
- Blackboard/event-bus baseline: workers publish state and take tasks from shared visible state.
- Fixed workflow baseline: static DAG or state-machine routing without local adaptation.
- Actor-tree baseline: Ray-like supervisor actor with child actors and explicit recovery.

These baselines map better to current agent orchestration practice than classical job schedulers alone.

### 6. Instrument explanation metrics

Aggregate success metrics are not enough. Add metrics that explain emergent behavior:

- pressure signal propagation time
- pressure signal decay by hop distance
- verifier recruitment latency
- redundant branch suppression count
- merge wait time versus merge rework
- failure warning propagation time
- quarantine false-positive count
- local decision entropy by policy
- neighborhood observation staleness
- rule activation counts by workload phase

These metrics will make accepted, mixed, and rejected outcomes interpretable.

### 7. Keep learned policies as a stretch goal

Current graph CA and GNN work makes learned local transition rules tempting. Do not start there. First establish interpretable deterministic rules and ablations. Learned local thresholds or GNN policies should only be attempted after:

- deterministic rules are stable,
- baselines are frozen,
- topology and asynchronous-update effects are known,
- enough runs exist to avoid training on simulator artifacts.

### 8. Delay AWS until local evidence exists

Do not build the AWS deployment path before the local simulator can show at least one robust advantage or a clearly documented negative result. CDK/EKS/Ray scaffolding is valuable, but it will distract from the scientific question if added before local evidence exists.

Recommended AWS gate:

- simulator supports all three workloads,
- at least three baselines exist,
- final runs use at least 30 paired seeds per workload,
- `docs/performance_findings.md` has at least one accepted or clearly explained mixed result,
- runtime semantics are stable enough to map to actors, workers, events, and state stores.

## Recommended Next Implementation Sequence

1. Add `pyproject.toml`, `README.md`, package skeleton, and CLI stubs.
2. Write `docs/research_brief.md` using the goal prompt sources plus the current research sources listed below.
3. Implement `model.py`, `graph.py`, deterministic seeded simulation ticks, and metrics export.
4. Implement one workload, one centralized baseline, random decentralized baseline, and one simple pressure diffusion rule.
5. Add EXP-000 calibration with smoke outputs under `runs/baselines/` and `runs/experiments/`.
6. Implement the remaining two workloads and the full metric set.
7. Pre-register `docs/experiment_plan.md` and optional `docs/experiment_plan.yaml`.
8. Run smoke experiments, then only promote stable candidates to final 30-seed paired runs.
9. Write `docs/performance_findings.md` with accepted, mixed, rejected, and inconclusive labels.
10. Only then start runtime and AWS deployment skeleton work.

## Go/No-Go Criteria

Continue the CA-inspired direction if:

- CA policies beat modern orchestration baselines on at least two workloads,
- gains survive asynchronous and stale-observation settings,
- improvements are not explained solely by doing less work,
- local-rule activation metrics explain the observed improvements.

Pivot or narrow the scope if:

- CA policies only beat random decentralized behavior,
- centralized or supervisor-worker baselines dominate across workloads,
- topology choice does not matter,
- policies require unrealistic synchronous global knowledge,
- quality gains disappear when latent quality and false completions are modeled.

## Sources

- Zekrizadeh, Khademzadeh, and Hosseinzadeh, "An Online Cost-Based Job Scheduling Method by Cellular Automata in Cloud Computing Environment", 2019: <https://link.springer.com/article/10.1007/s11277-019-06128-0>
- Adefemi, "Cellular Automata as a Network Topology", 2024: <https://arxiv.org/abs/2407.05048>
- Grattarola, Livi, and Alippi, "Learning Graph Cellular Automata", 2021: <https://arxiv.org/abs/2110.14237>
- Metkar, Sah, and Zhou, "Cellular Automata: From Structural Principles to Transport and Correlation Methods", 2026: <https://arxiv.org/abs/2601.01278>
- Pita, "How local rules generate emergent structure in cellular automata", 2026: <https://arxiv.org/abs/2604.00273>
- Tran et al., "Multi-Agent Collaboration Mechanisms: A Survey of LLMs", 2025: <https://arxiv.org/abs/2501.06322>
- Chen et al., "A Survey on LLM-based Multi-Agent System: Recent Advances and New Frontiers in Application", 2024: <https://arxiv.org/abs/2412.17481>
- Wu et al., "AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation", 2023: <https://arxiv.org/abs/2308.08155>
- Microsoft AutoGen AgentChat documentation: <https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/agents.html>
- OpenAI Agents SDK documentation: <https://platform.openai.com/docs/guides/agents>
- Ray Actors documentation: <https://docs.ray.io/en/latest/ray-core/actors.html>
- Kubernetes kube-scheduler documentation: <https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/>
- Kubernetes Scheduling Framework documentation: <https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/>
- AWS CDK documentation: <https://docs.aws.amazon.com/cdk/v2/guide/home.html>
- Amazon EKS documentation: <https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html>
