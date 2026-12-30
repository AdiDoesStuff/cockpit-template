"""Structured JSONL task-run logger (Part D #8)."""

import argparse
import json
import math
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ALLOWED_MODES: frozenset[str] = frozenset({"guided", "gated", "auto"})
DEFAULT_LOG_FILE = Path(".task-runs.jsonl")


def _require_non_empty(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{name}' must be a non-empty string")
    return value.strip()


def build_record(
    *,
    issue: str,
    category: str,
    mode: str,
    rescues: int,
    elapsed_time: float,
    result: str,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Validate inputs and construct a structured task-run record."""
    clean_issue = _require_non_empty("issue", issue)
    clean_category = _require_non_empty("category", category)
    clean_mode = _require_non_empty("mode", mode).lower()
    if clean_mode not in ALLOWED_MODES:
        allowed = ", ".join(sorted(ALLOWED_MODES))
        raise ValueError(f"'mode' must be one of: {allowed} (got {mode!r})")

    if isinstance(rescues, bool) or not isinstance(rescues, int) or rescues < 0:
        raise ValueError("'rescues' must be a non-negative integer")

    if (
        isinstance(elapsed_time, bool)
        or not isinstance(elapsed_time, (int, float))
        or not math.isfinite(elapsed_time)
        or elapsed_time < 0
    ):
        raise ValueError("'elapsed_time' must be a non-negative finite number")

    clean_result = _require_non_empty("result", result)
    clean_timestamp = (
        datetime.now(UTC).isoformat()
        if timestamp is None
        else _require_non_empty("timestamp", timestamp)
    )

    return {
        "timestamp": clean_timestamp,
        "issue": clean_issue,
        "category": clean_category,
        "mode": clean_mode,
        "rescues": rescues,
        "elapsed_time": float(elapsed_time),
        "result": clean_result,
    }


def append_record(log_file: Path, record: dict[str, Any]) -> None:
    """Append a single JSON record as one line to log_file."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(line)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Append a structured JSONL record for a task run."
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        default=DEFAULT_LOG_FILE,
        help=f"Path to JSONL log file (default: {DEFAULT_LOG_FILE}).",
    )
    parser.add_argument("--issue", required=True, help="Issue number or identifier.")
    parser.add_argument("--category", required=True, help="Task category.")
    parser.add_argument(
        "--mode",
        required=True,
        help="Autonomy mode: guided, gated, or auto.",
    )
    parser.add_argument(
        "--rescues",
        required=True,
        type=int,
        help="Number of rescues during the run (>= 0).",
    )
    parser.add_argument(
        "--elapsed-time",
        required=True,
        type=float,
        help="Elapsed time in seconds (>= 0).",
    )
    parser.add_argument("--result", required=True, help="Run outcome/result.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for appending a task-run JSONL record."""
    parser = _build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))

    try:
        record = build_record(
            issue=args.issue,
            category=args.category,
            mode=args.mode,
            rescues=args.rescues,
            elapsed_time=args.elapsed_time,
            result=args.result,
        )
        append_record(args.log_file, record)
    except (OSError, TypeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(record))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
