# AWS Deployment Path

The AWS path is intentionally disabled by default. Do not deploy automatically.

Target architecture:

- Amazon EKS for Kubernetes control plane management;
- controller deployment;
- worker deployment;
- Redis or Valkey-compatible state/event layer;
- metrics service;
- optional Ray cluster for stateful workers.

Validation command:

```zsh
cd infra/cdk
uv run cdk synth
```

The CDK skeleton defines a local app entrypoint and stack placeholders. The Kubernetes manifests under `infra/k8s/` provide a namespace, controller deployment, worker deployment, service, config map, and HPA. They are suitable for review and adaptation, not production deployment.

Production hardening still needs:

- IAM least privilege;
- private networking;
- secrets management;
- persistent state;
- rollout strategy;
- observability stack;
- cost controls;
- workload identity;
- image build and vulnerability scanning.
