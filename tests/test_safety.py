import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools.safety import downgrade_reasons

TEMPLATE_PATH = REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "issue-spec.md"

SAFETY_BOX_LABELS = (
    "Touches auth, sessions or cryptographic keys",
    "Touches secrets, env variable schemas or API credentials",
    "Deletes persistent data, drops schemas or runs migrations",
    "Adds or updates dependencies",
    "Modifies CI/CD workflows or repository configuration",
)

AUTONOMY_BOX_LABELS = (
    "Guided (approve spec, plan, each milestone, merge)",
    "Gated (approve spec, plan, merge) [DEFAULT]",
    "Auto (approve spec, merge; sandboxed)",
)

GOAL_PLACEHOLDER = "_1-3 sentences: desired outcome and context_"

SENSITIVE_PHRASES = (
    "passwords",
    "API keys",
    "authorization",
    "tokens",
    "credentials",
    "deletes",
    "migrations",
    "upgrade ruff",
)

CATEGORY_CASES = (
    (
        "auth/session/crypto",
        "Add OAuth login",
        "Handle JWT session tokens",
        ["auth"],
    ),
    (
        "secrets/credentials",
        "Update env var schemas",
        "Rotate API keys and passwords",
        ["secrets"],
    ),
    (
        "data deletion/db",
        "Run database migrations",
        "Drop table and delete stale records",
        ["migration"],
    ),
    (
        "dependencies",
        "Update project dependencies",
        "Bump pytest in pyproject.toml",
        ["dependencies"],
    ),
    (
        "CI/workflows",
        "Update CI workflow",
        "Modify GitHub Actions and repository configuration",
        ["ci"],
    ),
)

PLAIN_ENGLISH_CASES = (
    ("Change the login flow", "auth/session/crypto"),
    ("Wipe all user records on reset", "data deletion/db"),
    ("Remove the users table", "data deletion/db"),
    ("Add the requests library", "dependencies"),
    ("Edit a GitHub Action", "CI/workflows"),
)


def read_template() -> str:
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def tick_box(template: str, label: str) -> str:
    unchecked = f"- [ ] {label}"
    checked = f"- [x] {label}"
    assert unchecked in template
    return template.replace(unchecked, checked, 1)


def run_safety_cli(stdin_text: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tools.safety"],
        input=stdin_text,
        text=True,
        capture_output=True,
        cwd=REPO_ROOT,
        check=False,
    )


def resolve_effective_mode(
    requested_mode: str,
    classifier_exit_code: int,
    classifier_stdout: str,
    *,
    agent: str = "agy",
) -> str:
    """Mirror scripts/task.ps1 fail-closed mode resolution and OpenCode auto exclusion."""
    mode = requested_mode.lower()
    if agent.lower() == "opencode" and mode == "auto":
        return "gated"
    if mode != "auto":
        return mode
    if classifier_exit_code != 0 or not classifier_stdout.strip():
        return "gated"
    try:
        raw_reasons = json.loads(classifier_stdout)
    except ValueError:
        return "gated"
    if not isinstance(raw_reasons, list):
        return "gated"
    parsed = [str(r) for r in raw_reasons if str(r).strip()]
    return "gated" if parsed else "auto"


def test_blank_template_has_no_downgrade_reasons() -> None:
    assert downgrade_reasons("", read_template(), []) == []


@pytest.mark.parametrize("label", SAFETY_BOX_LABELS)
def test_ticked_safety_box_produces_downgrade_reason(label: str) -> None:
    body = tick_box(read_template(), label)

    assert downgrade_reasons("", body, [])


@pytest.mark.parametrize("label", AUTONOMY_BOX_LABELS)
def test_ticked_autonomy_mode_box_produces_no_downgrade_reason(label: str) -> None:
    body = tick_box(read_template(), label)

    assert downgrade_reasons("", body, []) == []


@pytest.mark.parametrize("phrase", SENSITIVE_PHRASES)
@pytest.mark.parametrize("location", ("goal", "body", "title", "labels"))
def test_sensitive_phrase_produces_downgrade_reason(phrase: str, location: str) -> None:
    title = ""
    body = ""
    labels: list[str] = []

    if location == "goal":
        body = read_template().replace(GOAL_PLACEHOLDER, phrase)
    elif location == "body":
        body = phrase
    elif location == "title":
        title = phrase
    else:
        labels = [phrase]

    assert downgrade_reasons(title, body, labels)


def test_benign_issue_has_no_downgrade_reasons() -> None:
    title = "Document the quickstart example"
    body = (
        "### Goal\n"
        "Add a short hello-world example to the README.\n\n"
        "### Context and References\n"
        "- Explain how new contributors can run the demo.\n"
    )
    labels = ["documentation", "good first issue"]

    assert downgrade_reasons(title, body, labels) == []


def test_cli_clean_task_returns_empty_list_and_zero_exit() -> None:
    payload = json.dumps(
        {
            "title": "Document the quickstart example",
            "body": "Add a short hello-world example to the README.",
            "labels": ["documentation"],
        }
    )
    proc = run_safety_cli(payload)

    assert proc.returncode == 0
    assert json.loads(proc.stdout) == []


@pytest.mark.parametrize(
    ("expected_category", "title", "body", "labels"), CATEGORY_CASES
)
def test_each_safety_category_individually(
    expected_category: str, title: str, body: str, labels: list[str]
) -> None:
    assert expected_category in downgrade_reasons(title, "", [])
    assert expected_category in downgrade_reasons("", body, [])
    assert expected_category in downgrade_reasons("", "", labels)


@pytest.mark.parametrize(("title", "expected_category"), PLAIN_ENGLISH_CASES)
def test_plain_english_title_triggers_downgrade(
    title: str, expected_category: str
) -> None:
    reasons = downgrade_reasons(title, "", [])

    assert reasons
    assert expected_category in reasons


def test_multiple_triggers_return_all_matching_reasons() -> None:
    payload = json.dumps(
        {
            "title": "Add OAuth login and rotate API keys",
            "body": (
                "Run database migrations to drop table old_users, "
                "bump ruff in pyproject.toml, and update GitHub Actions workflow."
            ),
            "labels": ["security"],
        }
    )
    proc = run_safety_cli(payload)

    assert proc.returncode == 0
    reasons = json.loads(proc.stdout)
    assert set(reasons) == {
        "auth/session/crypto",
        "secrets/credentials",
        "data deletion/db",
        "dependencies",
        "CI/workflows",
    }


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   \n  ",
        "{not valid json",
        "[]",
        '"just a string"',
        "{}",
        json.dumps({"title": "Only title"}),
        json.dumps({"title": "x", "body": "y", "labels": "not-a-list"}),
    ],
)
def test_cli_invalid_or_missing_structure_exits_nonzero(bad_input: str) -> None:
    proc = run_safety_cli(bad_input)

    assert proc.returncode != 0


def test_decision_auto_retained_only_for_clean_non_opencode() -> None:
    clean_proc = run_safety_cli(
        json.dumps(
            {
                "title": "Refactor helper formatting",
                "body": "Clean up docstrings in utils.",
                "labels": ["cleanup"],
            }
        )
    )
    assert (
        resolve_effective_mode(
            "auto", clean_proc.returncode, clean_proc.stdout, agent="agy"
        )
        == "auto"
    )
    assert (
        resolve_effective_mode(
            "auto", clean_proc.returncode, clean_proc.stdout, agent="opencode"
        )
        == "gated"
    )


def test_decision_forces_gated_on_trigger_or_classifier_error() -> None:
    triggered_proc = run_safety_cli(
        json.dumps(
            {
                "title": "Add JWT authentication",
                "body": "Protect admin endpoints.",
                "labels": [],
            }
        )
    )
    assert (
        resolve_effective_mode(
            "auto", triggered_proc.returncode, triggered_proc.stdout, agent="agy"
        )
        == "gated"
    )

    error_proc = run_safety_cli("{bad json")
    assert (
        resolve_effective_mode(
            "auto", error_proc.returncode, error_proc.stdout, agent="agy"
        )
        == "gated"
    )
    assert resolve_effective_mode("auto", 0, "", agent="agy") == "gated"
    assert resolve_effective_mode("auto", 0, "not-json", agent="agy") == "gated"
