# CA Orchestrator

CA Orchestrator is a local-first research prototype for coordinating simulated agent organizations with graph cellular-automata style local rules. It keeps orchestration decisions above the infrastructure scheduler: the simulator decides delegation, verification, suppression, containment, and merging, while Kubernetes, Ray, or AWS remain future execution substrates.

## Quick Start

```zsh
uv run pytest
uv run ca-orchestrator simulate --workload research_tree --rule composed --nodes 24 --ticks 80 --seed 42 --out runs/research_tree_seed42.json
uv run ca-orchestrator benchmark --workload research_tree --nodes 32 --ticks 120 --seeds 3 --out runs/benchmark_research_tree
```

Useful checks:

```zsh
uv run ruff check .
uv run mypy ca_orchestrator
uv run ca-orchestrator simulate --help
uv run ca-orchestrator benchmark --help
uv run ca-orchestrator run-runtime --help
```

## What Is Implemented

- A typed graph state model for agent nodes, signals, constraints, metrics, and explicit state transitions.
- A deterministic simulator with synchronous and asynchronous update modes.
- Five isolated local rules: pressure diffusion, verification recruitment, recursion suppression, failure containment, and merge coordination.
- Three synthetic workloads: research tree, software build swarm, and cloud operations incident.
- Three baselines: centralized FIFO, centralized priority, and random decentralized.
- Metrics export as JSON and CSV plus simple SVG visualizations for benchmarks.
- A mock runtime skeleton with controller, worker, event bus, and state store.
- AWS-hostable CDK and Kubernetes scaffolding that is disabled-by-default and does not deploy anything automatically.

## Project Layout

```text
ca_orchestrator/    Python package
docs/               research, architecture, evaluation, deployment, findings
examples/           workload example YAML
infra/cdk/          CDK skeleton
infra/k8s/          Kubernetes manifests
runs/               generated simulation and benchmark outputs
tests/              pytest suite
```

## Design Boundary

The CA-inspired layer coordinates agent behavior: which node verifies, delegates, suppresses, merges, or propagates failure. It does not place pods on nodes, allocate CPUs, choose availability zones, or replace cloud schedulers.
