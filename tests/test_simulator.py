from ca_orchestrator.simulator import run_simulation


def test_simulation_is_deterministic_for_seed() -> None:
    first = run_simulation(
        workload="research_tree", rule="composed", nodes=12, ticks=20, seed=7
    ).model_dump()
    second = run_simulation(
        workload="research_tree", rule="composed", nodes=12, ticks=20, seed=7
    ).model_dump()
    assert first == second


def test_async_simulation_runs() -> None:
    result = run_simulation(
        workload="software_build_swarm",
        rule="pressure_diffusion",
        nodes=10,
        ticks=5,
        seed=3,
        mode="async",
    )
    assert result.final.tick == 4
