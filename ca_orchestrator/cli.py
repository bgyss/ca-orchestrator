"""Command-line interface."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ca_orchestrator.baselines import BASELINES, run_baseline
from ca_orchestrator.metrics import write_run_json, write_summary_csv, write_summary_json
from ca_orchestrator.rules import RULES
from ca_orchestrator.simulator import run_simulation
from ca_orchestrator.visualization import write_svg_line_chart
from ca_orchestrator.workloads import WORKLOADS

app = typer.Typer(help="CA-inspired orchestration simulator.")
console = Console()
SIMULATION_OUT = typer.Option(Path("runs/simulation.json"))
BENCHMARK_OUT = typer.Option(Path("runs/benchmark_research_tree"))


@app.command()
def simulate(
    workload: str = typer.Option("research_tree", help=f"One of: {', '.join(WORKLOADS)}"),
    rule: str = typer.Option("composed", help=f"One of: {', '.join(RULES)}"),
    nodes: int = typer.Option(32, min=2),
    ticks: int = typer.Option(100, min=1),
    seed: int = typer.Option(42),
    out: Path = SIMULATION_OUT,
    mode: str = typer.Option("sync", help="sync or async"),
) -> None:
    """Run one local simulation."""
    result = run_simulation(
        workload=workload,
        rule=rule,
        nodes=nodes,
        ticks=ticks,
        seed=seed,
        mode=mode,
    )
    write_run_json(result, out)
    console.print(f"Wrote {out}")
    console.print(result.final.model_dump())


@app.command()
def benchmark(
    workload: str = typer.Option("research_tree", help=f"One of: {', '.join(WORKLOADS)}"),
    nodes: int = typer.Option(64, min=2),
    ticks: int = typer.Option(250, min=1),
    seeds: int = typer.Option(10, min=1),
    out: Path = BENCHMARK_OUT,
) -> None:
    """Compare baselines and CA-inspired policies."""
    policies = [
        "centralized_fifo",
        "centralized_priority",
        "random_decentralized",
        "pressure_diffusion",
        "verification_recruitment",
        "composed",
    ]
    results = []
    for seed in range(seeds):
        for policy in policies:
            if policy in BASELINES:
                result = run_baseline(
                    workload=workload,
                    baseline=policy,
                    nodes=nodes,
                    ticks=ticks,
                    seed=seed,
                )
            else:
                result = run_simulation(
                    workload=workload,
                    rule=policy,
                    nodes=nodes,
                    ticks=ticks,
                    seed=seed,
                )
            results.append(result)
    write_summary_csv(results, out / "summary.csv")
    write_summary_json(results, out / "summary.json")
    for metric in ("completion_rate", "quality_score", "load_imbalance"):
        write_svg_line_chart(results[: min(len(results), 18)], metric, out / f"{metric}.svg")
    table = Table("policy", "completion", "quality", "cost")
    for result in results[-len(policies) :]:
        table.add_row(
            result.policy,
            f"{result.final.completion_rate:.2f}",
            f"{result.final.quality_score:.2f}",
            f"{result.final.cost_spent:.2f}",
        )
    console.print(table)
    console.print(f"Wrote benchmark outputs to {out}")


@app.command("run-runtime")
def run_runtime(
    workload: str = typer.Option("research_tree", help=f"One of: {', '.join(WORKLOADS)}"),
    nodes: int = typer.Option(8, min=2),
    seed: int = typer.Option(42),
    steps: int = typer.Option(5, min=1),
) -> None:
    """Run the mock local runtime without external services."""
    from ca_orchestrator.runtime.controller import RuntimeController
    from ca_orchestrator.runtime.event_bus import InMemoryEventBus
    from ca_orchestrator.runtime.state_store import MemoryStateStore
    from ca_orchestrator.runtime.worker import AgentWorker

    spec = WORKLOADS[workload](nodes, seed)
    bus = InMemoryEventBus()
    store = MemoryStateStore()
    controller = RuntimeController(bus, store)
    worker = AgentWorker(bus, store)
    controller.submit(spec.nodes)
    for _ in range(steps):
        worker.step()
    console.print(controller.status())


# Performance experiment subcommands.
from typing import Annotated

from ca_orchestrator.analysis import analyze_run
from ca_orchestrator.experiments import run_baseline as run_experiment_baseline
from ca_orchestrator.experiments import run_experiments
from ca_orchestrator.model import BenchmarkSize
from ca_orchestrator.workloads import workload_names

experiment_app = typer.Typer(help="Run and analyze preregistered experiments.")
app.add_typer(experiment_app, name="experiment")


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
    console.print(f"Wrote experiment run to {out}")


@experiment_app.command("analyze")
def experiment_analyze(
    run_dir: Annotated[Path, typer.Option()] = Path("runs/experiments/latest"),
    baseline_dir: Annotated[Path, typer.Option()] = Path("runs/baselines/latest"),
    out: Annotated[Path, typer.Option()] = Path("docs/performance_findings.md"),
) -> None:
    analyze_run(run_dir, baseline_dir, out)
    console.print(f"Wrote findings to {out}")


@app.command("experiment-baseline")
def experiment_baseline(
    out: Annotated[Path, typer.Option()] = Path("runs/baselines/latest"),
    size: Annotated[BenchmarkSize, typer.Option()] = BenchmarkSize.SMOKE,
    nodes: Annotated[int, typer.Option()] = 64,
) -> None:
    run_experiment_baseline(out, size=size, nodes=nodes)
    console.print(f"Wrote experiment baseline to {out}")


@app.command("workloads")
def list_workloads() -> None:
    for name in workload_names():
        console.print(name)
