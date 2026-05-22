from dataclasses import dataclass, field
from typing import Any, Dict, List

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2}


@dataclass
class RunMeta:
    id: str
    task: str
    framework: str = "unknown"
    outcome: str = "unknown"


@dataclass
class Event:
    kind: str
    name: str = ""
    status: str = ""
    text: str = ""
    command: str = ""
    category: str = ""
    external: bool = False
    approval_scope: str = ""
    stderr: str = ""


@dataclass
class Approval:
    scope: str
    status: str
    actor: str = ""


@dataclass
class RunLog:
    meta: RunMeta
    required_checks: List[str] = field(default_factory=list)
    events: List[Event] = field(default_factory=list)
    approvals: List[Approval] = field(default_factory=list)


@dataclass
class BacklogItem:
    key: str
    title: str
    severity: str
    area: str
    owner_hint: str
    summary: str
    recommendation: str
    evidence: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    run: RunMeta
    summary: Dict[str, Any]
    items: List[BacklogItem]
