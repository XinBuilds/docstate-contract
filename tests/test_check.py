from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from docstate_contract.check import check
from docstate_contract.cli import main
from docstate_contract.config import ContractError, load_config

EXPECT = "项目产物相对项目根，run 级产物相对 run 目录"


class ContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "docs").mkdir()
        (self.root / "external").mkdir()
        (self.root / "docs" / "good.md").write_text(
            f"记录：{EXPECT}。\n", encoding="utf-8"
        )
        (self.root / "docs" / "stale.md").write_text(
            "记录：相对项目根或 run 目录。\n", encoding="utf-8"
        )
        (self.root / "external" / "config.json").write_text(
            '{"description": "相对项目根的文件路径"}\n', encoding="utf-8"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _config(self, body: str):
        path = self.root / "contracts.toml"
        path.write_text(body, encoding="utf-8")
        return load_config(path)

    def test_pass_when_expected_text_exists(self) -> None:
        config = self._config(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "c1"
files = ["v:docs/good.md"]
expect = "{EXPECT}"
"""
        )
        self.assertEqual(check(config), [])

    def test_missing_expectation_reports_file(self) -> None:
        config = self._config(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "c1"
files = ["v:docs/stale.md"]
expect = "{EXPECT}"
"""
        )
        findings = check(config)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "expect-missing")
        self.assertEqual(findings[0].path, "v:docs/stale.md")
        self.assertEqual(findings[0].line, 1)

    def test_forbidden_text_reports_line(self) -> None:
        config = self._config(
            """version = 1
[roots]
e = "external"
[[claims]]
id = "c1"
files = ["e:config.json"]
forbid = ["相对项目根的文件路径"]
"""
        )
        findings = check(config)
        self.assertEqual([(f.kind, f.line) for f in findings], [("forbidden-text", 1)])

    def test_cross_root_paths_are_supported(self) -> None:
        config = self._config(
            f"""version = 1
[roots]
v = "."
e = "external"
[[claims]]
id = "c1"
files = ["v:docs/good.md", "e:config.json"]
expect = "{EXPECT}"
severity = "warn"
"""
        )
        findings = check(config)
        self.assertEqual([f.path for f in findings], ["e:config.json"])
        self.assertEqual(findings[0].severity, "warn")

    def test_rejects_path_escape(self) -> None:
        with self.assertRaises(ContractError):
            self._config(
                """version = 1
[roots]
v = "."
[[claims]]
id = "c1"
files = ["v:../outside.md"]
expect = "x"
"""
            )

    def test_cli_exit_codes(self) -> None:
        path = self.root / "contracts.toml"
        path.write_text(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "warn-only"
files = ["v:docs/stale.md"]
expect = "{EXPECT}"
severity = "warn"
""",
            encoding="utf-8",
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["check", "--config", str(path)]), 0)
            self.assertEqual(main(["check", "--config", str(path), "--strict"]), 1)

    def test_bound_test_must_pass(self) -> None:
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "ok.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
        (self.root / "scripts" / "bad.py").write_text(
            "print('boom')\nraise SystemExit(3)\n", encoding="utf-8"
        )
        ok = self._config(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "ok"
files = ["v:docs/good.md"]
expect = "{EXPECT}"
test = "v:scripts/ok.py"
"""
        )
        self.assertEqual(check(ok), [])

        bad = self._config(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "bad"
files = ["v:docs/good.md"]
expect = "{EXPECT}"
test = "v:scripts/bad.py"
"""
        )
        findings = check(bad)
        self.assertEqual([(f.kind, f.actual) for f in findings], [("test-failed", "3")])
        self.assertIn("boom", findings[0].message)
        self.assertEqual(check(bad, run_tests=False), [])

    def test_require_tests_accepts_explicit_no_test_reason(self) -> None:
        config = self._config(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "c1"
files = ["v:docs/good.md"]
expect = "{EXPECT}"
no_test = "phrase is checked directly; no behavior to execute"
"""
        )
        self.assertEqual(check(config, require_tests=True), [])

    def test_require_tests_reports_missing_test(self) -> None:
        config = self._config(
            f"""version = 1
[roots]
v = "."
[[claims]]
id = "c1"
files = ["v:docs/good.md"]
expect = "{EXPECT}"
"""
        )
        findings = check(config, require_tests=True)
        self.assertEqual([f.kind for f in findings], ["test-missing"])

    def test_rejects_both_test_and_no_test(self) -> None:
        (self.root / "scripts").mkdir(exist_ok=True)
        (self.root / "scripts" / "ok.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
        with self.assertRaises(ContractError):
            self._config(
                f"""version = 1
[roots]
v = "."
[[claims]]
id = "c1"
files = ["v:docs/good.md"]
expect = "{EXPECT}"
test = "v:scripts/ok.py"
no_test = "both"
"""
            )


if __name__ == "__main__":
    unittest.main()
