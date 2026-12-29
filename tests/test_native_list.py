"""Native x64 list slice: literals, dynamic display, indexing and mutation.

The accepted subset follows Aster's X-0.1.5 first-hand list answers.  Lists
are heterogeneous at runtime; an element read has static type ANY and is
therefore usable for display, copying and containment, not arithmetic.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock
import uuid

from xcf.diagnostics import DiagnosticError
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class NativeListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-list-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, name: str, source: str) -> Path:
        exe = self.tmp / f"{name}.exe"
        module = Compiler().frontend(source, f"<{name}>")
        Compiler(NativeBackend()).build_ir(module, exe)
        return exe

    def run_source(self, name: str, source: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([str(self.build(name, source))], capture_output=True, timeout=20)

    def assert_lines(self, name: str, source: str, expected: list[str]) -> None:
        result = self.run_source(name, source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8"), "\n".join(expected) + "\n")

    def test_literal_tags_display_str_and_dynamic_print(self) -> None:
        source = (
            "a = [int(7), loint(8), float(1.25), floats(2.5), double(3.5), \"hi\"]\n"
            "printif(a)\n"
            "printif(str(a))\n"
            "printif(a[0])\n"
            "printif(a[1])\n"
            "printif(a[2])\n"
            "printif(a[3])\n"
            "printif(a[4])\n"
            "printif(a[5])\n"
            "printif(str(a[5]))\n"
        )
        self.assert_lines(
            "tags", source,
            [
                '[7, 8, 1.25, 2.50, 3.50, "hi"]',
                '[7, 8, 1.25, 2.50, 3.50, "hi"]',
                "7", "8", "1.25", "2.50", "3.50", "hi", '"hi"',
            ],
        )

    def test_empty_list_and_quoted_string_escape_display(self) -> None:
        source = (
            "empty = []\n"
            "printif(empty)\n"
            "printif(len(empty))\n"
            "empty.append(3)\n"
            "printif(empty)\n"
            r'''a = [1, "a\\b", "q\"z", "line\nnext"]''' "\n"
            "printif(a)\n"
            "printif(a[1])\n"
            "printif(str(a[1]))\n"
        )
        self.assert_lines(
            "escapes", source,
            [
                "[]", "0", "[3]",
                r'[1, "a\\b", "q\"z", "line\nnext"]',
                r"a\b", r'"a\\b"',
            ],
        )

    def test_growth_alias_negative_index_and_nested_alias(self) -> None:
        source = (
            "a = []\n"
            "for i in 12:\n"
            "    a.append(i)\n"
            "printif(len(a))\n"
            "a[-1] = 99\n"
            "b = a.lst\n"
            "b.append(100)\n"
            "printif(a)\n"
            "outer = [a.lst]\n"
            "a[0] = 7\n"
            "printif(outer)\n"
            "printif(str(outer))\n"
            "printif(len(b))\n"
        )
        expected_before = "[" + ", ".join(map(str, list(range(12)) + [99, 100])) + "]"
        expected_after = "[7, " + ", ".join(map(str, list(range(1, 12)) + [99, 100])) + "]"
        self.assert_lines(
            "growth", source,
            ["13", expected_before, f"[{expected_after}]", f"[{expected_after}]", "14"],
        )

    def test_dynamic_copy_append_assignment_and_retagging(self) -> None:
        source = (
            "a = [1]\n"
            "a.append(a[0])\n"
            "a[0] = a[-1]\n"
            "printif(a)\n"
            "c = a[0]\n"
            "printif(c)\n"
            "a[0] = \"x\"\n"
            "a.append(a[0])\n"
            "printif(a)\n"
            "s = [\"x\"]\n"
            "printif(s[0])\n"
            "printif(str(s[0]))\n"
        )
        self.assert_lines(
            "dynamic", source,
            ["[1, 1]", "1", '["x", 1, "x"]', "x", '"x"'],
        )

    def test_runtime_index_errors_are_xnat05_exit4(self) -> None:
        cases = {
            "get_high": "a = [1, 2]\nprintif(a[2])\n",
            "get_low": "a = [1, 2]\nprintif(a[-3])\n",
            "set_high": "a = [1, 2]\na[2] = 9\n",
            "append_arg": "a = [1, 2]\na.append(a[5])\n",
            "empty": "a = []\nprintif(a[0])\n",
        }
        for name, source in cases.items():
            with self.subTest(name=name):
                result = self.run_source("error-" + name, source)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"runtime error XNAT05: list index out of range\n")
        flushed = self.run_source("error-flush", "a = [1]\nprintif(\"before\")\na[4] = 0\n")
        self.assertEqual(flushed.returncode, 4)
        self.assertEqual(flushed.stdout, b"before\n")
        self.assertEqual(flushed.stderr, b"runtime error XNAT05: list index out of range\n")

    def test_static_nested_alias_index_and_any_boundaries(self) -> None:
        cases = (
            ("a = [1]\nb = [a]\n", "XV3219"),
            ('a = [1]\nprintif(a["x"])\n', "XV3219"),
            ('a = [1]\na["x"] = 2\n', "XV3219"),
            ('a = [1]\na.append(1, 2)\n', "XV2001"),
            ('a = [1, "x"]\nc = a[0]\nprintif(c + 1)\n', "XV3203"),
        )
        for source, code in cases:
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source)
            self.assertEqual(caught.exception.code, code)
        # Explicit .lst is the only accepted spelling for a nested list value.
        good = "a = [1, 2]\nb = [0, a.lst]\nprintif(b)\n"
        module = Compiler().frontend(good)
        self.assertIn('"kind": "ir.list_literal"', module.to_json())

    def test_ir_shape_for_list_like_operations(self) -> None:
        source = (
            "a = [1, 2]\n"
            "a.append(3)\n"
            "a[0] = 7\n"
            "printif(a)\n"
        )
        module = Compiler().frontend(source)
        obj = json.loads(module.to_json())
        kinds = [stmt["kind"] for stmt in obj["statements"]]
        self.assertEqual(kinds, ["ir.assign", "ir.list_append", "ir.list_set", "ir.print"])
        literal = obj["statements"][0]["expression"]
        self.assertEqual(literal["kind"], "ir.list_literal")
        self.assertEqual(len(literal["items"]), 2)

    def test_native_list_build_uses_no_host_compiler_or_interpreter(self) -> None:
        source = (
            "a = [1, \"x\"]\n"
            "a.append(3.5)\n"
            "b = [a.lst, 9]\n"
            "printif(b)\n"
        )
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            exe = self.build("isolated", source)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stdout, b'[[1, "x", 3.50], 9]\n')

    def test_explicit_cpp_backend_still_reports_list_unsupported(self) -> None:
        module = Compiler().frontend("a = [1]\nprintif(a)\n")
        with self.assertRaises(Exception) as caught:
            Compiler(CppBackend()).build_ir(module, self.tmp / "cpp-list.exe")
        self.assertIn("list", str(caught.exception).lower())


if __name__ == "__main__":
    unittest.main()
