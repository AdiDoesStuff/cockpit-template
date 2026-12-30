import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools.log_run import build_record, main


def test_valid_append_writes_jsonl_record(tmp_path: Path) -> None:
    log_file = tmp_path / "runs.jsonl"
    code = main(
        [
            "--log-file",
            str(log_file),
            "--issue",
            "42",
            "--category",
            "feature",
            "--mode",
            "gated",
            "--rescues",
            "1",
            "--elapsed-time",
            "12.5",
            "--result",
            "pass",
        ]
    )

    assert code == 0
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert set(record.keys()) == {
        "timestamp",
        "issue",
        "category",
        "mode",
        "rescues",
        "elapsed_time",
        "result",
    }
    datetime.fromisoformat(record["timestamp"])
    assert record["issue"] == "42"
    assert record["category"] == "feature"
    assert record["mode"] == "gated"
    assert record["rescues"] == 1
    assert record["elapsed_time"] == 12.5
    assert record["result"] == "pass"


def test_multiple_runs_append_cleanly(tmp_path: Path) -> None:
    log_file = tmp_path / "nested" / "runs.jsonl"
    for issue, mode, result in [
        ("1", "guided", "pass"),
        ("2", "AUTO", "halt"),
    ]:
        code = main(
            [
                "--log-file",
                str(log_file),
                "--issue",
                issue,
                "--category",
                "bugfix",
                "--mode",
                mode,
                "--rescues",
                "0",
                "--elapsed-time",
                "3.25",
                "--result",
                result,
            ]
        )
        assert code == 0

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first, second = json.loads(lines[0]), json.loads(lines[1])
    assert first["issue"] == "1"
    assert first["mode"] == "guided"
    assert second["issue"] == "2"
    assert second["mode"] == "auto"
    assert second["result"] == "halt"


def test_missing_required_field_exits_nonzero(tmp_path: Path) -> None:
    log_file = tmp_path / "runs.jsonl"
    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--log-file",
                str(log_file),
                "--issue",
                "42",
                "--category",
                "feature",
                "--mode",
                "gated",
                "--rescues",
                "0",
                "--elapsed-time",
                "1.0",
                # --result intentionally omitted
            ]
        )

    assert exc_info.value.code != 0
    assert not log_file.exists()


@pytest.mark.parametrize("bad_mode", ["yolo", "", "   ", "manual"])
def test_invalid_mode_returns_nonzero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bad_mode: str
) -> None:
    log_file = tmp_path / "runs.jsonl"
    code = main(
        [
            "--log-file",
            str(log_file),
            "--issue",
            "7",
            "--category",
            "docs",
            "--mode",
            bad_mode,
            "--rescues",
            "0",
            "--elapsed-time",
            "2.0",
            "--result",
            "pass",
        ]
    )

    assert code == 1
    assert "mode" in capsys.readouterr().err.lower()
    assert not log_file.exists()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"issue": "   "},
        {"category": ""},
        {"result": ""},
        {"rescues": -1},
        {"rescues": True},
        {"elapsed_time": -0.5},
        {"elapsed_time": float("nan")},
        {"elapsed_time": float("inf")},
    ],
)
def test_invalid_fields_raise_value_error(kwargs: dict[str, object]) -> None:
    params: dict[str, object] = {
        "issue": "10",
        "category": "chore",
        "mode": "gated",
        "rescues": 0,
        "elapsed_time": 1.0,
        "result": "pass",
    }
    params.update(kwargs)

    with pytest.raises(ValueError):
        build_record(**params)  # type: ignore[arg-type]


def test_invalid_numeric_cli_values_return_nonzero(tmp_path: Path) -> None:
    log_file = tmp_path / "runs.jsonl"
    code = main(
        [
            "--log-file",
            str(log_file),
            "--issue",
            "9",
            "--category",
            "test",
            "--mode",
            "guided",
            "--rescues",
            "-2",
            "--elapsed-time",
            "4.0",
            "--result",
            "fail",
        ]
    )

    assert code == 1
    assert not log_file.exists()
