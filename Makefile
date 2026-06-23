.PHONY: test lint typecheck simulate benchmark docs cdk-synth

test:
	uv run pytest

lint:
	uv run ruff check .

typecheck:
	uv run mypy ca_orchestrator

simulate:
	uv run ca-orchestrator simulate --workload research_tree --rule composed --nodes 24 --ticks 80 --seed 42 --out runs/research_tree_seed42.json

benchmark:
	uv run ca-orchestrator benchmark --workload research_tree --nodes 32 --ticks 120 --seeds 3 --out runs/benchmark_research_tree

docs:
	@ls docs/*.md

cdk-synth:
	cd infra/cdk && uv run cdk synth
