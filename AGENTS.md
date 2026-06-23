# Repository Guidelines

## Project Structure & Module Organization

This repository is currently goal-first: `docs/goals/ca_agent_orchestration_aws_goal_prompt.md` is the source of truth for the planned prototype. The intended package is `ca_orchestrator/`, with modules such as `model.py`, `rules.py`, `simulator.py`, `workloads.py`, `baselines.py`, `metrics.py`, and `cli.py`. Keep tests in `tests/`, examples in `examples/`, generated outputs in `runs/`, deployment assets in `infra/cdk/` and `infra/k8s/`, and design notes in `docs/`.

## Toolchain & Development Commands

Use `mise` for local tool versions and Nix for reproducible shells. Run `mise install` for `.mise.toml` tools, or `nix develop` for the flake dev shell. After `pyproject.toml` exists, use:

- `uv run pytest` to run the test suite.
- `uv run ruff check .` to lint Python code.
- `uv run mypy ca_orchestrator` to type-check public APIs.
- `uv run ca-orchestrator simulate --help` to inspect the simulation CLI.
- `uv run ca-orchestrator benchmark --help` to inspect benchmark options.
- `nix develop -c uv run pytest` to run tests inside the Nix shell.
- `cd infra/cdk && uv run cdk synth` to validate AWS CDK output without deploying once CDK files exist.

Keep `.mise.toml` and `flake.nix` aligned when adding developer tools.

## Coding Style & Naming Conventions

Use typed Python with small, explicit modules. Prefer Pydantic models for config/state, enums for state machines, and deterministic functions for rule policies. Use `snake_case` for modules, functions, variables, workloads, and CLI options. Use `PascalCase` for classes and enums. Keep simulation logic separate from runtime and AWS code.

## Testing Guidelines

Use `pytest`. Name tests `test_*.py` and mirror package modules, for example `tests/test_rules.py` for `ca_orchestrator/rules.py`. Cover state transitions, local rules, deterministic seeded runs, metrics export, and workload/baseline comparisons. Avoid tests requiring paid APIs, cloud credentials, or live AWS.

## Commit & Pull Request Guidelines

This repository has no committed history yet, so use concise imperative messages such as `Add simulator state model` or Conventional Commits such as `feat: add pressure diffusion rule`. Pull requests should describe the goal phase, list validation commands, link related notes, and include sample output paths for generated metrics or charts.

## Security & Configuration Tips

Never commit AWS credentials, API keys, or generated cloud secrets. Real LLM calls must remain optional; default workflows should use simulated or mock agents. Keep AWS deployment disabled by default and use CDK synthesis before any manual deploy.
