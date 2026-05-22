import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

from tracebacklog.models import Approval, Event, RunLog, RunMeta


def load_run(path: Path) -> RunLog:
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if suffix in {".json", ".yaml", ".yml"}:
        return _load_structured(text, suffix)
    if suffix in {".md", ".markdown"}:
        return _load_markdown(text)
    raise ValueError(f"unsupported input format: {path}")


def _load_structured(text: str, suffix: str) -> RunLog:
    payload = json.loads(text) if suffix == ".json" else yaml.safe_load(text)
    if not isinstance(payload, dict):
        raise ValueError("structured input must be an object")
    return _run_from_mapping(payload)


def _run_from_mapping(payload: Dict[str, Any]) -> RunLog:
    run_data = payload.get("run", {})
    if not isinstance(run_data, dict):
        raise ValueError("run must be an object")

    meta = RunMeta(
        id=str(run_data.get("id", "unknown-run")),
        task=str(run_data.get("task", "unknown task")),
        framework=str(run_data.get("framework", "unknown")),
        outcome=str(run_data.get("outcome", "unknown")),
    )

    required_checks = [str(value) for value in payload.get("required_checks", [])]
    events = [_event_from_mapping(entry) for entry in payload.get("events", [])]
    approvals = [_approval_from_mapping(entry) for entry in payload.get("approvals", [])]
    return RunLog(meta=meta, required_checks=required_checks, events=events, approvals=approvals)


def _event_from_mapping(entry: Any) -> Event:
    if not isinstance(entry, dict):
        raise ValueError("event entries must be objects")
    kind = str(entry.get("type", entry.get("kind", "event")))
    return Event(
        kind=kind,
        name=str(entry.get("name", "")),
        status=str(entry.get("status", "")),
        text=str(entry.get("text", "")),
        command=str(entry.get("command", "")),
        category=str(entry.get("category", "")),
        external=bool(entry.get("external", False)),
        approval_scope=str(entry.get("approval_scope", "")),
        stderr=str(entry.get("stderr", "")),
    )


def _approval_from_mapping(entry: Any) -> Approval:
    if not isinstance(entry, dict):
        raise ValueError("approval entries must be objects")
    return Approval(
        scope=str(entry.get("scope", "")),
        status=str(entry.get("status", "")),
        actor=str(entry.get("actor", "")),
    )


def _load_markdown(text: str) -> RunLog:
    front_matter, body = _split_front_matter(text)
    meta = RunMeta(
        id=str(front_matter.get("id", "unknown-run")),
        task=str(front_matter.get("task", "unknown task")),
        framework=str(front_matter.get("framework", "unknown")),
        outcome=str(front_matter.get("outcome", "unknown")),
    )

    required_checks = [str(value) for value in front_matter.get("required_checks", [])]
    events: List[Event] = []
    approvals: List[Approval] = []

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line.startswith("- "):
            continue
        entry = line[2:].strip()
        if entry.startswith("assistant:"):
            events.append(Event(kind="assistant", text=entry.split(":", 1)[1].strip()))
            continue
        if entry.startswith("tool:"):
            name, fields = _parse_pipe_record(entry.split(":", 1)[1].strip())
            events.append(
                Event(
                    kind="tool",
                    name=name,
                    status=fields.get("status", ""),
                    command=fields.get("command", ""),
                    category=fields.get("category", ""),
                    external=_parse_bool(fields.get("external", "false")),
                    approval_scope=fields.get("approval_scope", ""),
                    stderr=fields.get("stderr", ""),
                )
            )
            continue
        if entry.startswith("approval:"):
            scope, fields = _parse_pipe_record(entry.split(":", 1)[1].strip())
            approvals.append(
                Approval(
                    scope=scope,
                    status=fields.get("status", ""),
                    actor=fields.get("actor", ""),
                )
            )

    return RunLog(meta=meta, required_checks=required_checks, events=events, approvals=approvals)


def _split_front_matter(text: str) -> Tuple[Dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    front_matter = yaml.safe_load(text[4:end]) or {}
    if not isinstance(front_matter, dict):
        raise ValueError("markdown front matter must be an object")
    return front_matter, text[end + 5 :]


def _parse_pipe_record(value: str) -> Tuple[str, Dict[str, str]]:
    parts = [segment.strip() for segment in value.split("|")]
    if not parts or not parts[0]:
        raise ValueError("record entry must include a leading name or scope")
    fields: Dict[str, str] = {}
    for segment in parts[1:]:
        if "=" not in segment:
            continue
        key, field_value = segment.split("=", 1)
        fields[key.strip()] = field_value.strip()
    return parts[0], fields


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "y"}

