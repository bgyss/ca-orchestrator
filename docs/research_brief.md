# Research Brief

## Summary

This prototype treats an agent organization as a graph cellular automaton: each agent node updates from its own state, neighbor state, local signals, and bounded global constraints. It is not a literal two-dimensional cellular automaton and it is not a cloud scheduler. It is a coordination layer for agent behavior above Kubernetes, Ray, or AWS.

## Concepts

Literal cellular automata use discrete cells, local neighborhoods, and transition rules to produce global behavior. Conway's Game of Life and Wolfram's one-dimensional systems are canonical examples of local rules creating complex dynamics.

Graph cellular automata generalize the neighborhood from a grid to arbitrary graph edges. That better matches agent organizations, where neighborhoods mean parent-child relationships, task regions, shared tools, shared budgets, or deadlines.

Swarm systems and stigmergy coordinate through local interactions and environmental traces. They are related because global coordination emerges without a central plan, but they are not equivalent to CA because the update surface may be continuous, probabilistic, or environment-mediated.

Cloud schedulers allocate infrastructure resources. Kubernetes kube-scheduler assigns pods to nodes; the Kubernetes Scheduling Framework allows scheduler plugins; AWS EKS provides managed Kubernetes; AWS CDK defines infrastructure using code; Ray actors provide stateful distributed workers. Those systems are substrates here, not replacements for the CA layer.

Agent orchestration differs from batch job scheduling because agents can spawn helpers, request verification, merge partial results, throttle branches, escalate failures, and change roles based on quality signals. The unit being coordinated is partly epistemic: confidence, verification debt, duplicate effort, and tool health matter alongside load and queue depth.

## Source Notes

1. John von Neumann, *Theory of Self-Reproducing Automata*, 1966.
2. John Conway's Game of Life, described by Martin Gardner in Scientific American, 1970.
3. Stephen Wolfram, *A New Kind of Science*, 2002.
4. Harold Abelson et al., *Amorphous Computing*, Communications of the ACM, 2000.
5. Eric Bonabeau, Marco Dorigo, and Guy Theraulaz, *Swarm Intelligence: From Natural to Artificial Systems*, 1999.
6. Zhang et al., *CA-JS: Cellular Automata Based Job Scheduling for Cloud Computing*, Wireless Personal Communications, 2019: https://link.springer.com/article/10.1007/s11277-019-06128-0
7. Moritz et al., *Ray: A Distributed Framework for Emerging AI Applications*, 2018: https://arxiv.org/abs/1712.05889
8. Ray actor documentation: https://docs.ray.io/en/latest/ray-core/actors.html
9. Kubernetes kube-scheduler documentation: https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/
10. Kubernetes Scheduling Framework documentation: https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/
11. AWS CDK documentation: https://docs.aws.amazon.com/cdk/
12. Amazon EKS documentation: https://docs.aws.amazon.com/eks/
13. Cellular-automata decentralized topology study: https://arxiv.org/html/2407.05048v1

## Why A CA-Inspired Layer May Help

Local rules can make common agent-team decisions cheaper and more robust than routing everything through a central planner. Pressure signals can diffuse work to nearby underloaded agents. Verification demand can recruit idle peers. Failure warnings can contain local tool problems before the whole organization wastes effort. Suppression signals can reduce runaway recursive branching. Merge readiness can coordinate sibling partials.

The central controller still matters. It should set budgets, deadlines, safety limits, identity, persistence, and audit boundaries. The hypothesis is narrower: many coordination moves inside those bounds can be local, testable, and interpretable.

## Research Questions

1. Can local rules reduce duplicate agent work?
2. Can verifier agents be recruited without centralized planning?
3. Can failure signals propagate fast enough to prevent cascading waste?
4. Can pressure diffusion improve load balance without reducing quality?
5. Can local throttling prevent runaway recursive spawning?
6. Are graph neighborhoods more useful than grid neighborhoods for agent teams?
7. Which global constraints still require a central controller?
8. What metrics reveal emergent coordination pathologies?
9. Does CA-inspired behavior remain interpretable after rules are composed?
10. Which parts would be useful in a real cloud agent platform?
