"""Pure-X dif source-library numeric extensions and their explicit boundaries."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xlang import basiclib as bl
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.parser import Parser


ROOT = Path(__file__).resolve().parents[1]


class DifSourceLibraryNumericTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dif-library-numeric-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_extended_functions_are_x_dif_only_and_not_astdio_exports(self) -> None:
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
        # The official descriptor stays a partial basic-library record; these
        # author functions are an explicitly requested source library instead.
        descriptor = json.loads(
            bl.load_library("astdio.xh").path.read_text(encoding="utf-8")
        )
        for name in ("x_factorial", "x_fibonacci", "x_is_prime", "x_digit_sum"):
            self.assertNotIn(name, descriptor["exports"])
            self.assertNotIn(name, descriptor["declared_only"])

    def test_extended_numeric_functions_compile_native_and_return_values(self) -> None:
        source = (
            "#xiflook<xdif.xh, xalg.xh>\n"
            "printif(x_factorial(0))\n"
            "printif(x_factorial(1))\n"
            "printif(x_factorial(5))\n"
            "printif(x_factorial(10))\n"
            "printif(x_factorial(-3))\n"
            "printif(x_fibonacci(0))\n"
            "printif(x_fibonacci(1))\n"
            "printif(x_fibonacci(2))\n"
            "printif(x_fibonacci(10))\n"
            "printif(x_fibonacci(20))\n"
            "printif(x_fibonacci(-4))\n"
            "printif(x_is_prime(-7))\n"
            "printif(x_is_prime(0))\n"
            "printif(x_is_prime(1))\n"
            "printif(x_is_prime(2))\n"
            "printif(x_is_prime(3))\n"
            "printif(x_is_prime(4))\n"
            "printif(x_is_prime(97))\n"
            "printif(x_is_prime(4294967291))\n"
            "printif(x_is_prime(4294967296))\n"
            "printif(x_digit_sum(0))\n"
            "printif(x_digit_sum(12345))\n"
            "printif(x_digit_sum(-987))\n"
            "printif(x_digit_sum(-4294967296))\n"
            "printif(x_digit_sum(4294967296))\n"
        )
        exe = self.tmp / "xalg-numeric.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("host tool invoked")):
            module = self.compiler.frontend(source, str(self.tmp / "xalg-numeric-use.x"))
            self.compiler.backend.build(module, exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "1\n1\n120\n3628800\n0\n"
            "0\n1\n1\n55\n6765\n0\n"
            "0\n0\n0\n1\n1\n0\n1\n1\n0\n"
            "0\n15\n24\n58\n58\n",
        )

    def test_extended_integer_result_works_in_conditions(self) -> None:
        source = (
            "#xiflook<xalg.xh, xdif.xh>\n"
            "if x_is_prime(97) == 1:\n"
            "    printif(\"prime-ok\")\n"
            "else:\n"
            "    printif(\"prime-bad\")\n"
            "n = 6\n"
            "if x_is_prime(n) == 1:\n"
            "    printif(\"unexpected\")\n"
            "if x_factorial(5) == 120:\n"
            "    printif(\"factorial-ok\")\n"
        )
        module = self.compiler.frontend(source, str(self.tmp / "xalg-conditions.x"))
        exe = self.tmp / "xalg-conditions.exe"
        self.compiler.backend.build(module, exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"prime-ok\nfactorial-ok\n")


if __name__ == "__main__":
    unittest.main()
