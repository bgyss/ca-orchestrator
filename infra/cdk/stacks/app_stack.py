from aws_cdk import Stack
from aws_cdk import aws_eks as eks
from constructs import Construct


class CaOrchestratorAppStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        cluster: eks.ICluster,
        **kwargs: object,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        cluster.add_manifest(
            "Namespace",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": "ca-orchestrator"},
            },
        )
