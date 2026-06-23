# Evaluation Plan

The evaluation compares centralized and decentralized baselines against CA-inspired local-rule policies on three synthetic workloads: research tree, software build swarm, and incident response.

## Policies

Baseline policies:

- `centralized_fifo`
- `centralized_priority`
- `random_decentralized`

CA policy families:

- promoted accepted default profile
- pressure diffusion
- verifier recruitment
- recursion suppression
- failure containment
- merge coordination
- composed policies
- topology, verification, failure, spawn, quorum, and async variants

The promoted simulation default is `accepted_ca_default`, which combines the accepted `best_three_rule_composition` and `combined_task_tool_and_budget` profiles.

## Metrics

Each per-seed run records completion rate, mean and p95 completion time, cost spent, cost per completed task, wasted work, duplicate effort, verification coverage, failure containment time, queue depth, load imbalance, spawned and terminated agents, quality score, false completion rate, and quality-adjusted completion rate.

`quality_adjusted_completion_rate = completion_rate * quality_score`.

## Reproducibility

Smoke runs use five paired seeds per workload. Final runs use 30 paired seeds per workload. Candidate and baseline policies are compared using the same workload and seed set. Each result directory stores `run_config.json`, `raw_metrics.csv`, summary CSVs, paired comparisons, a JSON report, and a `charts/` directory.

## Statistical Method

The analysis computes paired seed-level deltas and deterministic bootstrap 95 percent confidence intervals. A candidate must improve the declared primary metric by at least 10 percent on two of three workloads, have a favorable confidence interval, and win at least 60 percent of paired seeds. Guardrails are evaluated against completion, quality, cost, duplicate effort, wasted work, p95 completion time, and failure containment time.
