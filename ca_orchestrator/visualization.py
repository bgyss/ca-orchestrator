"""Small dependency-free SVG charts for benchmark outputs."""

from __future__ import annotations

from pathlib import Path

from ca_orchestrator.metrics import RunResult


def write_svg_line_chart(results: list[RunResult], metric: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    width = 720
    height = 320
    margin = 36
    max_tick = max((point.tick for result in results for point in result.series), default=1)
    values = [float(getattr(point, metric)) for result in results for point in result.series]
    max_value = max(values, default=1.0) or 1.0
    colors = ["#2563eb", "#16a34a", "#dc2626", "#9333ea", "#ea580c", "#0891b2"]
    parts = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
            f'height="{height}" viewBox="0 0 {width} {height}">'
        ),
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{margin}" y="22" font-family="sans-serif" font-size="16">{metric}</text>',
    ]
    for idx, result in enumerate(results):
        points = []
        for point in result.series:
            x = margin + (width - 2 * margin) * point.tick / max(1, max_tick)
            y = height - margin - (height - 2 * margin) * float(getattr(point, metric)) / max_value
            points.append(f"{x:.1f},{y:.1f}")
        parts.append(
            f'<polyline fill="none" stroke="{colors[idx % len(colors)]}" stroke-width="2" '
            f'points="{" ".join(points)}"/>'
        )
        parts.append(
            f'<text x="{width - 220}" y="{42 + idx * 18}" font-family="sans-serif" '
            f'font-size="12" fill="{colors[idx % len(colors)]}">'
            f"{result.policy}/seed{result.seed}</text>"
        )
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")
