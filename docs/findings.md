# Findings

## What Worked

The local graph model is a good fit for expressing agent-team coordination without pretending to replace infrastructure schedulers. Pressure, verification, suppression, failure, and merge signals can be implemented as isolated, testable rules and then composed.

## What Failed Or Remains Thin

The prototype is still a simulation. It does not prove that these rules improve real LLM-agent outcomes, and the runtime is a mock local loop rather than a durable distributed service. Completion-time and failure-recovery metrics are coarse and should become event-level measurements.

## Most Useful Rule Policies

Pressure diffusion and verification recruitment are the clearest early candidates because they map directly to observable local conditions: load, queue depth, confidence, and verification debt. Failure containment is promising but needs richer tool-health modeling.

## Workloads Most Likely To Benefit

Research-tree and incident-response workloads should benefit most from verifier recruitment and failure propagation. Software-build swarms are a useful stress case for merge coordination and duplicate-work suppression.

## Next Tests

- Run 10 or more seeds per workload and compare charts.
- Add event-level completion and recovery timestamps.
- Add graph-neighborhood ablations.
- Add cost pressure experiments.
- Replace mock runtime components with Redis or SQLite-backed implementations.

## Production Direction

This should remain a standalone orchestration layer first. A Ray-native runtime is attractive for stateful workers. A Kubernetes-native controller is attractive for operations. A scheduler plugin should wait until pressure signals are empirically useful.
