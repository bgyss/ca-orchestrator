from __future__ import annotations

from ca_orchestrator.rules import BASELINE_POLICIES


def baseline_policy_names() -> list[str]:
    return list(BASELINE_POLICIES)
