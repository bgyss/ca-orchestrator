#!/usr/bin/env python3
from aws_cdk import App
from stacks.app_stack import CaOrchestratorAppStack
from stacks.eks_stack import CaOrchestratorEksStack
from stacks.network_stack import CaOrchestratorNetworkStack

app = App()
network = CaOrchestratorNetworkStack(app, "CaOrchestratorNetwork")
eks = CaOrchestratorEksStack(app, "CaOrchestratorEks", vpc=network.vpc)
CaOrchestratorAppStack(app, "CaOrchestratorApp", cluster=eks.cluster)
app.synth()
