"""Native x86-64 lowering and runtime checks for float/floats/double.

The language bounds all three floating types to the closed interval
[-2**32, +2**32].  These tests exercise only the default own backend and
its generated PE files; no C++ diagnostic backend is involved.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import struct
import subprocess
import unittest
from unittest import mock
import uuid

from xlang.backends.native import NativeBackend
from xlang.driver import Compiler, compile_file


ROOT = Path(__file__).resolve().parents[1]
LIMIT = 2 ** 32


class NativeFloatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-float-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, name: str, source: str) -> Path:
        path = self.tmp / f"{name}.x"
        path.write_text("#xiflook<>\n" + source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        self.compiler.build_ir(compile_file(str(path)), exe)
        return exe

    def run_source(self, name: str, source: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [str(self.build(name, source))], capture_output=True, timeout=20
        )

    def assert_lines(self, name: str, source: str, expected: list[str]) -> None:
        result = self.run_source(name, source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8").splitlines(), expected)

    def test_widths_arithmetic_formatting_and_negation(self) -> None:
        source = (
            "a = float(1.25)\n"
            "b = floats(2.25)\n"
            "c = double(3.5)\n"
            "printif(a * 2.0)\n"
            "printif(b + floats(0.5))\n"
            "printif(c - double(0.25))\n"
            "printif(float(1.0) / float(3.0))\n"
            "printif(float(2.0) / float(3.0))\n"
            "printif(str(floats(-1.25)))\n"
            "printif(float(1.25) + float(2.5))\n"
            "printif(-a)\n"
            "printif(-b)\n"
            "printif(-c)\n"
            "printif(floats(2.0) * floats(3.0))\n"
            "printif(double(-7.0) / double(2.0))\n"
            "printif(float(0.0) / float(5.0))\n"
            "printif(-float(0.0))\n"
        )
        self.assert_lines(
            "arithmetic", source,
            [
                "2.50", "2.75", "3.25", "0.33", "0.67", "-1.25", "3.75",
                "-1.25", "-2.25", "-3.50", "6.00", "-3.50", "0.00", "0.00",
            ],
        )

    def test_two_decimal_formatting_matches_reference_rounding(self) -> None:
        source = (
            "printif(float(1.065))\n"
            "printif(double(1.065))\n"
            "printif(double(0.335))\n"
            "printif(floats(1.065))\n"
            "printif(double(2.675))\n"
            "printif(double(-1.065))\n"
            "printif(double(-0.004))\n"
            "printif(double(0.004))\n"
            "printif(double(0.005))\n"
            "printif(double(0.006))\n"
            "printif(double(-0.005))\n"
            "printif(double(-0.006))\n"
            "printif(float(-0.0))\n"
            "printif(floats(-0.0))\n"
            "printif(double(999999.995))\n"
            "printif(double(123456.785))\n"
            "printif(str(double(0.335)))\n"
        )
        self.assert_lines(
            "format-rounding", source,
            [
                "1.07", "1.06", "0.34", "1.06", "2.67", "-1.06", "0.00",
                "0.00", "0.01", "0.01", "-0.01", "-0.01", "0.00", "0.00",
                "999999.99", "123456.79", "0.34",
            ],
        )

    def test_explicit_conversions_truncate_toward_zero(self) -> None:
        source = (
            "printif(int(float(15.6)))\n"
            "printif(int(floats(-15.6)))\n"
            "printif(int(double(-2.6)))\n"
            "printif(loint(float(-2.6)))\n"
            "printif(loint(double(-4294967295.75)))\n"
            "printif(loint(float(4294967296)))\n"
            "printif(int(floats(4294967296)))\n"
            "printif(float(loint(-16)))\n"
            "printif(floats(int(-7)))\n"
            "printif(double(int(7)))\n"
            "printif(float(floats(1.25)))\n"
            "printif(floats(float(1.25)))\n"
            "printif(double(float(2.5)))\n"
        )
        self.assert_lines(
            "conversions", source,
            [
                "15", "-15", "-2", "-2", "-4294967295", "4294967296",
                "4294967296", "-16.00", "-7.00", "7.00", "1.25", "1.25", "2.50",
            ],
        )

    def test_mixed_numeric_comparisons_in_both_orders(self) -> None:
        narrow = struct.unpack("<f", struct.pack("<f", 0.1))[0]
        pairs = [
            ("float(1.25)", "floats(1.25)", 1.25, 1.25),
            ("double(-2.5)", "float(-2.5)", -2.5, -2.5),
            ("float(0.1)", "floats(0.1)", narrow, 0.1),
            ("loint(-4294967296)", "float(-4294967296)", -LIMIT, -LIMIT),
            ("loint(18446744073709551616)", "floats(4294967296)", 2 ** 64, LIMIT),
            ("loint(0)", "double(0.0)", 0, 0.0),
            ("int(4294967296)", "double(4294967296)", LIMIT, LIMIT),
        ]
        operators = ("==", "!=", "<", "<=", ">", ">=")
        lines: list[str] = []
        expected: list[str] = []
        for left_src, right_src, left_val, right_val in pairs:
            for a, b, x, y in (
                (left_src, right_src, left_val, right_val),
                (right_src, left_src, right_val, left_val),
            ):
                for op in operators:
                    result = {
                        "==": x == y, "!=": x != y,
                        "<": x < y, "<=": x <= y,
                        ">": x > y, ">=": x >= y,
                    }[op]
                    expected.append("1" if result else "0")
                    lines.extend((
                        f"if {a} {op} {b}:", "    printif(1)",
                        "else:", "    printif(0)",
                    ))
        result = self.run_source("comparisons", "\n".join(lines) + "\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode().splitlines(), expected)

    def test_closed_bounds_accept_both_endpoints_and_just_inside_values(self) -> None:
        source = (
            "printif(float(4294967296))\n"
            "printif(float(-4294967296))\n"
            "printif(floats(4294967296))\n"
            "printif(floats(-4294967296))\n"
            "printif(double(4294967296))\n"
            "printif(double(-4294967296))\n"
            "printif(floats(2147483648) + floats(2147483648))\n"
            "printif(double(4294967295) + double(1))\n"
            "printif(float(-2147483648) - float(2147483648))\n"
        )
        self.assert_lines(
            "bounds", source,
            [
                "4294967296.00", "-4294967296.00", "4294967296.00",
                "-4294967296.00", "4294967296.00", "-4294967296.00",
                "4294967296.00", "4294967296.00", "-4294967296.00",
            ],
        )

    def test_runtime_overflow_and_zero_divisor_exit_four_with_diagnostics(self) -> None:
        cases = {
            "float-add": (
                "x = float(4294967296)\nprintif(x + x)\n",
                b"runtime error XRT04: float overflow in +\n",
            ),
            "floats-sub": (
                "x = floats(4294967296)\nprintif(-x - floats(1))\n",
                b"runtime error XRT04: floats overflow in -\n",
            ),
            "double-mul": (
                "x = double(4294967296)\nprintif(x * double(2))\n",
                b"runtime error XRT04: double overflow in *\n",
            ),
            "floats-div-overflow": (
                "x = floats(4294967296)\nprintif(x / floats(0.5))\n",
                b"runtime error XRT04: floats overflow in /\n",
            ),
            "float-negative-zero": (
                "z = float(0.0)\ny = -z\nprintif(float(1) / y)\n",
                b"runtime error XRT04: float overflow in division by zero\n",
            ),
            "floats-zero": (
                "printif(floats(1) / floats(0))\n",
                b"runtime error XRT04: floats overflow in division by zero\n",
            ),
            "double-zero": (
                "printif(double(1) / double(0))\n",
                b"runtime error XRT04: double overflow in division by zero\n",
            ),
            "loint-to-float": (
                "x = loint(4294967297)\nprintif(float(x))\n",
                b"runtime error XRT04: float overflow in conversion\n",
            ),
            "loint-to-floats": (
                "x = loint(4294967297)\nprintif(floats(x))\n",
                b"runtime error XRT04: floats overflow in conversion\n",
            ),
            "loint-to-double": (
                "x = loint(4294967297)\nprintif(double(x))\n",
                b"runtime error XRT04: double overflow in conversion\n",
            ),
        }
        for name, (source, error) in cases.items():
            with self.subTest(name=name):
                result = self.run_source("error-" + name, source)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, error)
        prefix = self.run_source(
            "error-prefix",
            'printif("before")\nx = double(4294967296)\nprintif(x * double(2))\nprintif("never")\n',
        )
        self.assertEqual(prefix.returncode, 4)
        self.assertEqual(prefix.stdout, b"before\n")
        self.assertEqual(
            prefix.stderr, b"runtime error XRT04: double overflow in *\n"
        )

    def test_typed_functions_with_floating_parameters_locals_and_returns(self) -> None:
        source = (
            "dif add3(a: int, b: loint, c: float) -> float:\n"
            "    aa = loint(a)\n"
            "    z = aa + b\n"
            "    y = loint(c)\n"
            "    out = float(z) + c + float(y)\n"
            "    ruturn out\n"
            "\n"
            "dif add_dist(a: float, b: float) -> float:\n"
            "    ruturn a + b\n"
            "\n"
            "dif avg2(a: floats, b: double) -> floats:\n"
            "    ruturn (a + floats(b)) / floats(2)\n"
            "\n"
            "dif scale_d(a: double, b: double) -> double:\n"
            "    ruturn a * b\n"
            "\n"
            "dif tail_sum(n: int) -> floats:\n"
            "    if n <= 0:\n"
            "        ruturn floats(0.0)\n"
            "    ruturn floats(0.5) + tail_sum(n - 1)\n"
            "\n"
            "printif(add3(2, loint(3), 1.25))\n"
            "printif(add_dist(float(1.25), float(2.5)))\n"
            "printif(avg2(floats(1.0), double(2.0)))\n"
            "printif(scale_d(double(1.5), double(2.0)))\n"
            "printif(tail_sum(5))\n"
        )
        self.assert_lines(
            "typed-functions", source,
            ["7.25", "3.75", "1.50", "3.00", "2.50"],
        )

    def test_native_float_build_uses_no_host_compiler_or_interpreter(self) -> None:
        source = (
            "dif add_dist(a: float, b: float) -> float:\n"
            "    ruturn a + b\n"
            "x = add_dist(float(1.25), float(2.5))\n"
            "printif(x)\n"
            "printif(double(0.335))\n"
        )
        path = self.tmp / "no-host-float.x"
        path.write_text("#xiflook<>\n" + source, encoding="utf-8")
        target = self.tmp / "no-host-float.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            self.compiler.build_ir(compile_file(str(path)), target)
        result = subprocess.run([str(target)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"3.75\n0.34\n")


if __name__ == "__main__":
    unittest.main()
