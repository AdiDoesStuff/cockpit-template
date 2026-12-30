"""Deterministic stop-rule and fallback enforcement helper (Part D #9)."""

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ALLOWED_MODES: frozenset[str] = frozenset({"guided", "gated", "auto"})
DEFAULT_STATE_FILE = Path(".task-state.json")
MAX_CONSECUTIVE_RETRIES = 3
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_HALT = 2


def _validate_mode(mode: Any) -> str:
    if not isinstance(mode, str) or not mode.strip():
        raise ValueError("'mode' must be a non-empty string")
    clean = mode.strip().lower()
    if clean not in ALLOWED_MODES:
        allowed = ", ".join(sorted(ALLOWED_MODES))
        raise ValueError(f"'mode' must be one of: {allowed} (got {mode!r})")
    return clean


def _validate_state(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise TypeError("Task state must be a JSON object")

    state = dict(data)
    mode = state.get("mode", "gated")
    state["mode"] = _validate_mode(mode)

    retry_count = state.get("retry_count", {})
    if not isinstance(retry_count, dict):
        raise TypeError(
            "'retry_count' must be a JSON object mapping check names to ints"
        )
    clean_retries: dict[str, int] = {}
    for key, value in retry_count.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("'retry_count' keys must be non-empty strings")
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(
                f"'retry_count[{key!r}]' must be a non-negative integer"
            )
        clean_retries[key.strip()] = value
    state["retry_count"] = clean_retries

    fallback_agent = state.get("fallback_agent", None)
    if fallback_agent is not None:
        if not isinstance(fallback_agent, str) or not fallback_agent.strip():
            raise ValueError("'fallback_agent' must be null or a non-empty string")
        state["fallback_agent"] = fallback_agent.strip().lower()
    else:
        state["fallback_agent"] = None

    return state


def default_state(mode: str = "gated") -> dict[str, Any]:
    """Return a clean initial task state."""
    return {
        "mode": _validate_mode(mode),
        "retry_count": {},
        "fallback_agent": None,
    }


def load_state(state_file: Path) -> dict[str, Any]:
    """Load and validate task state JSON from disk. Fail closed if malformed."""
    if not state_file.exists():
        return default_state()

    raw = state_file.read_text(encoding="utf-8-sig")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON in {state_file}: {exc}") from exc

    return _validate_state(parsed)


def save_state(state_file: Path, state: dict[str, Any]) -> None:
    """Atomically write validated task state JSON using a temp file and replace."""
    clean_state = _validate_state(state)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(clean_state, indent=2, ensure_ascii=False) + "\n"

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=state_file.parent,
            prefix=f".{state_file.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(payload)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, state_file)
    except BaseException:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def record_check_result(
    state: dict[str, Any], check: str, passed: bool
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Record a check outcome and enforce the 3x consecutive failure halt rule."""
    if not isinstance(check, str) or not check.strip():
        raise ValueError("'check' must be a non-empty string")
    clean_check = check.strip()
    new_state = _validate_state(state)
    retries = dict(new_state["retry_count"])

    if passed:
        retries[clean_check] = 0
        new_state["retry_count"] = retries
        return new_state, {
            "action": "continue",
            "mode": new_state["mode"],
            "check": clean_check,
            "retry_count": 0,
        }

    count = retries.get(clean_check, 0) + 1
    retries[clean_check] = count
    new_state["retry_count"] = retries

    if count >= MAX_CONSECUTIVE_RETRIES:
        return new_state, {
            "action": "halt",
            "mode": new_state["mode"],
            "check": clean_check,
            "retry_count": count,
            "reason": (
                f"Check '{clean_check}' failed {count} consecutive times "
                f"(cap: {MAX_CONSECUTIVE_RETRIES})"
            ),
        }

    return new_state, {
        "action": "continue",
        "mode": new_state["mode"],
        "check": clean_check,
        "retry_count": count,
    }


def record_fallback(
    state: dict[str, Any], fallback_agent: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Record a fallback agent and force Auto -> Gated for OpenCode."""
    if not isinstance(fallback_agent, str) or not fallback_agent.strip():
        raise ValueError("'fallback_agent' must be a non-empty string")
    clean_agent = fallback_agent.strip().lower()
    new_state = _validate_state(state)
    new_state["fallback_agent"] = clean_agent

    if new_state["mode"] == "auto" and clean_agent == "opencode":
        new_state["mode"] = "gated"
        return new_state, {
            "action": "downgrade",
            "mode": "gated",
            "fallback_agent": clean_agent,
            "reason": "OpenCode fallback forces downgrade from auto to gated",
        }

    return new_state, {
        "action": "continue",
        "mode": new_state["mode"],
        "fallback_agent": clean_agent,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Enforce 3x retry cap and OpenCode Auto->Gated downgrade rules."
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=DEFAULT_STATE_FILE,
        help=f"Path to task state JSON file (default: {DEFAULT_STATE_FILE}).",
    )
    parser.add_argument(
        "--mode",
        help="Optional autonomy mode to set before evaluating rules (guided, gated, auto).",
    )
    parser.add_argument("--check", help="Check name for recording pass/fail result.")
    parser.add_argument(
        "--result",
        choices=("pass", "fail"),
        help="Outcome for --check ('pass' or 'fail').",
    )
    parser.add_argument(
        "--fallback-agent",
        help="Fallback agent name (e.g. 'opencode').",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for deterministic stop-rule and fallback enforcement."""
    parser = _build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))

    if (args.check is None) != (args.result is None):
        print("Error: --check and --result must be provided together", file=sys.stderr)
        return EXIT_ERROR

    try:
        state = load_state(args.state_file)
        if args.mode is not None:
            state["mode"] = _validate_mode(args.mode)

        decision: dict[str, Any] = {
            "action": "continue",
            "mode": state["mode"],
        }

        if args.fallback_agent is not None:
            state, decision = record_fallback(state, args.fallback_agent)

        if args.check is not None and args.result is not None:
            state, check_decision = record_check_result(
                state, args.check, args.result == "pass"
            )
            if check_decision["action"] == "halt" or decision["action"] == "continue":
                decision = check_decision

        save_state(args.state_file, state)
    except (OSError, TypeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    print(json.dumps(decision))
    return EXIT_HALT if decision["action"] == "halt" else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
