"""Deterministic changed-files safety downgrade check.

Inspects changed file paths against protected repository categories and prints
a deduplicated JSON array of human-readable downgrade reasons to stdout.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Iterable, Sequence

LOCKFILES = frozenset(
    {
        "uv.lock",
        "poetry.lock",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "Cargo.lock",
    }
)


def _normalize_path(path: str) -> str:
    """Normalize a repository-relative path to POSIX separators without leading ./."""
    normalized = path.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def _is_test_file(normalized: str) -> bool:
    """Return True if a normalized path matches test file conventions."""
    parts = normalized.split("/")
    name = parts[-1]
    return (
        (parts[0] == "tests" and len(parts) > 1)
        or (name.startswith("test_") and name.endswith(".py"))
        or name.endswith("_test.py")
    )


def _file_reasons(path: str, base_files: frozenset[str]) -> list[str]:
    """Return all downgrade reasons triggered by a single changed file path."""
    normalized = _normalize_path(path)
    if not normalized:
        return []

    parts = normalized.split("/")
    name = parts[-1]
    reasons: list[str] = []

    if parts[0] == ".github" and len(parts) > 1:
        reasons.append("CI/workflows (.github/**)")
    if name in LOCKFILES:
        reasons.append(f"lockfile ({name})")
    if name == "pyproject.toml":
        reasons.append("project config (pyproject.toml)")
    if name.startswith(".env"):
        reasons.append("env/secrets (.env*)")
    if "migrations" in parts[:-1]:
        reasons.append("database migrations (migrations/**)")
    if name == "justfile":
        reasons.append("task runner (justfile)")
    if parts[0] == "tools" and len(parts) > 1:
        reasons.append("cockpit tooling (tools/**)")
    if name == "AGENTS.md":
        reasons.append("agent rules (AGENTS.md)")
    if normalized in base_files and _is_test_file(normalized):
        reasons.append("existing test file modified")

    return reasons


def downgrade_reasons(
    changed_files: Iterable[str],
    base_files: Iterable[str] = (),
) -> list[str]:
    """Return deduplicated downgrade reasons for changed files in order."""
    normalized_base = frozenset(_normalize_path(p) for p in base_files if p.strip())
    reasons: list[str] = []
    seen: set[str] = set()

    for path in changed_files:
        for reason in _file_reasons(path, normalized_base):
            if reason not in seen:
                seen.add(reason)
                reasons.append(reason)

    return reasons


def _run_git(args: Sequence[str]) -> str:
    """Run a git command and return stdout, raising RuntimeError on failure."""
    cmd = ["git", *args]
    try:
        proc = subprocess.run(
            cmd,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise RuntimeError(f"Failed to execute {' '.join(cmd)}: {exc}") from exc

    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or "unknown error"
        raise RuntimeError(f"git command failed ({' '.join(cmd)}): {detail}")

    return proc.stdout


def _collect_git_files(base: str) -> tuple[list[str], list[str]]:
    """Collect changed files and base-tracked files using git merge-base."""
    merge_base = _run_git(["merge-base", base, "HEAD"]).strip()
    changed_output = _run_git(["diff", "--name-only", merge_base, "HEAD"])
    base_output = _run_git(["ls-tree", "-r", "--name-only", merge_base])
    changed_files = [line for line in changed_output.splitlines() if line.strip()]
    base_files = [line for line in base_output.splitlines() if line.strip()]
    return changed_files, base_files


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check changed file paths for safety downgrade categories.",
    )
    parser.add_argument(
        "--base",
        default="origin/main",
        help="Base git ref to compare against (default: origin/main).",
    )
    parser.add_argument(
        "--files",
        nargs="*",
        default=None,
        help="Explicit list of changed file paths to check instead of running git.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 when any sensitive path matches; 0 otherwise.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.files is not None:
        changed_files = list(args.files)
        base_files: list[str] = []
    else:
        try:
            changed_files, base_files = _collect_git_files(args.base)
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    reasons = downgrade_reasons(changed_files, base_files)
    print(json.dumps(reasons))
    return 1 if args.strict and reasons else 0


if __name__ == "__main__":
    raise SystemExit(main())
