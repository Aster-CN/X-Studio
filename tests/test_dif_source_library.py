"""Experimental X-authored native library: dif definitions loaded from lib/xdif.xh."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xcf.diagnostics import DiagnosticError
from xlang import basiclib as bl
from xlang.ast import DifFunction
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.parser import Parser


ROOT = Path(__file__).resolve().parents[1]


class DifSourceLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dif-source-library-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def compile(self, name: str, text: str):
        return self.compiler.frontend(text, str(self.tmp / f"{name}.x"))

    def test_source_library_requires_explicit_allowlisted_header(self) -> None:
        self.assertEqual(bl.resolve_libraries('printif(1)\n'), ("astdio.xh",))
        self.assertEqual(
            bl.resolve_libraries('#xiflook<xdif.xh>\nprintif(1)\n'),
            ("astdio.xh", "xdif.xh"),
        )
        # The descriptor loader stays for JSON manifests; source libs use the
        # ordinary X parser and must be explicitly requested.
        with self.assertRaises(ValueError):
            bl.load_library("xdif.xh")
        path, text = bl.read_source_library("xdif.xh")
        self.assertEqual(path, ROOT / "lib" / "xdif.xh")
        self.assertIn("dif x_gcd(", text)

    def test_library_file_contains_only_dif_function_definitions(self) -> None:
        path, text = bl.read_source_library("xdif.xh")
        program = Parser(text, str(path)).parse()
        self.assertEqual(program.statements, ())
        self.assertTrue(program.functions)
        self.assertTrue(all(isinstance(fn, DifFunction) for fn in program.functions))
        self.assertEqual(
            [fn.name for fn in program.functions],
            ["x_abs", "x_gcd", "x_repeat", "x_clamp"],
        )

    def test_native_build_runs_x_authored_library_functions(self) -> None:
        source = (
            "#xiflook<xdif.xh>\n"
            "printif(x_abs(-4294967296))\n"
            "printif(x_abs(4294967296))\n"
            "printif(x_abs(0))\n"
            "printif(x_gcd(84, 30))\n"
            "printif(x_gcd(-84, 30))\n"
            "printif(x_gcd(0, 0))\n"
            'printif(x_repeat("ab", 3))\n'
            'printif("<" + x_repeat("x", 0) + ">")\n'
            "printif(x_clamp(-5, 0, 100))\n"
            "printif(x_clamp(120, 0, 100))\n"
            "printif(x_clamp(42, 0, 100))\n"
        )
        exe = self.tmp / "xdif-native.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("host tool invoked")):
            module = self.compiler.frontend(source, str(self.tmp / "xdif-use.x"))
            built = self.compiler.backend.build(module, exe)
        self.assertTrue(built.exists())
        self.assertEqual([fn.name for fn in module.functions], ["x_abs", "x_gcd", "x_repeat", "x_clamp"])
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "4294967296\n"
            "4294967296\n"
            "0\n"
            "6\n"
            "6\n"
            "0\n"
            "ababab\n"
            "<>\n"
            "0\n"
            "100\n"
            "42\n",
        )

    def test_library_names_are_not_implicitly_available(self) -> None:
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend("printif(x_abs(-1))\n", "no-header.x")
        self.assertEqual(caught.exception.code, "XV3213")

    def test_same_source_top_level_forward_call_rule_still_holds(self) -> None:
        source = "printif(later(2))\ndif later(n: int) -> int:\n    ruturn n\n"
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend(source, "same-source-order.x")
        self.assertEqual(caught.exception.code, "XV3213")

    def test_duplicate_definition_is_diagnosed_not_silently_overridden(self) -> None:
        source = (
            "#xiflook<xdif.xh>\n"
            "dif x_abs(n: int) -> int:\n"
            "    ruturn n\n"
            "printif(x_abs(-1))\n"
        )
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend(source, "duplicate-library-name.x")
        self.assertEqual(caught.exception.code, "XV3103")

    def test_source_library_rejects_top_level_statements_and_nested_headers(self) -> None:
        fake = ROOT / "lib" / "xdif.xh"
        cases = {
            "statement": "printif(1)\n",
            "header": "#xiflook<>\nprintif(1)\n",
        }
        for label, text in cases.items():
            with self.subTest(label=label), mock.patch(
                "xlang.parser.read_source_library", return_value=(fake, text)
            ), self.assertRaises(DiagnosticError) as caught:
                self.compiler.frontend("#xiflook<xdif.xh>\nprintif(1)\n", f"{label}.x")
            self.assertEqual(caught.exception.code, "XV1014")


if __name__ == "__main__":
    unittest.main()
