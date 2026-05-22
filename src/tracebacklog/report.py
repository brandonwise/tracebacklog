from dataclasses import asdict
from typing import Any, Dict

from tracebacklog.models import AnalysisResult


def report_to_dict(result: AnalysisResult) -> Dict[str, Any]:
    return asdict(result)


def render_markdown(result: AnalysisResult) -> str:
    lines = [
        "# tracebacklog report",
        "",
        "## Run",
        f"- id: {result.run.id}",
        f"- task: {result.run.task}",
        f"- framework: {result.run.framework}",
        f"- outcome: {result.run.outcome}",
        "",
        "## Summary",
        f"- total events: {result.summary['total_events']}",
        f"- observed checks: {_join_values(result.summary['observed_checks'])}",
        f"- missing checks: {_join_values(result.summary['missing_checks'])}",
        f"- approval gaps: {result.summary['approval_gaps']}",
        f"- items by severity: {_format_severity_counts(result.summary['items_by_severity'])}",
        "",
        "## Backlog",
    ]

    if not result.items:
        lines.extend(
            [
                (
                    "- No backlog items. This run has full required coverage"
                    " and no approval or retry smells."
                ),
            ]
        )
        return "\n".join(lines) + "\n"

    for item in result.items:
        lines.extend(
            [
                f"### {item.severity.upper()} - {item.title}",
                f"- area: {item.area}",
                f"- owner hint: {item.owner_hint}",
                f"- why it matters: {item.summary}",
                f"- next action: {item.recommendation}",
                "- evidence:",
            ]
        )
        for evidence in item.evidence:
            lines.append(f"  - {evidence}")
        lines.append("")

    return "\n".join(lines)


def _format_severity_counts(counts: Any) -> str:
    return ", ".join(f"{key}={value}" for key, value in counts.items())


def _join_values(values: Any) -> str:
    values = list(values)
    return ", ".join(values) if values else "none"
