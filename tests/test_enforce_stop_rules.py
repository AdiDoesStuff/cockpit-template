import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools.enforce_stop_rules import EXIT_ERROR, EXIT_HALT, EXIT_OK, main


def test_retry_increment_and_reset(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_file = tmp_path / ".task-state.json"

    assert main(["--state-file", str(state_file), "--check", "pytest", "--result", "fail"]) == EXIT_OK
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "continue"
    assert out["retry_count"] == 1

    assert main(["--state-file", str(state_file), "--check", "pytest", "--result", "fail"]) == EXIT_OK
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "continue"
    assert out["retry_count"] == 2

    # Passing resets consecutive retry count for that check.
    assert main(["--state-file", str(state_file), "--check", "pytest", "--result", "pass"]) == EXIT_OK
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "continue"
    assert out["retry_count"] == 0

    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert saved["retry_count"]["pytest"] == 0


def test_halt_at_three_consecutive_failures(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_file = tmp_path / ".task-state.json"

    assert main(["--state-file", str(state_file), "--check", "ruff", "--result", "fail"]) == EXIT_OK
    capsys.readouterr()
    assert main(["--state-file", str(state_file), "--check", "ruff", "--result", "fail"]) == EXIT_OK
    capsys.readouterr()

    # 3rd consecutive failure must halt with non-zero exit code.
    code = main(["--state-file", str(state_file), "--check", "ruff", "--result", "fail"])
    assert code == EXIT_HALT
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "halt"
    assert out["retry_count"] == 3
    assert "reason" in out and "ruff" in out["reason"]


def test_retries_tracked_independently_per_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_file = tmp_path / ".task-state.json"

    for check in ("pytest", "ruff", "pytest", "mypy"):
        code = main(["--state-file", str(state_file), "--check", check, "--result", "fail"])
        assert code == EXIT_OK
        capsys.readouterr()

    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert saved["retry_count"] == {"pytest": 2, "ruff": 1, "mypy": 1}


def test_auto_downgrades_to_gated_on_opencode_fallback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_file = tmp_path / ".task-state.json"
    state_file.write_text(
        json.dumps({"mode": "auto", "retry_count": {}, "fallback_agent": None}),
        encoding="utf-8",
    )

    code = main(["--state-file", str(state_file), "--fallback-agent", "OpenCode"])
    assert code == EXIT_OK
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "downgrade"
    assert out["mode"] == "gated"
    assert "reason" in out

    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert saved["mode"] == "gated"
    assert saved["fallback_agent"] == "opencode"


@pytest.mark.parametrize("mode", ["guided", "gated"])
def test_no_downgrade_for_non_auto_modes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], mode: str
) -> None:
    state_file = tmp_path / ".task-state.json"
    state_file.write_text(
        json.dumps({"mode": mode, "retry_count": {}, "fallback_agent": None}),
        encoding="utf-8",
    )

    code = main(["--state-file", str(state_file), "--fallback-agent", "opencode"])
    assert code == EXIT_OK
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "continue"
    assert out["mode"] == mode

    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert saved["mode"] == mode
    assert saved["fallback_agent"] == "opencode"


@pytest.mark.parametrize(
    "bad_content",
    [
        "{not valid json",
        "[]",
        json.dumps({"mode": "invalid", "retry_count": {}, "fallback_agent": None}),
        json.dumps({"mode": "gated", "retry_count": "bad", "fallback_agent": None}),
        json.dumps({"mode": "gated", "retry_count": {"pytest": -1}, "fallback_agent": None}),
        json.dumps({"mode": "gated", "retry_count": {}, "fallback_agent": 123}),
    ],
)
def test_malformed_state_fails_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bad_content: str
) -> None:
    state_file = tmp_path / ".task-state.json"
    state_file.write_text(bad_content, encoding="utf-8")

    code = main(["--state-file", str(state_file), "--check", "pytest", "--result", "pass"])
    assert code == EXIT_ERROR
    assert capsys.readouterr().err
    # Original file must remain untouched on failure.
    assert state_file.read_text(encoding="utf-8") == bad_content


def test_mismatched_check_and_result_flags_fail(tmp_path: Path) -> None:
    state_file = tmp_path / ".task-state.json"
    assert main(["--state-file", str(state_file), "--check", "pytest"]) == EXIT_ERROR
    assert main(["--state-file", str(state_file), "--result", "fail"]) == EXIT_ERROR
    assert not state_file.exists()
