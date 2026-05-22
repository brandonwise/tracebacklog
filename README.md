# tracebacklog

Turn agent traces into a backlog someone can actually ship against.

tracebacklog takes a normalized JSON run log or a lightweight markdown trace and emits:

- a machine-readable JSON backlog
- a Markdown sprint brief with concrete fixes, evidence, and owner hints

It is built for the gap between:

- "we have traces"
- "we know what to improve next"

## Why this exists

The agent-tooling market has a lot of logs, evals, dashboards, and hot takes.

The uglier operational gap is simpler:

- agents fail in noisy ways
- teams skim traces after the fact
- nobody turns that mess into a clean next-sprint backlog

That leaves PMs and platform teams doing manual forensic work in docs, chats, or vibes.

## Why now

- Public builder chatter keeps saying the same thing: traces are not enough unless they turn into actions.
- GitHub trending is packed with agent-native skills, plugin directories, and managed-agent stacks, which means more runtime surface area and more cleanup work.
- TikTok and X are amplifying agent frameworks like DeerFlow into mainstream developer awareness, so the coordination pain is about to spread faster than the process maturity.

Telemetry and links live in docs/market-signals.md.

## What it does

Given a run file, tracebacklog will:

- detect missing validation coverage such as full-suite, targeted, lint, typecheck, build, and smoke checks
- flag repeated tool failures that should become backlog items instead of "just retry it" habits
- catch external actions with no approval trail
- call out weak completion criteria when the run says done without enough proof
- emit a prioritized backlog with severity, owner hint, recommendation, and evidence excerpts

## Input formats

Structured JSON or YAML:

~~~json
{
  "run": {
    "id": "run-20260521-clean",
    "framework": "openclaw",
    "task": "Ship tracebacklog scaffold",
    "outcome": "success"
  },
  "required_checks": ["full_suite", "targeted", "lint", "typecheck", "build", "smoke"],
  "events": [
    {
      "type": "tool",
      "name": "exec_command",
      "status": "passed",
      "command": "python3 -m pytest -q",
      "category": "full_suite"
    }
  ],
  "approvals": [
    {
      "scope": "repo_publish",
      "status": "granted",
      "actor": "Brandon"
    }
  ]
}
~~~

Lightweight markdown trace:

~~~md
---
id: run-20260521-messy
framework: claude-code
task: Ship release note automation
outcome: success
required_checks:
  - full_suite
  - lint
  - build
  - smoke
---

- tool: exec_command | status=failed | command=python3 -m build | category=build
- tool: git_push | status=passed | external=true | approval_scope=repo_publish | category=publish
- assistant: Done. Shipped.
~~~

## Install

~~~bash
python3 -m pip install -e .
~~~

## Quick start

Build both report formats from the example files:

~~~bash
tracebacklog build examples/reliable_release.json \
  --output /tmp/tracebacklog.json \
  --markdown /tmp/tracebacklog.md

tracebacklog build examples/messy_trace.md \
  --output /tmp/tracebacklog-messy.json \
  --markdown /tmp/tracebacklog-messy.md \
  --fail-on medium
~~~

The command exits with:

- 0 when parsing and report generation succeed
- 1 when --fail-on is set and the backlog includes an item at or above that severity

## Example output

Each backlog item includes:

- a title someone can drop into Jira, Linear, or GitHub Issues
- severity and owner hint
- a short explanation of why it matters
- a concrete next action
- evidence excerpts pulled from the run

## Repo layout

- src/tracebacklog/: parser, analysis rules, renderer, CLI
- examples/: clean and messy sample runs for smoke checks
- docs/market-signals.md: telemetry and chosen bet
- tests/: parser, analysis, and CLI coverage
- .github/workflows/ci.yml: validation for the public repo

## Development

~~~bash
python3 -m pytest -q
python3 -m pytest tests/test_cli.py -q
python3 -m ruff check src tests
python3 -m mypy src
python3 -m build
PYTHONPATH=src python3 -m tracebacklog.cli build examples/reliable_release.json --output /tmp/tracebacklog.json --markdown /tmp/tracebacklog.md
PYTHONPATH=src python3 -m tracebacklog.cli build examples/messy_trace.md --output /tmp/tracebacklog-messy.json --markdown /tmp/tracebacklog-messy.md --fail-on medium
~~~

## Validation snapshot

- python3 -m pytest -q: PASS
- python3 -m pytest tests/test_cli.py -q: PASS
- python3 -m ruff check src tests: PASS
- python3 -m mypy src: PASS
- python3 -m build: PASS
- PYTHONPATH=src python3 -m tracebacklog.cli build examples/reliable_release.json --output /tmp/tracebacklog.json --markdown /tmp/tracebacklog.md: PASS
- PYTHONPATH=src python3 -m tracebacklog.cli build examples/messy_trace.md --output /tmp/tracebacklog-messy.json --markdown /tmp/tracebacklog-messy.md --fail-on medium: PASS as negative smoke with expected exit code 1
- node ../humanizer/src/cli.js scan . --ext md --ignore-code --ignore-dirs src,tests,examples,.git,dist,build --json: PASS, averageScore=0, maxScore=0 for README.md and docs/market-signals.md

## Scope

tracebacklog is intentionally narrow.

It is not another trace store, not another eval runner, and not another approval engine.

It is the translation layer between "here is the run noise" and "here is the next backlog the team should actually work."

## License

MIT
