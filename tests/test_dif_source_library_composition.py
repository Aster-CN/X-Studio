"""Cross-library use of pure X ``dif`` definitions: xalg depends on xdif."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xcf.diagnostics import DiagnosticError
from xlang import basiclib as bl
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.parser import Parser


ROOT = Path(__file__).resolve().parents[1]


class DifSourceLibraryCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dif-library-compose-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_xalg_is_an_explicit_allowlisted_second_source_library(self) -> None:
        self.assertIn("xalg.xh", bl.SOURCE_LIBRARY_NAMES)
        self.assertEqual(
            bl.resolve_libraries("#xiflook<xdif.xh, xalg.xh>\nprintif(1)\n"),
            ("astdio.xh", "xdif.xh", "xalg.xh"),
        )
        path, text = bl.read_source_library("xalg.xh")
        self.assertEqual(path, ROOT / "lib" / "xalg.xh")
        program = Parser(text, str(path)).parse()
        self.assertEqual(program.statements, ())
        self.assertEqual(
            [fn.name for fn in program.functions],
            [
                "x_min",
                "x_max",
                "x_lcm",
                "x_power",
                "x_factorial",
                "x_fibonacci",
                "x_is_prime",
                "x_digit_sum",
                "x_sign",
                "x_is_even",
                "x_digit_count",
                "x_isqrt",
                "x_is_perfect_square",
            ],
        )

    def test_native_build_runs_cross_library_dif_calls(self) -> None:
        source = (
            "#xiflook<xdif.xh, xalg.xh>\n"
            "printif(x_min(-7, 3))\n"
            "printif(x_max(-7, 3))\n"
            "printif(x_lcm(4, 6))\n"
            "printif(x_lcm(-21, 6))\n"
            "printif(x_lcm(-4, -6))\n"
            "printif(x_lcm(0, 9))\n"
            "printif(x_lcm(9, 0))\n"
            "printif(x_power(2, 10))\n"
            "printif(x_power(5, 0))\n"
            "printif(x_power(3, -2))\n"
            "printif(x_power(-2, 3))\n"
        )
        exe = self.tmp / "xalg-native.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("host tool invoked")):
            module = self.compiler.frontend(source, str(self.tmp / "xalg-use.x"))
            self.compiler.backend.build(module, exe)
        self.assertEqual(
            [fn.name for fn in module.functions],
            [
                "x_abs",
                "x_gcd",
                "x_repeat",
                "x_clamp",
                "x_min",
                "x_max",
                "x_lcm",
                "x_power",
                "x_factorial",
                "x_fibonacci",
                "x_is_prime",
                "x_digit_sum",
                "x_sign",
                "x_is_even",
                "x_digit_count",
                "x_isqrt",
                "x_is_perfect_square",
            ],
        )
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "-7\n3\n12\n42\n12\n0\n0\n1024\n1\n0\n-8\n",
        )

    def test_header_order_does_not_make_dependency_order_significant(self) -> None:
        source = "#xiflook<xalg.xh, xdif.xh>\nprintif(x_lcm(6, 8))\n"
        module = self.compiler.frontend(source, str(self.tmp / "xalg-reversed.x"))
        exe = self.tmp / "xalg-reversed.exe"
        self.compiler.backend.build(module, exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"24\n")

    def test_xalg_alone_reports_missing_xdif_dependency(self) -> None:
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend(
                "#xiflook<xalg.xh>\nprintif(x_min(1, 2))\n",
                str(self.tmp / "xalg-without-xdif.x"),
            )
        self.assertEqual(caught.exception.code, "XV3213")
        span = caught.exception.diagnostic.span
        self.assertIsNotNone(span)
        self.assertTrue(span.source.endswith("xalg.xh"), span.source)
        self.assertIn("x_abs", caught.exception.diagnostic.message)


if __name__ == "__main__":
    unittest.main()
