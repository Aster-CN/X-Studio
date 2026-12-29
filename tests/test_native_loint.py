"""Native x86-64 backend checks for bounded signed 128-bit ``loint``.

The front end defines ``loint`` on the closed interval [-2**64, +2**64].
These tests exercise the own native lowering and runtime helpers, including
the cases where a value is valid but a 64-bit register cannot hold it alone.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock
import uuid

from xlang.backends.native import NativeBackend
from xlang.driver import Compiler, compile_file


ROOT = Path(__file__).resolve().parents[1]
MIN = -(2 ** 64)
MAX = 2 ** 64


class NativeLointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-loint-" + uuid.uuid4().hex[:8])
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

    def test_arithmetic_truncating_division_remainder_and_output(self) -> None:
        source = (
            "printif(loint(200) + loint(-3))\n"
            "printif(loint(200) - loint(-3))\n"
            "printif(loint(7) * loint(-11))\n"
            "printif(loint(200) / loint(-3))\n"
            "printif(loint(-200) % loint(3))\n"
            "printif(loint(200) % loint(-3))\n"
            "printif(loint(-7) / loint(3))\n"
            "printif(loint(-6) % loint(3))\n"
            "printif(-loint(-123))\n"
            "printif(str(loint(-9876543210123456789)))\n"
            "printif(int(loint(-4294967295)))\n"
            "printif(loint(7) + loint(35))\n"
            "printif(loint(35) - loint(7))\n"
        )
        self.assert_lines(
            "arithmetic",
            source,
            [
                "197", "203", "-77", "-66", "-2", "2", "-2", "0", "123",
                "-9876543210123456789", "-4294967295", "42", "28",
            ],
        )

    def test_closed_bounds_and_unsigned_128_magnitudes(self) -> None:
        source = (
            "printif(loint(18446744073709551616))\n"
            "printif(loint(-18446744073709551616))\n"
            "printif(loint(18446744073709551615))\n"
            "printif(loint(-18446744073709551615))\n"
            "printif(-loint(-18446744073709551616))\n"
            "printif(loint(-18446744073709551616) / loint(-1))\n"
            "printif(loint(18446744073709551616) / loint(-1))\n"
            "printif(-loint(18446744073709551616))\n"
            "printif(loint(-18446744073709551616) % loint(-1))\n"
            "printif(loint(18446744073709551616) % loint(-1))\n"
            "printif(loint(18446744073709551616) / loint(18446744073709551616))\n"
            "printif(loint(18446744073709551616) / loint(18446744073709551615))\n"
            "printif(loint(18446744073709551616) % loint(18446744073709551615))\n"
            "printif(loint(-18446744073709551616) % loint(18446744073709551615))\n"
            "printif(loint(9223372036854775808) * loint(2))\n"
            "printif(loint(-9223372036854775808) * loint(2))\n"
            "printif(loint(18446744073709551616) * loint(0))\n"
        )
        self.assert_lines(
            "bounds",
            source,
            [
                str(MAX), str(MIN), str(MAX - 1), str(MIN + 1), str(MAX),
                str(MAX), str(MIN), str(MIN), "0", "0", "1", "1", "1", "-1",
                str(MAX), str(MIN), "0",
            ],
        )

    def test_mixed_int_loint_comparisons_in_both_orders(self) -> None:
        lines: list[str] = []
        expected: list[str] = []
        values = [MIN, -4294967296, -1, 0, 1, 4294967296, MAX]
        smalls = [-4294967296, -1, 0, 1, 4294967296]
        for wide in values:
            for small in smalls:
                for op in ("==", "!=", "<", "<=", ">", ">="):
                    result = {
                        "==": wide == small, "!=": wide != small,
                        "<": wide < small, "<=": wide <= small,
                        ">": wide > small, ">=": wide >= small,
                    }[op]
                    expected.append("1" if result else "0")
                    lines.append(
                        f"if loint({wide}) {op} {small}:\n    printif(1)\n"
                        "else:\n    printif(0)"
                    )
        result = self.run_source("mixed-comparisons", "\n".join(lines) + "\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode().splitlines(), expected)

    def test_typed_functions_recursion_and_cross_domain_conversion(self) -> None:
        source = (
            "dif sumto(n: loint) -> loint:\n"
            "    if n <= loint(0):\n"
            "        ruturn loint(0)\n"
            "    ruturn n + sumto(n - loint(1))\n"
            "dif widen(x: int) -> loint:\n"
            "    ruturn loint(x) + loint(4294967296)\n"
            "dif fib(n: loint) -> loint:\n"
            "    if n <= loint(1):\n"
            "        ruturn n\n"
            "    ruturn fib(n - loint(1)) + fib(n - loint(2))\n"
            "printif(sumto(loint(100)))\n"
            "printif(widen(2))\n"
            "printif(fib(loint(20)))\n"
            "printif(-loint(-4294967296))\n"
            "printif(int(loint(-4294967296)))\n"
        )
        self.assert_lines(
            "typed-functions", source,
            ["5050", "4294967298", "6765", "4294967296", "-4294967296"],
        )

    def test_cyclic_boundaries_and_remaining_runtime_errors(self) -> None:
        cyclic = {
            "add-max": (
                "printif(loint(18446744073709551616) + loint(1))\n",
                "-18446744073709551616",
            ),
            "add-min": (
                "printif(loint(-18446744073709551616) + loint(-1))\n",
                "18446744073709551616",
            ),
            "sub-max": (
                "printif(loint(18446744073709551616) - loint(-1))\n",
                "-18446744073709551616",
            ),
            "sub-min": (
                "printif(loint(-18446744073709551616) - loint(1))\n",
                "18446744073709551616",
            ),
            "mul-max": (
                "printif(loint(18446744073709551616) * loint(2))\n",
                "-1",
            ),
            "mul-min": (
                "printif(loint(-18446744073709551616) * loint(2))\n",
                "1",
            ),
        }
        for name, (source, expected) in cyclic.items():
            with self.subTest(name=name):
                result = self.run_source("cyclic-" + name, source)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertEqual(result.stdout.decode().strip(), expected)
        errors = {
            "div-zero": (
                "printif(loint(-18446744073709551616) / loint(0))\n",
                b"runtime error XRT02: int loint division by zero\n",
            ),
            "mod-zero": (
                "printif(loint(18446744073709551616) % loint(0))\n",
                b"runtime error XRT02: int loint modulo by zero\n",
            ),
            "to-int-high": (
                "printif(int(loint(4294967297)))\n",
                b"runtime error XRT04: int overflow in conversion\n",
            ),
            "to-int-low": (
                "printif(int(loint(-4294967297)))\n",
                b"runtime error XRT04: int overflow in conversion\n",
            ),
        }
        for name, (source, error) in errors.items():
            with self.subTest(name=name):
                result = self.run_source("error-" + name, source)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stderr, error)
        prefix = self.run_source(
            "cyclic-prefix",
            'printif("before")\nprintif(loint(18446744073709551616) + loint(1))\n'
            'printif("after")\n',
        )
        self.assertEqual(prefix.returncode, 0, prefix.stderr)
        self.assertEqual(prefix.stderr, b"")
        self.assertEqual(prefix.stdout, b"before\n-18446744073709551616\nafter\n")

    def test_native_loint_build_uses_no_host_compiler_or_interpreter(self) -> None:
        source = (
            'printif(loint(18446744073709551616) - loint(1))\n'
            'printif(str(loint(-18446744073709551616)))\n'
        )
        source_path = self.tmp / "no-host-loint.x"
        source_path.write_text("#xiflook<>\n" + source, encoding="utf-8")
        target = self.tmp / "no-host-loint.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            self.compiler.build_ir(compile_file(str(source_path)), target)
        result = subprocess.run([str(target)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"18446744073709551615\n-18446744073709551616\n")


if __name__ == "__main__":
    unittest.main()
