# Codex Goal Prompt: Performance Experiments for CA-Inspired Agent Orchestration

## Objective

Run a disciplined set of simulation experiments that improve the performance of the CA-inspired agent orchestration prototype and prove, with repeatable evidence, whether each change is actually better than the current baselines.

This goal extends `docs/goals/ca_agent_orchestration_aws_goal_prompt.md`. Treat that original prompt as the source of truth for the project architecture, terminology, workloads, state model, and initial rule policies. This prompt narrows the next phase to empirical performance improvement.

The end result should be:

1. A reproducible experiment harness.
2. A frozen baseline result set.
3. A set of pre-registered experiments with hypotheses and acceptance criteria.
4. Implemented policy or simulator changes for the experiments that pass a smoke screen.
5. Comparative benchmark results across workloads, policies, and seeds.
6. A findings document that clearly marks each experiment as accepted, mixed, rejected, or inconclusive.

## Working Hypothesis

Local CA-inspired rules can improve orchestrated agent performance when their thresholds, graph neighborhoods, signal propagation behavior, and composition order are tuned against representative workloads.

The project should not treat an optimization as successful just because one run looks better. An improvement must survive repeated seeded runs, paired comparisons against frozen baselines, and guardrail checks for quality, cost, duplicate work, and completion rate.

## Non-Goals

Do not deploy anything to AWS for this goal.

Do not require live LLM API calls, paid APIs, cloud credentials, or external services.

Do not optimize visual polish. Tables, CSV files, JSON files, and simple charts are sufficient.

Do not change the project from a simulation-first prototype into a production scheduler.

Do not accept a performance result from a single seed, a single workload, or an unversioned benchmark configuration.

---

# Required Deliverables

Create or update these files:

```text
docs/experiment_plan.md
docs/experiment_log.md
docs/performance_findings.md
docs/evaluation_plan.md
ca_orchestrator/experiments.py
ca_orchestrator/analysis.py
tests/test_experiments.py
tests/test_analysis.py
```

Use existing modules when they already provide the right abstraction. Do not add new modules if `metrics.py`, `baselines.py`, `rules.py`, or `simulator.py` already have the right home for the code.

Generated outputs should go under:

```text
runs/baselines/
runs/experiments/
```

At minimum, each final experiment run should produce:

```text
run_config.json
raw_metrics.csv
summary_by_policy.csv
summary_by_workload.csv
paired_comparisons.csv
comparison_report.json
charts/
```

Each generated result directory must include enough configuration to reproduce the run: workload names, policy names, seeds, node counts, tick limits, rule parameters, simulator version or git commit when available, and metric definitions.

---

# Experiment Harness Requirements

## CLI

Add or extend CLI commands so experiments can be run without custom scripts:

```zsh
uv run ca-orchestrator benchmark --help
uv run ca-orchestrator experiment --help
```

The experiment command should support:

```zsh
uv run ca-orchestrator experiment run \
  --plan docs/experiment_plan.md \
  --out runs/experiments/latest

uv run ca-orchestrator experiment analyze \
  --run-dir runs/experiments/latest \
  --baseline-dir runs/baselines/latest \
  --out docs/performance_findings.md
```

If markdown is inconvenient as a machine-readable experiment plan, add a YAML or JSON plan next to it:

```text
docs/experiment_plan.yaml
```

## Reproducibility

The harness must use paired seeds for policy comparisons. If policy A and policy B are compared on `research_tree`, both policies must run the same seed set.

Support two benchmark sizes:

```text
smoke: 3 workloads x at least 5 seeds x short tick limit
final: 3 workloads x at least 30 seeds x representative tick limit
```

The smoke benchmark is for quick iteration. Only the final benchmark can justify accepting an experiment.

## Metrics

Track at least these metrics per run:

```text
completion_rate
mean_completion_time
p95_completion_time
cost_spent
cost_per_completed_task
wasted_work
duplicate_effort
verification_coverage
failure_containment_time
queue_depth_mean
queue_depth_p95
load_imbalance_mean
spawned_agents
terminated_agents
quality_score
quality_adjusted_completion_rate
```

Define `quality_adjusted_completion_rate` as:

```text
completion_rate * mean_quality_score_for_completed_tasks
```

Use this as a default primary metric when an experiment does not specify a better primary metric.

## Statistical Comparison

For every experiment, compare candidate policy results against:

1. The best centralized baseline from the same workload and seed set.
2. The random decentralized baseline.
3. The previous best CA-inspired policy, if one exists.

Use paired comparisons by seed. Report:

```text
mean_delta
median_delta
relative_delta_percent
bootstrap_95ci_low
bootstrap_95ci_high
win_rate_by_seed
sample_count
```

Bootstrap confidence intervals are acceptable and preferred because they can be implemented without optional statistics dependencies. Use deterministic bootstrap sampling with a fixed analysis seed.

---

# Improvement Criteria

An experiment is accepted only if all of these are true:

1. The final benchmark uses at least 30 paired seeds per workload.
2. The candidate improves its declared primary metric by at least 10 percent versus the comparison baseline on at least two of the three required workloads.
3. The paired bootstrap 95 percent confidence interval is favorable on the accepted workloads. For a higher-is-better metric, the interval lower bound must be above zero. For a lower-is-better metric, the interval upper bound must be below zero.
4. The candidate has a seed-level win rate of at least 60 percent on the accepted workloads.
5. No guardrail metric regresses beyond the allowed threshold.
6. Results are reproducible from committed code and the saved run configuration.

Guardrail thresholds:

```text
completion_rate: no drop greater than 2 percentage points
quality_score: no drop greater than 3 percent
quality_adjusted_completion_rate: no drop greater than 3 percent
cost_per_completed_task: no increase greater than 5 percent
duplicate_effort: no increase greater than 5 percent
wasted_work: no increase greater than 5 percent
p95_completion_time: no increase greater than 10 percent
failure_containment_time: no increase greater than 10 percent
```

If an experiment intentionally trades one guardrail for another, mark it `mixed`, not `accepted`, unless the tradeoff is explicitly pre-registered in `docs/experiment_plan.md` and the findings explain why the tradeoff is desirable.

Mark experiments as:

```text
accepted
mixed
rejected
inconclusive
```

Use `inconclusive` when benchmark variance, sample size, implementation gaps, or conflicting metrics prevent a defensible conclusion.

---

# Required Experiments

Run at least six final experiments. Start with smoke runs, then promote only promising candidates to final runs.

## Experiment 1: Policy Ablation and Composition Order

Hypothesis: A composed CA policy performs better than each single rule alone, but some rule combinations add overhead or conflicting signals.

Compare:

```text
pressure_diffusion only
verification_recruitment only
recursion_suppression only
failure_containment only
merge_coordination only
all_rules_default_order
all_rules_alternate_order
best_pairwise_composition
best_three_rule_composition
```

Primary metric:

```text
quality_adjusted_completion_rate
```

Supporting metrics:

```text
cost_per_completed_task
duplicate_effort
p95_completion_time
wasted_work
```

Verification criteria:

- Identify whether each rule contributes positive, neutral, or negative marginal value.
- Accept a composition only if it beats the best single-rule policy and all required baselines under the improvement criteria.
- If no composition wins, document which rule interactions caused regressions.

## Experiment 2: Adaptive Pressure Diffusion Thresholds

Hypothesis: Dynamic overload and underload thresholds reduce load imbalance and p95 completion time without reducing completion quality.

Compare:

```text
fixed_threshold_pressure_diffusion
adaptive_threshold_pressure_diffusion
adaptive_threshold_with_hysteresis
deadline_aware_adaptive_pressure
budget_aware_adaptive_pressure
```

Primary metric:

```text
p95_completion_time
```

Supporting metrics:

```text
load_imbalance_mean
queue_depth_p95
completion_rate
quality_score
cost_per_completed_task
```

Verification criteria:

- Accepted variants must reduce p95 completion time by at least 10 percent.
- Load imbalance must also improve, or the findings must explain why p95 improved through another mechanism.
- Completion rate and quality guardrails must pass.

## Experiment 3: Neighborhood Topology and Signal Radius

Hypothesis: Task-aware graph neighborhoods outperform generic peer or random neighborhoods because local rules receive more relevant state.

Compare:

```text
parent_child_only
peer_only
same_task_region
same_tool_dependency
same_budget_pool
combined_task_and_tool
combined_task_tool_and_budget
random_regular_graph
small_world_graph
```

Sweep signal radius:

```text
1 hop
2 hops
3 hops
```

Primary metric:

```text
quality_adjusted_completion_rate
```

Supporting metrics:

```text
failure_containment_time
duplicate_effort
verification_coverage
load_imbalance_mean
cost_per_completed_task
```

Verification criteria:

- Accepted topology changes must beat the default topology on at least two workloads.
- Higher signal radius must justify its overhead with better primary metric results or lower failure containment time.
- Reject variants that improve one workload by overfitting and regress the others.

## Experiment 4: Verification Budget Allocation

Hypothesis: Confidence- and debt-aware verifier recruitment improves quality per unit cost compared with fixed or random verification coverage.

Compare:

```text
fixed_verification_rate
random_verifier_assignment
confidence_threshold_verification
verification_debt_priority
quality_risk_weighted_verification
budget_capped_quality_risk_verification
```

Primary metric:

```text
quality_adjusted_completion_rate
```

Supporting metrics:

```text
verification_coverage
quality_score
cost_per_completed_task
mean_completion_time
false_completion_rate
```

If `false_completion_rate` is not implemented yet, define it as completed tasks whose simulated latent quality is below the workload acceptance threshold.

Verification criteria:

- Accepted variants must improve quality-adjusted completion rate by at least 10 percent.
- Cost per completed task must stay within the guardrail.
- The findings must separate gains from more verification coverage versus better verifier targeting.

## Experiment 5: Failure Containment Decay and Quarantine

Hypothesis: Local failure warnings with decay and temporary quarantine reduce wasted retries after tool or dependency failures without permanently suppressing recovered work.

Compare:

```text
no_failure_containment
instant_neighbor_warning
decaying_failure_warning
tool_health_quarantine
dependency_aware_rerouting
quarantine_with_recovery_probe
```

Failure injections:

```text
short_transient_tool_failure
long_transient_tool_failure
localized_dependency_failure
repeated_flaky_tool_failure
```

Primary metric:

```text
failure_containment_time
```

Supporting metrics:

```text
wasted_work
completion_rate
p95_completion_time
quality_score
terminated_agents
```

Verification criteria:

- Accepted variants must reduce failure containment time by at least 15 percent.
- Wasted work must also improve by at least 10 percent.
- Completion rate must not drop beyond the guardrail after the failed dependency recovers.

## Experiment 6: Recursion Suppression and Spawn Control

Hypothesis: Local branch-depth, redundancy, and budget-pressure signals can suppress runaway agent spawning while preserving useful parallelism.

Compare:

```text
no_spawn_suppression
max_depth_only
redundancy_score_suppression
budget_pressure_suppression
combined_depth_redundancy_budget
combined_with_hysteresis
```

Primary metric:

```text
cost_per_completed_task
```

Supporting metrics:

```text
spawned_agents
duplicate_effort
completion_rate
quality_score
mean_completion_time
```

Verification criteria:

- Accepted variants must reduce cost per completed task by at least 10 percent.
- Duplicate effort must improve by at least 10 percent.
- Completion rate and quality guardrails must pass.
- The findings must show whether the policy is preventing redundant work rather than simply doing less work.

## Experiment 7: Merge Timing and Quorum Strategy

Hypothesis: Adaptive merge readiness criteria reduce low-quality merges and unnecessary waiting compared with immediate or fixed-quorum merge behavior.

Compare:

```text
immediate_merge
fixed_quorum_merge
quality_weighted_quorum
deadline_aware_quorum
confidence_and_dependency_ready_merge
```

Primary metric:

```text
mean_completion_time
```

Supporting metrics:

```text
quality_score
quality_adjusted_completion_rate
duplicate_effort
p95_completion_time
verification_coverage
```

Verification criteria:

- Accepted variants must reduce mean completion time by at least 10 percent or improve quality-adjusted completion rate by at least 10 percent.
- Quality must not regress beyond the guardrail.
- The findings must report whether faster merge behavior causes more failed verification or rework.

## Experiment 8: Asynchronous Updates and Stale Observations

Hypothesis: Robust asynchronous local updates perform closer to a real distributed runtime than synchronous ticks, and stale-observation handling reduces instability.

Compare:

```text
synchronous_updates
random_async_updates
priority_async_updates
bounded_staleness_async_updates
staleness_penalty_async_updates
```

Primary metric:

```text
quality_adjusted_completion_rate
```

Supporting metrics:

```text
load_imbalance_mean
queue_depth_p95
p95_completion_time
cost_per_completed_task
run_to_run_variance
```

Verification criteria:

- Accepted variants must improve the primary metric or reduce run-to-run variance without guardrail regressions.
- The findings must identify whether a policy that performs well synchronously remains stable asynchronously.
- Reject variants that rely on unrealistic globally synchronized information.

---

# Optional Experiments

Attempt these only after at least six required experiments have final results:

1. Cost and deadline pressure tradeoff controller.
2. Neighbor work-stealing candidate scoring.
3. Learned local threshold tuning from prior runs.
4. Workload-specific policy profiles versus one general policy.
5. Sensitivity analysis over graph size, tick limits, and workload stress intensity.

Optional experiments must follow the same improvement criteria.

---

# Implementation Order

1. Read `docs/goals/ca_agent_orchestration_aws_goal_prompt.md` and current code.
2. Implement or repair the benchmark command if it does not already produce per-seed machine-readable metrics.
3. Create `docs/experiment_plan.md` with the exact experiments, metrics, baseline policies, seed counts, and acceptance thresholds.
4. Freeze baseline benchmark results in `runs/baselines/`.
5. Add analysis code for paired comparisons, bootstrap confidence intervals, guardrail checks, and accepted/mixed/rejected/inconclusive labels.
6. Run smoke experiments and log rejected early variants in `docs/experiment_log.md`.
7. Promote promising variants to final runs with at least 30 paired seeds per workload.
8. Write `docs/performance_findings.md` with tables, conclusions, and links to result directories.
9. Add tests for experiment planning, deterministic seed pairing, metric aggregation, bootstrap analysis, and guardrail labeling.
10. Run validation commands and record their outputs in the final summary.

---

# Documentation Requirements

## docs/experiment_plan.md

For each experiment, include:

```text
experiment_id
status
hypothesis
candidate_policies
comparison_baselines
workloads
seed_count
primary_metric
supporting_metrics
guardrails
acceptance_criteria
planned_commands
```

Use stable experiment IDs:

```text
EXP-001-policy-ablation
EXP-002-adaptive-pressure
EXP-003-neighborhood-topology
EXP-004-verification-budget
EXP-005-failure-containment
EXP-006-recursion-suppression
EXP-007-merge-quorum
EXP-008-async-staleness
```

## docs/experiment_log.md

Append one short entry for each experiment attempt:

```text
date
experiment_id
run_directory
command
result_label
primary_metric_result
guardrail_summary
decision
notes
```

## docs/performance_findings.md

The findings document must start with an executive summary table:

```text
experiment_id
candidate
label
primary_metric_delta
ci_95
win_rate
workloads_passed
guardrail_status
result_directory
```

Then include:

1. Baseline summary.
2. Accepted improvements.
3. Mixed or rejected experiments.
4. Workload-specific observations.
5. Policy interactions and failure modes.
6. Recommendations for the next implementation phase.

Do not bury negative results. Rejected experiments are useful if they explain which local rules or metrics failed.

---

# Testing Requirements

Tests should cover:

```text
deterministic seed pairing
experiment plan parsing
metric aggregation
bootstrap confidence interval determinism
higher-is-better and lower-is-better comparisons
guardrail pass/fail logic
accepted/mixed/rejected/inconclusive labeling
baseline result loading
missing metric error messages
```

Run:

```zsh
uv run pytest
uv run ruff check .
uv run mypy ca_orchestrator
```

If the project is still in an early skeleton state and one of these commands cannot run yet, document the reason and implement the missing project scaffolding before relying on experiment results.

---

# Definition of Done

This goal is complete when:

1. `docs/experiment_plan.md` pre-registers at least six experiments with explicit hypotheses and acceptance criteria.
2. Baseline benchmark results exist under `runs/baselines/`.
3. Final experiment results exist under `runs/experiments/`.
4. Each final experiment uses at least three workloads and at least 30 paired seeds per workload.
5. `docs/performance_findings.md` labels every final experiment as accepted, mixed, rejected, or inconclusive.
6. At least one accepted improvement is implemented and compared against the frozen baseline, or the findings explain why no tested variant passed.
7. Tests cover the experiment and analysis machinery.
8. The final summary lists the exact validation commands run.

---

# Compact Codex Instruction

Use this as the short entry point:

```text
Add a reproducible performance experiment phase to the CA-inspired agent orchestration prototype. Freeze baseline results, pre-register at least six experiments, run paired seeded comparisons across the three workloads, analyze improvements with bootstrap confidence intervals and guardrail checks, implement accepted policy improvements, and write docs/performance_findings.md with accepted/mixed/rejected/inconclusive labels. Do not use AWS, live LLM calls, paid APIs, or single-seed claims.
```
