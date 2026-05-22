from pathlib import Path

from tracebacklog.analyzer import analyze_run
from tracebacklog.parser import load_run


def test_clean_run_has_no_backlog() -> None:
    result = analyze_run(load_run(Path("examples/reliable_release.json")))
    assert result.items == []
    assert result.summary["missing_checks"] == []


def test_messy_run_creates_actionable_backlog() -> None:
    result = analyze_run(load_run(Path("examples/messy_trace.md")))
    titles = [item.title for item in result.items]
    assert "Add approval checkpoints for external actions" in titles
    assert "Harden completion criteria before the agent can say done" in titles
    assert "Add missing full suite verification" in titles
    assert "Add missing smoke verification" in titles
    assert "Stop retrying the same failing step without a preflight" in titles

