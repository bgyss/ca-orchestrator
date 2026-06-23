# Kubernetes Scheduler Extension Study

## Recommendation

Keep the CA-inspired logic in the agent orchestration layer for now. A scheduler plugin may consume aggregate pressure signals later, but implementing one in the first prototype would overfit infrastructure placement before the agent-level behavior is validated.

## Layer Split

Agent orchestration should decide which branch verifies, delegates, suppresses, merges, or escalates. Kubernetes scheduling should decide which pod runs on which node, taking resource requests, affinity, taints, and cluster capacity into account.

## Could A Plugin Consume CA Signals?

Yes. A proof of concept could expose pressure or deadline signals as pod labels or an external score API. A scheduler scoring plugin could prefer nodes with available capacity for high-pressure agent groups. That would be useful only after the CA layer proves that its pressure metric predicts real resource urgency.

## Minimal Plugin Sketch

1. Controller writes aggregate orchestration pressure to pod labels or a side-channel.
2. Scheduler plugin reads the pressure value during scoring.
3. Plugin adjusts node scores without overriding hard scheduling constraints.
4. Metrics compare queue delay and cost against default scheduling.

This is a later study. The current prototype should validate local coordination first.
