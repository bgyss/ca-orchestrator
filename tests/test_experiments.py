from __future__ import annotations

from pathlib import Path

import pandas as pd

from ca_orchestrator.experiments import (
    parse_experiment_plan,
    run_baseline,
    run_experiments,
    seeds_for_size,
)
from ca_orchestrator.model import BenchmarkSize


def test_seed_pairing_uses_same_seed_set_for_smoke() -> None:
    assert seeds_for_size(BenchmarkSize.SMOKE) == [1000, 1001, 1002, 1003, 1004]


def test_run_outputs_include_required_files(tmp_path: Path) -> None:
    out = tmp_path / "baseline"
    run_baseline(out, size=BenchmarkSize.SMOKE, nodes=16)
    assert (out / "run_config.json").exists()
    assert (out / "raw_metrics.csv").exists()
    assert (out / "summary_by_policy.csv").exists()
    assert (out / "summary_by_workload.csv").exists()
    assert (out / "paired_comparisons.csv").exists()
    assert (out / "comparison_report.json").exists()
    assert (out / "charts").is_dir()
    config = (out / "run_config.json").read_text()
    assert "rule_parameters" in config


def test_baseline_result_loading(tmp_path: Path) -> None:
    out = tmp_path / "baseline"
    run_baseline(out, size=BenchmarkSize.SMOKE, nodes=16)
    df = pd.read_csv(out / "raw_metrics.csv")
    assert set(df["policy"]) == {"centralized_fifo", "centralized_priority", "random_decentralized"}
    assert set(df["workload"]) == {
        "research_tree",
        "software_build_swarm",
        "incident_response",
    }


def test_experiment_run_contains_candidate_metrics(tmp_path: Path) -> None:
    out = tmp_path / "experiments"
    run_experiments(out, size=BenchmarkSize.SMOKE, nodes=16)
    raw = (out / "raw_metrics.csv").read_text()
    assert "all_rules_default_order" in raw
    assert "quality_adjusted_completion_rate" in raw
    assert (out / "experiment_summaries.csv").exists()


def test_experiment_plan_parsing() -> None:
    ids = parse_experiment_plan(Path("docs/experiment_plan.md"))
    assert "EXP-001-policy-ablation" in ids
    assert "EXP-008-async-staleness" in ids
