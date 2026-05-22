import json
from pathlib import Path

from tracebacklog.parser import load_run


def test_load_markdown_trace() -> None:
    run = load_run(Path("examples/messy_trace.md"))
    assert run.meta.framework == "claude-code"
    assert run.required_checks == ["full_suite", "lint", "build", "smoke"]
    assert len(run.events) == 8
    assert run.events[1].status == "failed"


def test_load_json_trace(tmp_path: Path) -> None:
    path = tmp_path / "trace.json"
    path.write_text(
        json.dumps(
            {
                "run": {
                    "id": "run-1",
                    "task": "test",
                    "framework": "openclaw",
                    "outcome": "success",
                },
                "events": [{"type": "tool", "name": "exec_command", "status": "passed"}],
                "approvals": [{"scope": "repo_publish", "status": "granted", "actor": "Brandon"}],
            }
        ),
        encoding="utf-8",
    )

    run = load_run(path)
    assert run.meta.id == "run-1"
    assert run.approvals[0].scope == "repo_publish"
