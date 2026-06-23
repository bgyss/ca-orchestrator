# Experiment Log

| date | experiment_id | run_directory | command | result_label | primary_metric_result | guardrail_summary | decision | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-06-23 | baseline-freeze | `runs/baselines/latest` | `uv run ca-orchestrator benchmark --out runs/baselines/latest --size final` | baseline | n/a | n/a | frozen | Baseline result set generated with 30 paired seeds per workload. |
| 2026-06-23 | smoke-screen | `runs/experiments/smoke` | `uv run ca-orchestrator experiment run --plan docs/experiment_plan.md --out runs/experiments/smoke --size smoke` | smoke | 5 paired seeds | n/a | promote | Smoke run completed across all registered candidates before final run. |
| 2026-06-23 | EXP-001-policy-ablation | `runs/experiments/latest` | `uv run ca-orchestrator experiment run --plan docs/experiment_plan.md --out runs/experiments/latest --size final` | accepted | `best_three_rule_composition`, +31.15% favorable delta | pass | promote | Composed three-rule policy cleared final paired-seed criteria. |
| 2026-06-23 | EXP-002-adaptive-pressure | `runs/experiments/latest` | shared final experiment run | mixed | `deadline_aware_adaptive_pressure`, +18.09% favorable delta | fail | hold | p95 completion time improved but guardrails did not all pass. |
| 2026-06-23 | EXP-003-neighborhood-topology | `runs/experiments/latest` | shared final experiment run | accepted | `combined_task_tool_and_budget`, +19.70% favorable delta | pass | promote | Task/tool/budget topology cleared final paired-seed criteria. |
| 2026-06-23 | EXP-004-verification-budget | `runs/experiments/latest` | shared final experiment run | mixed | `quality_risk_weighted_verification`, +12.12% favorable delta | fail | hold | Primary metric improved but guardrails failed. |
| 2026-06-23 | EXP-005-failure-containment | `runs/experiments/latest` | shared final experiment run | mixed | `quarantine_with_recovery_probe`, +28.02% favorable delta | fail | hold | Failure containment improved but guardrails failed. |
| 2026-06-23 | EXP-006-recursion-suppression | `runs/experiments/latest` | shared final experiment run | mixed | `combined_with_hysteresis`, +20.93% favorable delta | fail | hold | Cost improved but guardrails failed. |
| 2026-06-23 | EXP-007-merge-quorum | `runs/experiments/latest` | shared final experiment run | mixed | `immediate_merge`, +3.87% favorable delta | fail | reject for now | Did not meet 10 percent final improvement threshold. |
| 2026-06-23 | EXP-008-async-staleness | `runs/experiments/latest` | shared final experiment run | mixed | `staleness_penalty_async_updates`, +2.42% favorable delta | pass | retest | Guardrails passed but primary metric improvement was below acceptance threshold. |
