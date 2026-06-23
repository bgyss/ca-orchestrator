# Evaluation Plan

Run each workload across at least 10 seeds per policy:

- centralized FIFO;
- centralized priority;
- random decentralized;
- CA pressure diffusion;
- CA verification recruitment;
- CA composed policy.

Required command shape:

```zsh
uv run ca-orchestrator benchmark --workload research_tree --nodes 128 --ticks 1000 --seeds 10 --out runs/benchmark_research_tree
```

Repeat for `software_build_swarm` and `incident_response`.

Metrics:

- completion rate;
- mean progress and completion time proxy;
- p95 completion time in future event-level exports;
- cost spent;
- duplicate effort;
- quality score;
- failure recovery time in future event-level exports;
- verification coverage;
- agent count over time;
- load imbalance over time.

Outputs:

- `summary.csv`;
- `summary.json`;
- `completion_rate.svg`;
- `quality_score.svg`;
- `load_imbalance.svg`.

Interpretation should compare where local coordination helps and where it fails. In particular, inspect whether composed local rules improve load imbalance and verification coverage without increasing duplicate effort or cost.
