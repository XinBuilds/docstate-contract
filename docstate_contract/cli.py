from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .check import Finding, check
from .config import ContractError, load_config


def _print_finding(finding: Finding) -> None:
    where = f"{finding.path}:{finding.line}" if finding.line else finding.path
    print(f"{where}: claim[{finding.claim}]: {finding.message}")


def _as_dict(finding: Finding) -> dict:
    return {
        "claim": finding.claim,
        "kind": finding.kind,
        "path": finding.path,
        "line": finding.line,
        "severity": finding.severity,
        "message": finding.message,
        "expected": finding.expected,
        "actual": finding.actual,
        "test": finding.test,
    }


def _counts(findings: list[Finding]) -> dict[str, int]:
    return {
        "error": sum(1 for finding in findings if finding.severity == "error"),
        "warning": sum(1 for finding in findings if finding.severity == "warn"),
    }


def _check(args: argparse.Namespace) -> int:
    try:
        config = load_config(args.config)
        findings = check(config, run_tests=not args.skip_tests, require_tests=args.require_tests)
    except ContractError as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"docstate-contract: {exc}", file=sys.stderr)
        return 2

    counts = _counts(findings)
    strict_failure = args.strict and counts["warning"] > 0
    ok = counts["error"] == 0 and not strict_failure
    files = len({display for claim in config.claims for display in claim.displays})
    tests = sum(1 for claim in config.claims if claim.test is not None)

    if args.json:
        print(
            json.dumps(
                {
                    "ok": ok,
                    "claims": len(config.claims),
                    "files": files,
                    "tests": tests,
                    "counts": counts,
                    "findings": [_as_dict(finding) for finding in findings],
                },
                ensure_ascii=False,
            )
        )
    else:
        for finding in findings:
            _print_finding(finding)
        state = "OK" if ok else "FAIL"
        print(
            f"{state}: {len(config.claims)} claims, {files} files, "
            f"{tests} test(s), "
            f"{counts['error']} error(s), {counts['warning']} warning(s)"
        )
    return 0 if ok else 1


def _list(args: argparse.Namespace) -> int:
    try:
        config = load_config(args.config)
    except ContractError as exc:
        print(f"docstate-contract: {exc}", file=sys.stderr)
        return 2
    for claim in config.claims:
        print(f"{claim.id} [{claim.severity}]")
        if claim.expect:
            print(f"  expect: {claim.expect}")
        for forbidden in claim.forbid:
            print(f"  forbid: {forbidden}")
        for display in claim.displays:
            print(f"  file:   {display}")
        if claim.test is not None:
            print(f"  test:   {claim.test_display}")
        elif claim.no_test:
            print(f"  no-test: {claim.no_test}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="docstate-contract",
        description="Check contract sentences in hand-written documents.",
    )
    parser.add_argument("--version", action="version", version=f"docstate-contract {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check_parser = sub.add_parser("check", help="check every claim against its files")
    check_parser.add_argument("--config", default="contracts.toml", help="path to contracts.toml")
    check_parser.add_argument("--strict", action="store_true", help="treat warnings as failure")
    check_parser.add_argument("--json", action="store_true", help="machine-readable output")
    check_parser.add_argument(
        "--skip-tests", action="store_true", help="only check contract sentences; do not run bound tests"
    )
    check_parser.add_argument(
        "--require-tests", action="store_true", help="require test or an explicit no_test reason for every claim"
    )
    check_parser.set_defaults(func=_check)

    list_parser = sub.add_parser("list", help="list claims and their files")
    list_parser.add_argument("--config", default="contracts.toml", help="path to contracts.toml")
    list_parser.set_defaults(func=_list)

    args = parser.parse_args(argv)
    return args.func(args)
