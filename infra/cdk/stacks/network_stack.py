from aws_cdk import Stack
from aws_cdk import aws_ec2 as ec2
from constructs import Construct


class CaOrchestratorNetworkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs: object) -> None:
        super().__init__(scope, construct_id, **kwargs)
        self.vpc = ec2.Vpc(self, "Vpc", max_azs=2, nat_gateways=1)
