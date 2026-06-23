from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ca_orchestrator.analysis import analyze_run
from ca_orchestrator.experiments import run_baseline, run_experiments
from ca_orchestrator.model import BenchmarkSize
from ca_orchestrator.rules import DEFAULT_CA_POLICY
from ca_orchestrator.simulator import simulate_run
from ca_orchestrator.workloads import workload_names

app = typer.Typer(help="CA-inspired agent orchestration simulator.")
experiment_app = typer.Typer(help="Run and analyze preregistered experiments.")
app.add_typer(experiment_app, name="experiment")


@app.command()
def simulate(
    workload: Annotated[str, typer.Option()] = "research_tree",
    rule: Annotated[str, typer.Option()] = DEFAULT_CA_POLICY,
    nodes: Annotated[int, typer.Option()] = 64,
    ticks: Annotated[int, typer.Option()] = 500,
    seed: Annotated[int, typer.Option()] = 42,
    out: Annotated[Path, typer.Option()] = Path("runs/simulation.json"),
) -> None:
    metric = simulate_run(workload, rule, seed, nodes, ticks)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(metric.model_dump_json(indent=2) + "\n")
    typer.echo(f"wrote {out}")


@app.command()
def benchmark(
    out: Annotated[Path, typer.Option()] = Path("runs/baselines/latest"),
    size: Annotated[BenchmarkSize, typer.Option()] = BenchmarkSize.SMOKE,
    nodes: Annotated[int, typer.Option()] = 64,
) -> None:
    run_baseline(out, size=size, nodes=nodes)
    typer.echo(f"wrote baseline benchmark to {out}")


@experiment_app.command("run")
def experiment_run(
    plan: Annotated[Path, typer.Option()] = Path("docs/experiment_plan.md"),
    out: Annotated[Path, typer.Option()] = Path("runs/experiments/latest"),
    size: Annotated[BenchmarkSize, typer.Option()] = BenchmarkSize.SMOKE,
    nodes: Annotated[int, typer.Option()] = 64,
) -> None:
    if not plan.exists():
        raise typer.BadParameter(f"plan does not exist: {plan}")
    run_experiments(out, size=size, nodes=nodes)
    typer.echo(f"wrote experiment run to {out}")


@experiment_app.command("analyze")
def experiment_analyze(
    run_dir: Annotated[Path, typer.Option()] = Path("runs/experiments/latest"),
    baseline_dir: Annotated[Path, typer.Option()] = Path("runs/baselines/latest"),
    out: Annotated[Path, typer.Option()] = Path("docs/performance_findings.md"),
) -> None:
    analyze_run(run_dir, baseline_dir, out)
    typer.echo(f"wrote findings to {out}")


@app.command("run-runtime")
def run_runtime() -> None:
    typer.echo("Runtime is intentionally stubbed for the simulation-first performance goal.")


@app.command("workloads")
def list_workloads() -> None:
    for name in workload_names():
        typer.echo(name)
