# Architecture

## Layers

The simulator models a dynamic graph of `AgentNode` objects. Each node stores status, metrics, neighbors, inbox signals, outbox signals, local policy name, and state history. A simulation tick advances intrinsic node work, applies a rule policy, delivers emitted signals, and records metrics.

The CA-inspired orchestration layer decides:

- delegation and work pressure;
- verifier recruitment;
- branch suppression;
- failure containment;
- merge coordination.

The infrastructure layer decides where processes run. Kubernetes, EKS, Ray, and AWS are future substrates, not the decision engine for agent behavior.

## Package Map

- `model.py`: Pydantic state, metrics, signals, constraints, and transition validation.
- `rules.py`: isolated local rules and a composed policy.
- `workloads.py`: synthetic graph workloads.
- `simulator.py`: deterministic synchronous/asynchronous tick engine.
- `baselines.py`: centralized FIFO, centralized priority, and random decentralized policies.
- `metrics.py`: run metrics and exports.
- `visualization.py`: dependency-light SVG charts.
- `runtime/`: mock controller, worker, event bus, and state store.
- `cli.py`: `simulate`, `benchmark`, and `run-runtime` commands.

## Runtime Skeleton

The local runtime uses an in-memory event bus and state store. It is intentionally small so the simulator remains the primary research surface. A production runtime would replace these with durable services such as Redis Streams, NATS, SQLite/PostgreSQL, and Prometheus.
