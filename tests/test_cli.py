import json
from pathlib import Path

from tracebacklog.cli import main


def test_cli_build_writes_outputs(tmp_path: Path) -> None:
    json_path = tmp_path / "report.json"
    markdown_path = tmp_path / "report.md"
    exit_code = main(
        [
            "build",
            "examples/reliable_release.json",
            "--output",
            str(json_path),
            "--markdown",
            str(markdown_path),
        ]
    )
    assert exit_code == 0
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["summary"]["missing_checks"] == []
    assert "tracebacklog report" in markdown_path.read_text(encoding="utf-8")


def test_cli_fail_on_medium_returns_one() -> None:
    exit_code = main(
        [
            "build",
            "examples/messy_trace.md",
            "--output",
            "/tmp/tracebacklog-negative.json",
            "--markdown",
            "/tmp/tracebacklog-negative.md",
            "--fail-on",
            "medium",
        ]
    )
    assert exit_code == 1

