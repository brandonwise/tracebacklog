import argparse
import json
from pathlib import Path
from typing import Optional, Sequence

from tracebacklog.analyzer import analyze_run, highest_severity
from tracebacklog.models import SEVERITY_ORDER
from tracebacklog.parser import load_run
from tracebacklog.report import render_markdown, report_to_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tracebacklog")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="build a backlog report from a run log")
    build.add_argument("input", help="path to a JSON, YAML, or markdown run log")
    build.add_argument("--output", help="write JSON output to this path")
    build.add_argument("--markdown", help="write markdown output to this path")
    build.add_argument(
        "--fail-on",
        choices=["low", "medium", "high"],
        help="exit non-zero if the report contains an item at or above this severity",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "build":
        parser.error("unknown command")

    run = load_run(Path(args.input))
    result = analyze_run(run)
    payload = report_to_dict(result)
    markdown = render_markdown(result)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.markdown:
        markdown_path = Path(args.markdown)
        markdown_path.parent.mkdir(parents=True, exist_ok=True)
        markdown_path.write_text(markdown, encoding="utf-8")
    elif not args.output:
        print(markdown, end="")

    if args.fail_on:
        top = highest_severity(result.items)
        if top is not None and SEVERITY_ORDER[top] >= SEVERITY_ORDER[args.fail_on]:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

