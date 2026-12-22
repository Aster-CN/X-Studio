"""Tests for the standalone native compiler seed's integer/control-flow slice.

The seed is built during this test from C (only to bootstrap the experiment).
Every executable it emits is then exercised without Python or GCC in PATH,
and its single KERNEL32 import is checked from the PE bytes.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest
import uuid

from xlang.multilang import DEFAULT_GCC


ROOT = Path(__file__).resolve().parents[1]
GCC = Path(DEFAULT_GCC) if Path(DEFAULT_GCC).is_file() else None
if GCC is None:
    found = shutil.which("gcc")
    GCC = Path(found) if found else None


@unittest.skipUnless(sys.platform == "win32" and GCC is not None, "xseed emits Win64 PE; GCC builds the C seed")
class XSeedStandaloneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("xseed-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        env = os.environ.copy()
        env["PATH"] = str(GCC.parent) + os.pathsep + env.get("PATH", "")
        cls.seed = cls.tmp / "xseed.exe"
        built = subprocess.run(
            [str(GCC), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
             str(ROOT / "seed" / "xseed.c"), "-o", str(cls.seed)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=env, timeout=60,
        )
        if built.returncode != 0:
            raise AssertionError("xseed C build failed:\n" + built.stdout + built.stderr)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def compile_seed(self, name: str, source: str) -> tuple[subprocess.CompletedProcess[bytes], Path]:
        path = self.tmp / f"{name}.x"
        path.write_bytes(source.encode("utf-8"))
        exe = self.tmp / f"{name}.exe"
        result = subprocess.run(
            [str(self.seed), "build", str(path), "-o", str(exe)],
            capture_output=True, timeout=15,
        )
        return result, exe

    def build_ok(self, name: str, source: str) -> Path:
        result, exe = self.compile_seed(name, source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertTrue(exe.is_file())
        return exe

    def run_isolated(self, exe: Path) -> subprocess.CompletedProcess[bytes]:
        env = {"PATH": str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"),
               "SystemRoot": os.environ.get("SystemRoot", r"C:\Windows")}
        return subprocess.run([str(exe)], capture_output=True, env=env, timeout=10)

    def test_emits_native_program_with_only_kernel32_import(self) -> None:
        exe = self.build_ok(
            "basic",
            '#xiflook<astdio.xh>\n'
            'a = 20\n'
            'b = 22\n'
            'printif(a + b)\n'
            'printif("hello from xseed")\n'
            'c = (7 - 3) * 6\n'
            'printif(c)\n',
        )
        blob = exe.read_bytes()
        self.assertEqual(blob[:2], b"MZ")
        self.assertEqual(struct.unpack_from("<I", blob, 0x3C)[0], 0x80)
        self.assertEqual(blob[0x80:0x84], b"PE\0\0")
        self.assertEqual(struct.unpack_from("<H", blob, 0x84)[0], 0x8664)
        lower = blob.lower()
        self.assertIn(b"kernel32.dll", lower)
        for name in (b"exitprocess\0", b"getstdhandle\0", b"writefile\0"):
            self.assertIn(name, lower)
        self.assertNotIn(b"api-ms-win-crt", lower)
        self.assertNotIn(b"python", lower)
        self.assertNotIn(b"libgcc", lower)
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"42\nhello from xseed\n24\n")

    def test_integer_precedence_and_signed_division_truncates_toward_zero(self) -> None:
        exe = self.build_ok(
            "signed",
            'a = -5\nb = 3\n'
            'printif(a * b)\nprintif(a / b)\nprintif(a % b)\nprintif(-a)\n'
            'printif(2 + 3 * 4)\nprintif((2 + 3) * 4)\n'
            'printif(-7 / 3)\nprintif(7 % 3)\nprintif(-7 % 3)\n',
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"-15\n-1\n-2\n5\n14\n20\n-2\n1\n-1\n")

    def test_literal_printif_and_string_escapes_utf8(self) -> None:
        exe = self.build_ok(
            "strings",
            'printif("你好，X")\n'
            'printif("a\\tb\\nline2\\\\path\\\"q")\n'
            'printif("")\n'
            'printif(0)\n',
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "你好，X\na\tb\nline2\\path\"q\n\n0\n".encode("utf-8"))

    def test_inclusive_int32_bounds_are_exact(self) -> None:
        exe = self.build_ok(
            "bounds",
            'printif(4294967296)\nprintif(-4294967296)\n'
            'printif(4294967296 - 1)\nprintif(-4294967296 + 1)\n',
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"4294967296\n-4294967296\n4294967295\n-4294967295\n")

    def test_runtime_overflow_is_checked_after_prior_output_and_exits_four(self) -> None:
        for name, source, expected in (
            ("add", 'printif("before")\na = 4294967296\nprintif(a + 1)\nprintif("after")\n', b"before\n"),
            ("negative", 'a = -4294967296\nprintif(a - 1)\n', b""),
            ("multiply", 'a = 4294967296\nprintif(a * 2)\n', b""),
        ):
            with self.subTest(name=name):
                exe = self.build_ok("overflow_" + name, source)
                result = self.run_isolated(exe)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, b"XNS0: native overflow or division by zero\n")

    def test_division_and_modulo_by_zero_are_checked(self) -> None:
        for name, op in (("div", "/"), ("mod", "%")):
            with self.subTest(name=name):
                exe = self.build_ok("by_zero_" + name, f'a = 5\nb = 0\nprintif(a {op} b)\n')
                result = self.run_isolated(exe)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"XNS0: native overflow or division by zero\n")

    def test_unsupported_or_out_of_range_source_is_rejected_without_output(self) -> None:
        invalid = (
            ("include", "#include <stdio.h>\nprintif(1)\n", "unsupported preprocessor"),
            ("literal", "printif(4294967297)\n", "integer literal exceeds int range"),
            ("float", "printif(1.5)\n", "unsupported character"),
            ("xor", "printif(1 ^ 2)\n", "unsupported character"),
            ("strvar", 's = "x"\nprintif(s)\n', "integer-only"),
        )
        for name, source, error in invalid:
            with self.subTest(name=name):
                result, exe = self.compile_seed("bad_" + name, source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(error, result.stderr.decode("utf-8", "replace"))
                self.assertFalse(exe.exists())

    def test_crlf_and_x_comments_are_accepted(self) -> None:
        exe = self.build_ok(
            "crlf",
            "## seed ignores this line\r\n"
            "  ## indented comment\r\n"
            "#xiflook<astdio.xh>\r\n"
            "a = 6\r\n"
            "printif(a * 7)\r\n",
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"42\n")

    def test_if_elif_else_and_ifs_select_the_expected_branch(self) -> None:
        exe = self.build_ok(
            "branches",
            'flag = 4\n'
            'if flag < 0:\n    printif("negative")\n'
            'elif flag == 0:\n    printif("zero")\n'
            'elif flag >= 4:\n    printif("ge-four")\n'
            'else:\n    printif("small")\n'
            'ifs flag == 0:\n    printif("wrong")\n'
            'ifs flag == 4:\n    printif("ifs-hit")\n'
            'else:\n    printif("wrong-else")\n'
            'if false:\n    printif("wrong")\n'
            'elif 2 != 3:\n    printif("ne-hit")\n'
            'else:\n    printif("wrong")\n'
            'if true:\n    printif("true-hit")\n'
            'if flag <= 4:\n    printif("le-hit")\n'
            'if flag > 4:\n    printif("wrong")\n'
            'elif flag != 4:\n    printif("wrong")\n'
            'else:\n    printif("else-hit")\n',
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            b"ge-four\nifs-hit\nne-hit\ntrue-hit\nle-hit\nelse-hit\n",
        )

    def test_while_accumulator_fibonacci_and_overflow_in_loop(self) -> None:
        exe = self.build_ok(
            "loops",
            'a = 0\nb = 1\ni = 0\n'
            'while i < 10:\n    nxt = a + b\n    a = b\n    b = nxt\n    i = i + 1\n'
            'printif(a)\nprintif(i)\n'
            'i = 6\nwhile i < 3:\n    printif("never")\n    i = i + 1\n'
            'printif("loop-done")\n',
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"55\n10\nloop-done\n")
        overflow = self.build_ok(
            "loop-overflow",
            'x = 4294967296\ni = 0\nprintif("before")\n'
            'while i < 2:\n    x = x + 1\n    i = i + 1\nprintif("never")\n',
        )
        result = self.run_isolated(overflow)
        self.assertEqual(result.returncode, 4)
        self.assertEqual(result.stdout, b"before\n")
        self.assertEqual(result.stderr, b"XNS0: native overflow or division by zero\n")

    def test_nested_if_else_binds_to_its_own_dedent_level(self) -> None:
        exe = self.build_ok(
            "nested",
            'a = 1\n'
            'if a == 1:\n'
            '    if a == 2:\n        printif("inner-then-wrong")\n'
            '    else:\n        printif("inner-else")\n'
            'else:\n    printif("outer-else-wrong")\n'
            'if a == 2:\n'
            '    if true:\n        printif("nest-wrong")\n'
            'else:\n    printif("outer-else-bound")\n'
            'if true:\n    if true:\n        i = 0\n'
            '        while i < 3:\n            printif(i)\n            i = i + 1\n'
            'printif("end")\n',
        )
        result = self.run_isolated(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"inner-else\nouter-else-bound\n0\n1\n2\nend\n")

    def test_malformed_flow_and_indentation_are_rejected_without_output(self) -> None:
        invalid = (
            ("elif_after_ifs", "ifs true:\n    printif(1)\nelif false:\n    printif(2)\n", "elif cannot continue"),
            ("dangling_else", "else:\n    printif(1)\n", "unexpected elif/else"),
            ("bad_dedent", "if true:\n    a = 1\n  b = 2\n", "unindent does not match"),
            ("missing_indent", "if true:\nprintif(1)\n", "expected an indented block"),
            ("int_condition", "if 1:\n    printif(1)\n", "condition must be"),
            ("str_compare", 'if "a" == "a":\n    printif(1)\n', "compare two integer expressions"),
            ("bool_var", "b = true\n", "booleans are only conditions"),
        )
        for name, source, error in invalid:
            with self.subTest(name=name):
                result, exe = self.compile_seed("badflow_" + name, source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(error, result.stderr.decode("utf-8", "replace"))
                self.assertFalse(exe.exists())

    def test_version_and_no_host_dependency_markers(self) -> None:
        result = subprocess.run([str(self.seed), "--version"], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), b"xseed 0.2.0")
        exe = self.build_ok(
            "flow_import",
            'i = 0\nwhile i < 2:\n    if i == 0:\n        printif("zero")\n    else:\n        printif("one")\n    i = i + 1\n',
        )
        lower = exe.read_bytes().lower()
        self.assertNotIn(b"python", lower)
        self.assertNotIn(b"libgcc", lower)
        self.assertNotIn(b"api-ms-win-crt", lower)


if __name__ == "__main__":
    unittest.main()
