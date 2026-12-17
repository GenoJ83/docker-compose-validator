"""CLI entrypoint (`compose-val`) for validating Docker Compose files locally and in CI."""
from __future__ import annotations

import argparse
import json
import sys

from src import __version__
from src.engine.validator import SEVERITY_RANK, ComposeValidator
from src.parsers.compose_parser import ComposeParser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compose-val",
        description="Static Docker Compose security linter, port collision detector & SARIF CI gate",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--input", "-i", type=str, help="Path to docker-compose.yml file")
    parser.add_argument("--format", choices=["table", "json", "sarif"], default="table", help="Output format")
    parser.add_argument("--json", action="store_true", help="Shorthand for --format json")
    parser.add_argument("--fail-level", choices=["low", "medium", "high", "critical", "none"], default="high")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.input:
        print(f"[docker-compose-validator] v{__version__} ready. Pass --input <docker-compose.yml> to audit.")
        return 0

    services = ComposeParser.parse_file(args.input)
    findings = ComposeValidator.audit_services(services)
    fmt = "json" if args.json else args.format

    if fmt == "json":
        print(json.dumps({
            "file": args.input,
            "service_count": len(services),
            "finding_count": len(findings),
            "findings": [f.to_dict() for f in findings],
        }, indent=2))
    elif fmt == "sarif":
        print(json.dumps(ComposeValidator.to_sarif(findings, args.input), indent=2))
    else:
        print(f"Docker Compose Security Audit ({args.input} — {len(services)} services)")
        if not findings:
            print("  PASSED: 0 security or reliability issues found.")
        else:
            for f in findings:
                print(f"  [{f.severity:8s}] {f.rule_id} ({f.service}) {f.message}")

    if args.fail_level != "none":
        min_rank = SEVERITY_RANK[args.fail_level.upper()]
        if any(SEVERITY_RANK[f.severity] >= min_rank for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
