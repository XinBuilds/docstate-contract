from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from typing import Iterator

from .config import Config, ContractError

TEST_TIMEOUT_SECONDS = 300


@dataclass(frozen=True)
class Finding:
    claim: str
    kind: str
    path: str
    line: int
    severity: str
    message: str
    expected: str = ""
    actual: str = ""
    test: str = ""


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def _find_all(text: str, needle: str) -> Iterator[int]:
    start = 0
    step = max(1, len(needle))
    while True:
        index = text.find(needle, start)
        if index < 0:
            return
        yield index
        start = index + step


def _run_test(claim) -> Finding | None:
    assert claim.test is not None
    try:
        proc = subprocess.run(
            [sys.executable, str(claim.test)],
            cwd=str(claim.test.parent),
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return Finding(
            claim=claim.id,
            kind="test-timeout",
            path=claim.test_display,
            line=0,
            severity=claim.severity,
            message=f"test timed out after {TEST_TIMEOUT_SECONDS}s",
            test=claim.test_display,
        )
    if proc.returncode == 0:
        return None
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    tail = "\n".join(output.splitlines()[-20:])[:2000]
    return Finding(
        claim=claim.id,
        kind="test-failed",
        path=claim.test_display,
        line=0,
        severity=claim.severity,
        message=f"test failed (exit {proc.returncode}): {tail}",
        actual=str(proc.returncode),
        test=claim.test_display,
    )


def check(config: Config, *, run_tests: bool = True, require_tests: bool = False) -> list[Finding]:
    findings: list[Finding] = []
    for claim in config.claims:
        for display, path in zip(claim.displays, claim.files):
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                raise ContractError(f"cannot read {display}: {exc}") from exc

            if claim.expect and next(_find_all(text, claim.expect), None) is None:
                findings.append(
                    Finding(
                        claim=claim.id,
                        kind="expect-missing",
                        path=display,
                        line=1,
                        severity=claim.severity,
                        message=f"missing expected text: {claim.expect!r}",
                        expected=claim.expect,
                    )
                )

            for forbidden in claim.forbid:
                for index in _find_all(text, forbidden):
                    findings.append(
                        Finding(
                            claim=claim.id,
                            kind="forbidden-text",
                            path=display,
                            line=_line_of(text, index),
                            severity=claim.severity,
                            message=f"forbidden text: {forbidden!r}",
                            actual=forbidden,
                        )
                    )
        if run_tests and claim.test is not None:
            failure = _run_test(claim)
            if failure is not None:
                findings.append(failure)
        if require_tests and claim.test is None and not claim.no_test:
            findings.append(
                Finding(
                    claim=claim.id,
                    kind="test-missing",
                    path=claim.displays[0],
                    line=0,
                    severity="error",
                    message="no behavior test; add test or an explicit no_test reason",
                )
            )
    return findings
