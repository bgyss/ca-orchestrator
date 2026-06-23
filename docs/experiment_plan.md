# Performance Experiment Plan

This plan preregisters the simulation experiments for the CA-inspired orchestration prototype. The original architecture prompt in `docs/goals/ca_agent_orchestration_aws_goal_prompt.md` remains the source of truth for terminology, workloads, state model, baselines, and policy families.

## Shared Configuration

| Field | Value |
| --- | --- |
| Workloads | `research_tree`, `software_build_swarm`, `incident_response` |
| Baselines | `centralized_fifo`, `centralized_priority`, `random_decentralized` |
| Smoke size | 3 workloads x 5 paired seeds x 120 ticks |
| Final size | 3 workloads x 30 paired seeds x 500 ticks |
| Default nodes | 64 |
| Default primary metric | `quality_adjusted_completion_rate` |
| Analysis seed | `8675309` |

All comparisons use paired seeds. A candidate is accepted only when the final benchmark meets the improvement criteria from `docs/goals/ca_agent_performance_experiments_goal_prompt.md`: at least 30 paired seeds per workload, at least 10 percent primary metric improvement on at least two workloads, favorable paired bootstrap interval, at least 60 percent seed-level win rate, guardrail pass, and reproducible saved configuration.

## Guardrails

| Metric | Allowed regression |
| --- | ---: |
| `completion_rate` | no drop greater than 2 percentage points |
| `quality_score` | no drop greater than 3 percent |
| `quality_adjusted_completion_rate` | no drop greater than 3 percent |
| `cost_per_completed_task` | no increase greater than 5 percent |
| `duplicate_effort` | no increase greater than 5 percent |
| `wasted_work` | no increase greater than 5 percent |
| `p95_completion_time` | no increase greater than 10 percent |
| `failure_containment_time` | no increase greater than 10 percent |

## EXP-001-policy-ablation

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | A composed CA policy performs better than each single rule alone, but some rule combinations add overhead or conflicting signals. |
| candidate_policies | `accepted_ca_default`, `pressure_diffusion_only`, `verification_recruitment_only`, `recursion_suppression_only`, `failure_containment_only`, `merge_coordination_only`, `all_rules_default_order`, `all_rules_alternate_order`, `best_pairwise_composition`, `best_three_rule_composition` |
| comparison_baselines | shared baselines plus best single-rule policy |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `quality_adjusted_completion_rate` |
| supporting_metrics | `cost_per_completed_task`, `duplicate_effort`, `p95_completion_time`, `wasted_work` |
| acceptance_criteria | Beats best single-rule policy and required baselines under shared criteria. |
| planned_commands | `uv run ca-orchestrator experiment run --plan docs/experiment_plan.md --out runs/experiments/latest --size final` |

## EXP-002-adaptive-pressure

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Dynamic overload and underload thresholds reduce load imbalance and p95 completion time without reducing completion quality. |
| candidate_policies | `fixed_threshold_pressure_diffusion`, `adaptive_threshold_pressure_diffusion`, `adaptive_threshold_with_hysteresis`, `deadline_aware_adaptive_pressure`, `budget_aware_adaptive_pressure` |
| comparison_baselines | shared baselines plus fixed threshold variant |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `p95_completion_time` |
| supporting_metrics | `load_imbalance_mean`, `queue_depth_p95`, `completion_rate`, `quality_score`, `cost_per_completed_task` |
| acceptance_criteria | Reduces p95 completion time by at least 10 percent with load imbalance or explained alternate mechanism. |
| planned_commands | shared experiment command |

## EXP-003-neighborhood-topology

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Task-aware graph neighborhoods outperform generic peer or random neighborhoods because local rules receive more relevant state. |
| candidate_policies | `parent_child_only`, `peer_only`, `same_task_region`, `same_tool_dependency`, `same_budget_pool`, `combined_task_and_tool`, `combined_task_tool_and_budget`, `random_regular_graph`, `small_world_graph` |
| comparison_baselines | shared baselines plus default topology |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `quality_adjusted_completion_rate` |
| supporting_metrics | `failure_containment_time`, `duplicate_effort`, `verification_coverage`, `load_imbalance_mean`, `cost_per_completed_task` |
| acceptance_criteria | Beats default topology on at least two workloads without cross-workload overfit. |
| planned_commands | shared experiment command |

## EXP-004-verification-budget

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Confidence- and debt-aware verifier recruitment improves quality per unit cost compared with fixed or random verification coverage. |
| candidate_policies | `fixed_verification_rate`, `random_verifier_assignment`, `confidence_threshold_verification`, `verification_debt_priority`, `quality_risk_weighted_verification`, `budget_capped_quality_risk_verification` |
| comparison_baselines | shared baselines plus fixed/random verification variants |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `quality_adjusted_completion_rate` |
| supporting_metrics | `verification_coverage`, `quality_score`, `cost_per_completed_task`, `mean_completion_time`, `false_completion_rate` |
| acceptance_criteria | Improves quality-adjusted completion by at least 10 percent while cost guardrail passes. |
| planned_commands | shared experiment command |

## EXP-005-failure-containment

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Local failure warnings with decay and temporary quarantine reduce wasted retries after tool or dependency failures without permanently suppressing recovered work. |
| candidate_policies | `no_failure_containment`, `instant_neighbor_warning`, `decaying_failure_warning`, `tool_health_quarantine`, `dependency_aware_rerouting`, `quarantine_with_recovery_probe` |
| comparison_baselines | shared baselines plus no-containment variant |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `failure_containment_time` |
| supporting_metrics | `wasted_work`, `completion_rate`, `p95_completion_time`, `quality_score`, `terminated_agents` |
| acceptance_criteria | Reduces failure containment time by at least 15 percent and wasted work by at least 10 percent. |
| planned_commands | shared experiment command |

## EXP-006-recursion-suppression

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Local branch-depth, redundancy, and budget-pressure signals suppress runaway spawning while preserving useful parallelism. |
| candidate_policies | `no_spawn_suppression`, `max_depth_only`, `redundancy_score_suppression`, `budget_pressure_suppression`, `combined_depth_redundancy_budget`, `combined_with_hysteresis` |
| comparison_baselines | shared baselines plus no-suppression variant |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `cost_per_completed_task` |
| supporting_metrics | `spawned_agents`, `duplicate_effort`, `completion_rate`, `quality_score`, `mean_completion_time` |
| acceptance_criteria | Reduces cost per completed task by at least 10 percent and duplicate effort by at least 10 percent. |
| planned_commands | shared experiment command |

## EXP-007-merge-quorum

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Adaptive merge readiness criteria reduce low-quality merges and unnecessary waiting compared with immediate or fixed-quorum merge behavior. |
| candidate_policies | `immediate_merge`, `fixed_quorum_merge`, `quality_weighted_quorum`, `deadline_aware_quorum`, `confidence_and_dependency_ready_merge` |
| comparison_baselines | shared baselines plus immediate/fixed quorum variants |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `mean_completion_time` |
| supporting_metrics | `quality_score`, `quality_adjusted_completion_rate`, `duplicate_effort`, `p95_completion_time`, `verification_coverage` |
| acceptance_criteria | Reduces mean completion time by at least 10 percent or improves quality-adjusted completion rate by at least 10 percent. |
| planned_commands | shared experiment command |

## EXP-008-async-staleness

| Field | Value |
| --- | --- |
| status | final run generated |
| hypothesis | Robust asynchronous local updates perform closer to a real distributed runtime than synchronous ticks, and stale-observation handling reduces instability. |
| candidate_policies | `synchronous_updates`, `random_async_updates`, `priority_async_updates`, `bounded_staleness_async_updates`, `staleness_penalty_async_updates` |
| comparison_baselines | shared baselines plus synchronous update variant |
| workloads | shared workloads |
| seed_count | 30 final, 5 smoke |
| primary_metric | `quality_adjusted_completion_rate` |
| supporting_metrics | `load_imbalance_mean`, `queue_depth_p95`, `p95_completion_time`, `cost_per_completed_task`, `run_to_run_variance` |
| acceptance_criteria | Improves primary metric or run-to-run variance without guardrail regressions. |
| planned_commands | shared experiment command |
