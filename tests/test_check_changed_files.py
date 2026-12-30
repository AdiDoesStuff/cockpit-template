import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools.check_changed_files import downgrade_reasons

SCRIPT_PATH = REPO_ROOT / "tools" / "check_changed_files.py"

CLEAN_FILES = [
    "src/app.py",
    "docs/notes.md",
    "README.md",
]

SENSITIVE_CASES = [
    (".github/workflows/ci.yml", "CI/workflows"),
    (".github/ISSUE_TEMPLATE/issue-spec.md", "CI/workflows"),
    ("uv.lock", "uv.lock"),
    ("poetry.lock", "poetry.lock"),
    ("package-lock.json", "package-lock.json"),
    ("pnpm-lock.yaml", "pnpm-lock.yaml"),
    ("yarn.lock", "yarn.lock"),
    ("Cargo.lock", "Cargo.lock"),
    ("pyproject.toml", "pyproject.toml"),
    (".env", ".env"),
    (".env.local", ".env"),
    ("services/api/.env.production", ".env"),
    ("migrations/0001_init.sql", "migrations"),
    ("services/api/migrations/0002_add_users.py", "migrations"),
    ("justfile", "justfile"),
    ("tools/safety.py", "tools"),
    ("AGENTS.md", "AGENTS.md"),
]


def run_checker_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        text=True,
        capture_output=True,
        cwd=REPO_ROOT,
        check=False,
    )


def test_clean_feature_files_return_empty_list() -> None:
    assert downgrade_reasons(CLEAN_FILES) == []


@pytest.mark.parametrize(("path", "expected_substring"), SENSITIVE_CASES)
def test_sensitive_category_triggers_reason(path: str, expected_substring: str) -> None:
    reasons = downgrade_reasons([path])

    assert reasons
    assert any(expected_substring in reason for reason in reasons)


def test_windows_separators_and_leading_dots_are_normalized() -> None:
    reasons = downgrade_reasons([".\\services\\api\\.env.local", ".\\tools\\x.py"])

    assert len(reasons) == 2


def test_reasons_are_deduplicated() -> None:
    reasons = downgrade_reasons(
        [
            ".github/workflows/ci.yml",
            ".github/CODEOWNERS",
            "migrations/001.sql",
            "app/migrations/002.sql",
        ]
    )

    assert len(reasons) == 2


@pytest.mark.parametrize(
    "test_path",
    [
        "tests/test_safety.py",
        "pkg/test_widget.py",
        "pkg/widget_test.py",
    ],
)
def test_existing_test_file_triggers_reason_but_new_test_file_does_not(
    test_path: str,
) -> None:
    assert downgrade_reasons([test_path], base_files=[test_path]) == [
        "existing test file modified"
    ]
    assert downgrade_reasons([test_path], base_files=[]) == []


def test_cli_strict_exits_zero_on_clean_files() -> None:
    proc = run_checker_cli("--files", *CLEAN_FILES, "--strict")

    assert proc.returncode == 0
    assert json.loads(proc.stdout) == []


def test_cli_strict_exits_one_on_sensitive_files() -> None:
    proc = run_checker_cli("--files", "justfile", "uv.lock", "--strict")

    assert proc.returncode == 1
    reasons = json.loads(proc.stdout)
    assert isinstance(reasons, list)
    assert len(reasons) == 2


def test_cli_without_strict_exits_zero_on_sensitive_files() -> None:
    proc = run_checker_cli("--files", "justfile")

    assert proc.returncode == 0
    reasons = json.loads(proc.stdout)
    assert len(reasons) == 1


def test_cli_invalid_git_base_exits_two() -> None:
    proc = run_checker_cli("--base", "refs/heads/does-not-exist-xyz")

    assert proc.returncode == 2
    assert proc.stderr.strip()
