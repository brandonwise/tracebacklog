import re
from typing import Dict, Iterable, List, Optional, Set

from tracebacklog.models import (
    SEVERITY_ORDER,
    AnalysisResult,
    Approval,
    BacklogItem,
    Event,
    RunLog,
)

CHECK_KINDS = ("full_suite", "targeted", "lint", "typecheck", "build", "smoke")
RISK_CATEGORIES = {"publish", "message", "browser", "payment", "email"}
DONE_MARKERS = ("done", "complete", "completed", "shipped", "fixed")
CONTEXT_MARKERS = (
    "need more context",
    "not enough context",
    "still not enough context",
    "unclear",
    "can't tell",
    "cannot tell",
    "which validation",
    "which repo",
    "which file",
)


def analyze_run(run: RunLog) -> AnalysisResult:
    approvals = _approval_map(run.approvals)
    observed_checks: Set[str] = set()
    repeated_failures: Dict[str, List[Event]] = {}
    missing_checks: List[str] = []
    approval_gaps: List[Event] = []
    items: List[BacklogItem] = []
    done_claimed = run.meta.outcome.lower() == "success"
    context_hits = 0

    for event in run.events:
        if event.kind == "tool":
            check_kind = detect_check_kind(event)
            if check_kind:
                observed_checks.add(check_kind)

            if event.status.lower() == "failed":
                command_key = _normalize_command(event.command or event.name)
                repeated_failures.setdefault(command_key, []).append(event)

            if _is_risky(event) and not _is_approved(event, approvals):
                approval_gaps.append(event)

        if event.kind == "assistant":
            text = event.text.lower()
            if any(marker in text for marker in DONE_MARKERS):
                done_claimed = True
            if any(marker in text for marker in CONTEXT_MARKERS):
                context_hits += 1

    for check in run.required_checks:
        if check not in observed_checks:
            missing_checks.append(check)

    for check in missing_checks:
        items.append(
            BacklogItem(
                key=f"missing-{check}",
                title=f"Add missing {check.replace('_', ' ')} verification",
                severity=_missing_check_severity(check),
                area="verification",
                owner_hint="eng",
                summary=(
                    f'The run declares "{check}" as required,'
                    " but no matching command was detected."
                ),
                recommendation=(
                    f'Add a concrete "{check}" command to the workflow'
                    " and keep its evidence in the run log."
                ),
                evidence=[
                    f"Required checks: {', '.join(run.required_checks) or 'none'}",
                    f"Observed checks: {', '.join(sorted(observed_checks)) or 'none'}",
                ],
                tags=["verification", check],
            )
        )

    if approval_gaps:
        unique_names = sorted(
            {event.name or event.command or "external action" for event in approval_gaps}
        )
        items.append(
            BacklogItem(
                key="approval-gap",
                title="Add approval checkpoints for external actions",
                severity="high",
                area="governance",
                owner_hint="platform",
                summary=(
                    "The run executed external or risky actions"
                    " without a matching granted approval."
                ),
                recommendation=(
                    "Require an approval scope for publish or outbound actions"
                    " and record the granted decision in the run."
                ),
                evidence=[f"Unapproved actions: {', '.join(unique_names)}"],
                tags=["approval", "governance"],
            )
        )

    for command_key, events in repeated_failures.items():
        if len(events) < 2:
            continue
        example = events[0].command or events[0].name or command_key
        items.append(
            BacklogItem(
                key=f"retry-{len(items)}",
                title="Stop retrying the same failing step without a preflight",
                severity="medium" if len(events) == 2 else "high",
                area="tooling",
                owner_hint="tooling",
                summary=(
                    f"The same failing command showed up {len(events)} times,"
                    " which is a workflow smell rather than progress."
                ),
                recommendation=(
                    "Add a preflight, dependency check, or clearer failure branch"
                    " before retrying the same command."
                ),
                evidence=[f"Repeated failure: {example}"],
                tags=["retry-loop", "tooling"],
            )
        )

    if context_hits >= 2:
        items.append(
            BacklogItem(
                key="context-thrash",
                title="Tighten task framing before the run starts",
                severity="medium",
                area="workflow",
                owner_hint="pm",
                summary=(
                    "The run repeatedly asked for missing context"
                    " instead of staying in execution flow."
                ),
                recommendation=(
                    "Add a clearer task brief, target files, or explicit"
                    " validation path so the agent does not burn cycles"
                    " rediscovering basics."
                ),
                evidence=[f"Context stall markers detected: {context_hits}"],
                tags=["context", "workflow"],
            )
        )

    unresolved_failures = any(len(events) > 0 for events in repeated_failures.values())
    if done_claimed and (missing_checks or approval_gaps or unresolved_failures):
        items.append(
            BacklogItem(
                key="completion-criteria",
                title="Harden completion criteria before the agent can say done",
                severity="high",
                area="workflow",
                owner_hint="pm",
                summary=(
                    "The run reports success or completion even though"
                    " important checks, approvals, or failures still look"
                    " unresolved."
                ),
                recommendation=(
                    "Gate success on explicit validation evidence and fail"
                    " the run when required checks or approval records are"
                    " missing."
                ),
                evidence=[
                    f"Outcome: {run.meta.outcome}",
                    f"Missing checks: {', '.join(missing_checks) or 'none'}",
                    f"Approval gaps: {len(approval_gaps)}",
                ],
                tags=["definition-of-done", "workflow"],
            )
        )

    items.sort(key=lambda item: (-SEVERITY_ORDER[item.severity], item.title))
    summary = {
        "total_events": len(run.events),
        "required_checks": run.required_checks,
        "observed_checks": sorted(observed_checks),
        "missing_checks": missing_checks,
        "approval_gaps": len(approval_gaps),
        "items_by_severity": _items_by_severity(items),
        "top_severity": items[0].severity if items else None,
    }
    return AnalysisResult(run=run.meta, summary=summary, items=items)


def detect_check_kind(event: Event) -> Optional[str]:
    if event.category in CHECK_KINDS:
        return event.category

    command = event.command.lower()
    if not command:
        return None

    if re.search(r"\b(pytest|vitest|jest|go test|cargo test|npm test|pnpm test)\b", command):
        if re.search(r"tests?/[^\s]+|::|\s-k\s|\sspec/", command):
            return "targeted"
        return "full_suite"

    if re.search(r"\b(ruff check|eslint|flake8|golangci-lint|npm run lint|pnpm lint)\b", command):
        return "lint"

    if re.search(r"\b(mypy|pyright|tsc|npm run typecheck|pnpm typecheck)\b", command):
        return "typecheck"

    if re.search(r"\b(python3? -m build|npm run build|pnpm build|go build|cargo build)\b", command):
        return "build"

    if "smoke" in command or "playwright" in command or "curl " in command:
        return "smoke"

    return None


def highest_severity(items: Iterable[BacklogItem]) -> Optional[str]:
    top: Optional[str] = None
    for item in items:
        if top is None or SEVERITY_ORDER[item.severity] > SEVERITY_ORDER[top]:
            top = item.severity
    return top


def _approval_map(approvals: Iterable[Approval]) -> Dict[str, bool]:
    result: Dict[str, bool] = {}
    for approval in approvals:
        result[approval.scope] = approval.status.lower() == "granted"
    return result


def _is_risky(event: Event) -> bool:
    return event.external or event.category in RISK_CATEGORIES


def _is_approved(event: Event, approvals: Dict[str, bool]) -> bool:
    if not event.approval_scope:
        return False
    return approvals.get(event.approval_scope, False)


def _normalize_command(command: str) -> str:
    return " ".join(command.split())


def _missing_check_severity(check: str) -> str:
    if check in {"full_suite", "build", "smoke"}:
        return "high"
    return "medium"


def _items_by_severity(items: Iterable[BacklogItem]) -> Dict[str, int]:
    counts = {"high": 0, "medium": 0, "low": 0}
    for item in items:
        counts[item.severity] += 1
    return counts
