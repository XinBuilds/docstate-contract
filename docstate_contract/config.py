from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class ContractError(Exception):
    """Configuration or IO problem. Exit code 2, never a finding."""


@dataclass(frozen=True)
class Claim:
    id: str
    files: tuple[Path, ...]
    displays: tuple[str, ...]
    expect: str | None
    forbid: tuple[str, ...]
    severity: str
    test: Path | None = None
    test_display: str = ""
    no_test: str | None = None


@dataclass(frozen=True)
class Config:
    path: Path
    base: Path
    claims: tuple[Claim, ...]


def _read_toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ContractError(f"cannot read config {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise ContractError(f"config is not UTF-8: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ContractError(f"invalid TOML in {path}: {exc}") from exc


def _strings(raw: object, where: str) -> list[str]:
    if not isinstance(raw, list) or not raw or any(
        not isinstance(item, str) or not item for item in raw
    ):
        raise ContractError(f"{where} must be a non-empty array of strings")
    return list(raw)


def _resolve_root(base: Path, name: str, raw: object) -> Path:
    if not isinstance(raw, str) or not raw:
        raise ContractError(f"roots.{name} must be a non-empty string")
    candidate = Path(raw)
    if candidate.is_absolute():
        raise ContractError(f"roots.{name} must be relative: {raw}")
    resolved = (base / candidate).resolve()
    if not resolved.is_dir():
        raise ContractError(f"roots.{name} is not a directory: {raw}")
    return resolved


def _split_ref(ref: str) -> tuple[str, Path]:
    if ":" not in ref:
        raise ContractError(f"path must start with '<root>:': {ref}")
    root, rel = ref.split(":", 1)
    if not root or not rel:
        raise ContractError(f"path must start with '<root>:': {ref}")
    pure = Path(rel)
    if pure.is_absolute() or ".." in pure.parts:
        raise ContractError(f"path must be relative and must not contain '..': {ref}")
    return root, pure


def load_config(path: str | Path) -> Config:
    path = Path(path).resolve()
    base = path.parent
    data = _read_toml(path)

    if data.get("version") != 1:
        raise ContractError("version must be 1")

    roots_raw = data.get("roots")
    if not isinstance(roots_raw, dict) or not roots_raw:
        raise ContractError("missing [roots] table")
    roots = {name: _resolve_root(base, name, raw) for name, raw in roots_raw.items()}

    claims_raw = data.get("claims")
    if not isinstance(claims_raw, list) or not claims_raw:
        raise ContractError("missing [[claims]] entries")

    seen: set[str] = set()
    claims: list[Claim] = []
    for index, item in enumerate(claims_raw):
        where = f"claims[{index}]"
        if not isinstance(item, dict):
            raise ContractError(f"{where} must be a table")
        unknown = set(item) - {"id", "files", "expect", "forbid", "severity", "test", "no_test"}
        if unknown:
            raise ContractError(f"{where} has unknown keys: {', '.join(sorted(unknown))}")

        claim_id = item.get("id")
        if not isinstance(claim_id, str) or not ID_RE.fullmatch(claim_id):
            raise ContractError(f"{where}.id must match {ID_RE.pattern}")
        if claim_id in seen:
            raise ContractError(f"duplicate claim id: {claim_id}")
        seen.add(claim_id)

        refs = _strings(item.get("files"), f"{where}.files")
        files: list[Path] = []
        displays: list[str] = []
        for ref in refs:
            root_name, rel = _split_ref(ref)
            if root_name not in roots:
                raise ContractError(
                    f"unknown root in {ref}; declared: {', '.join(sorted(roots))}"
                )
            target = (roots[root_name] / rel).resolve()
            if target != roots[root_name] and roots[root_name] not in target.parents:
                raise ContractError(f"path escapes root: {ref}")
            if not target.is_file():
                raise ContractError(f"file does not exist: {ref}")
            files.append(target)
            displays.append(ref)

        expect = item.get("expect")
        if expect is not None and (not isinstance(expect, str) or not expect.strip()):
            raise ContractError(f"{where}.expect must be a non-empty string")

        forbid_raw = item.get("forbid", [])
        if not isinstance(forbid_raw, list) or any(
            not isinstance(value, str) or not value for value in forbid_raw
        ):
            raise ContractError(f"{where}.forbid must be an array of non-empty strings")

        if not expect and not forbid_raw:
            raise ContractError(f"{where} needs expect or forbid")

        severity = item.get("severity", "error")
        if severity not in {"warn", "error"}:
            raise ContractError(f"{where}.severity must be warn or error")

        test_path: Path | None = None
        test_display = ""
        test_ref = item.get("test")
        no_test = item.get("no_test")
        if no_test is not None and (not isinstance(no_test, str) or not no_test.strip()):
            raise ContractError(f"{where}.no_test must be a non-empty string")
        if test_ref is not None and no_test is not None:
            raise ContractError(f"{where} cannot have both test and no_test")
        if test_ref is not None:
            if not isinstance(test_ref, str) or not test_ref:
                raise ContractError(f"{where}.test must be a non-empty string")
            root_name, rel = _split_ref(test_ref)
            if root_name not in roots:
                raise ContractError(
                    f"unknown root in {test_ref}; declared: {', '.join(sorted(roots))}"
                )
            test_path = (roots[root_name] / rel).resolve()
            if test_path != roots[root_name] and roots[root_name] not in test_path.parents:
                raise ContractError(f"test path escapes root: {test_ref}")
            if not test_path.is_file():
                raise ContractError(f"test file does not exist: {test_ref}")
            if test_path.suffix != ".py":
                raise ContractError(f"test must be a Python file: {test_ref}")
            test_display = test_ref

        claims.append(
            Claim(
                id=claim_id,
                files=tuple(files),
                displays=tuple(displays),
                expect=expect,
                forbid=tuple(forbid_raw),
                severity=severity,
                test=test_path,
                test_display=test_display,
                no_test=no_test.strip() if no_test is not None else None,
            )
        )

    return Config(path=path, base=base, claims=tuple(claims))
