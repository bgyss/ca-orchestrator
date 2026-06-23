from pathlib import Path

from ca_orchestrator.metrics import write_run_json, write_summary_csv
from ca_orchestrator.simulator import run_simulation


def test_metrics_export(tmp_path: Path) -> None:
    result = run_simulation(
        workload="incident_response",
        rule="composed",
        nodes=10,
        ticks=5,
        seed=2,
    )
    json_path = tmp_path / "run.json"
    csv_path = tmp_path / "summary.csv"
    write_run_json(result, json_path)
    write_summary_csv([result], csv_path)
    assert json_path.exists()
    assert csv_path.read_text(encoding="utf-8").startswith("workload,policy")
