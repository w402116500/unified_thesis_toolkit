from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path


def utc_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def load_json_if_exists(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def display_path(path: Path, base: Path) -> str:
    return os.path.relpath(path, base)


def build_report(run_dir: Path, display_base: Path | None = None) -> str:
    base = display_base or Path.cwd()
    quality = load_json_if_exists(run_dir / "quality_scan.json")
    strategy_summary = run_dir / "strategy_runs" / "strategy_summary.md"
    if not strategy_summary.exists():
        candidates = sorted((run_dir / "strategy_runs").glob("*/strategy_summary.md"))
        strategy_summary = candidates[-1] if candidates else strategy_summary
    lines = [
        "# Thesis Toolkit Run Report",
        "",
        f"- created_at: `{utc_now()}`",
        f"- run_dir: `{display_path(run_dir, base)}`",
    ]

    if quality:
        summary = quality.get("summary", {})
        lines.extend(
            [
                "",
                "## Local Quality Scan",
                "",
                f"- sections: `{summary.get('sections')}`",
                f"- average_quality_total: `{summary.get('average_quality_total')}`",
                f"- average_template_density: `{summary.get('average_template_density')}`",
                f"- average_sentence_std: `{summary.get('average_sentence_std')}`",
                f"- review_needed: `{summary.get('review_needed')}`",
                f"- rewrite_needed: `{summary.get('rewrite_needed')}`",
            ]
        )

    if strategy_summary.exists():
        lines.extend(
            [
                "",
                "## Strategy Summary",
                "",
                f"- source: `{display_path(strategy_summary, base)}`",
                "",
                strategy_summary.read_text(encoding="utf-8").strip(),
            ]
        )
    else:
        lines.extend(["", "## Strategy Summary", "", "- not generated"])

    return "\n".join(lines) + "\n"


def write_report(run_dir: Path, output: Path | None = None, display_base: Path | None = None) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    report_path = output or run_dir / "report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(build_report(run_dir, display_base=display_base), encoding="utf-8")
    return report_path
