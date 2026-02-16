"""Reporting - report.json and run.log generation."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from domain.validation_engine import Severity, ValidationIssue


def ensure_output_dir(output_dir: Path) -> Path:
    """Create output directory if needed."""
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def write_report(
    output_dir: Path,
    issues: list[ValidationIssue],
    merge_info: dict[str, Any] | None = None,
    run_id: str | None = None,
) -> Path:
    """Write report.json with validation issues and optional merge info.

    Args:
        output_dir: Directory to write report.json.
        issues: List of validation issues.
        merge_info: Optional dict with merge decisions, mappings, etc.
        run_id: Optional run identifier.

    Returns:
        Path to report.json.
    """
    ensure_output_dir(output_dir)
    report_path = output_dir / "report.json"

    payload: dict[str, Any] = {
        "timestamp": datetime.now().isoformat(),
        "run_id": run_id,
        "issues": [i.to_dict() for i in issues],
        "issue_summary": {
            "error": sum(1 for i in issues if getattr(i, "severity", None) == Severity.ERROR),
            "warning": sum(1 for i in issues if getattr(i, "severity", None) == Severity.WARNING),
            "info": sum(1 for i in issues if getattr(i, "severity", None) == Severity.INFO),
        },
    }
    if merge_info:
        payload["merge"] = merge_info

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return report_path


def append_log(output_dir: Path, message: str, run_id: str | None = None) -> None:
    """Append a line to run.log."""
    ensure_output_dir(output_dir)
    log_path = output_dir / "run.log"
    ts = datetime.now().isoformat()
    line = f"[{ts}] {message}\n"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(line)
