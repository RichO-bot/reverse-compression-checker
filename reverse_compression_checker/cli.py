from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .checker import Finding, scan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="reverse-compression-checker",
        description="Find prose that may be longer than its information content.",
    )
    parser.add_argument("path", help="Text/Markdown file to scan, or '-' for stdin.")
    parser.add_argument("--format", choices=("human", "json"), default="human")
    parser.add_argument("--max-findings", type=int, default=50)
    args = parser.parse_args(argv)

    text = read_text(args.path)
    result = scan(text)

    if args.format == "json":
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print_human(result.findings[: args.max_findings], result.summary, result.questions)
        if len(result.findings) > args.max_findings:
            print(f"\n... {len(result.findings) - args.max_findings} more findings hidden")

    return 1 if result.summary.get("error", 0) else 0


def read_text(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def print_human(findings: list[Finding], summary: dict[str, int], questions: list[str]) -> None:
    print(
        f"Reverse compression check: {summary['total']} findings "
        f"({summary['error']} error, {summary['warning']} warning, {summary['info']} info)"
    )
    for finding in findings:
        print()
        print(f"{finding.severity.upper()} {finding.rule_id} at {finding.line}:{finding.column}")
        print(f"  {finding.message}")
        print(f"  > {finding.excerpt}")
        print(f"  Suggestion: {finding.suggestion}")

    print("\nRevision questions:")
    for question in questions:
        print(f"- {question}")
