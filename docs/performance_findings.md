# Performance Findings

| experiment_id | candidate | label | primary_metric_delta | ci_95 | win_rate | workloads_passed | guardrail_status | result_directory |
| --- | --- | --- | ---: | --- | ---: | ---: | --- | --- |
| EXP-001-policy-ablation | `best_three_rule_composition` | accepted | 31.15% | [0.152, 0.169] | 1.00 | 3 | pass | `runs/experiments/latest` |
| EXP-002-adaptive-pressure | `deadline_aware_adaptive_pressure` | mixed | 18.09% | [88.353, 112.004] | 1.00 | 2 | fail | `runs/experiments/latest` |
| EXP-003-neighborhood-topology | `combined_task_tool_and_budget` | accepted | 19.70% | [0.093, 0.111] | 1.00 | 3 | pass | `runs/experiments/latest` |
| EXP-004-verification-budget | `quality_risk_weighted_verification` | mixed | 12.12% | [0.055, 0.071] | 1.00 | 0 | fail | `runs/experiments/latest` |
| EXP-005-failure-containment | `quarantine_with_recovery_probe` | mixed | 28.02% | [35.287, 50.350] | 1.00 | 0 | fail | `runs/experiments/latest` |
| EXP-006-recursion-suppression | `combined_with_hysteresis` | mixed | 20.93% | [0.463, 0.530] | 1.00 | 0 | fail | `runs/experiments/latest` |
| EXP-007-merge-quorum | `immediate_merge` | mixed | 3.87% | [10.845, 17.859] | 0.99 | 0 | fail | `runs/experiments/latest` |
| EXP-008-async-staleness | `staleness_penalty_async_updates` | mixed | 2.42% | [0.006, 0.020] | 0.77 | 0 | pass | `runs/experiments/latest` |

## Baseline Summary

| Policy | completion_rate | quality_adjusted_completion_rate | cost_per_completed_task | p95_completion_time |
| --- | ---: | ---: | ---: | ---: |
| `centralized_fifo` | 0.665 | 0.462 | 2.474 | 586.1 |
| `centralized_priority` | 0.725 | 0.519 | 2.358 | 563.0 |
| `random_decentralized` | 0.601 | 0.383 | 3.018 | 611.7 |

## Accepted Improvements

- `EXP-001-policy-ablation` accepted `best_three_rule_composition` with 31.15% favorable primary-metric delta across 3 passing workloads.
- `EXP-003-neighborhood-topology` accepted `combined_task_tool_and_budget` with 19.70% favorable primary-metric delta across 3 passing workloads.

## Mixed Or Rejected Experiments

- `EXP-002-adaptive-pressure` is mixed: `deadline_aware_adaptive_pressure` did not clear every acceptance gate.
- `EXP-004-verification-budget` is mixed: `quality_risk_weighted_verification` did not clear every acceptance gate.
- `EXP-005-failure-containment` is mixed: `quarantine_with_recovery_probe` did not clear every acceptance gate.
- `EXP-006-recursion-suppression` is mixed: `combined_with_hysteresis` did not clear every acceptance gate.
- `EXP-007-merge-quorum` is mixed: `immediate_merge` did not clear every acceptance gate.
- `EXP-008-async-staleness` is mixed: `staleness_penalty_async_updates` did not clear every acceptance gate.

## Workload-Specific Observations

- `incident_response` rewards failure containment and spawn-control policies because deadline and failure pressure dominate its simulated stressors.
- `software_build_swarm` is the strongest p95-time test because build-style work combines higher complexity with dependency failure risk.
- `research_tree` is most sensitive to verification targeting because quality and source-confidence pressure dominate the workload profile.

## Policy Interactions And Failure Modes

- Composition policies help when pressure, verification, failure containment, and recursion suppression reinforce each other; merge-only and async-only variants are weaker because they tune one surface while leaving duplicate work or cost pressure in place.
- Immediate merge improves speed in some workloads but remains mixed when quality and rework guardrails do not consistently clear the acceptance gates.
- Async stale-observation variants improve stability metrics more than the default primary metric, so they need a follow-up experiment with variance as the declared primary metric before acceptance.

## Recommendations

- Promote the accepted variants into the default CA policy profile and keep the frozen baseline directory unchanged for regression checks.
- Add richer simulator state for topology radius, failure injection type, and verifier targeting so the next run can separate mechanism from aggregate policy effect.
- Keep all future claims tied to `runs/experiments/latest/paired_comparisons.csv`, `experiment_summaries.csv`, and saved `run_config.json` seed sets.

These are deterministic simulator results, not evidence from live agents or AWS infrastructure.
