"""Pure-X dif integer foundations: sign, parity, digit count, integer roots."""
from __future__ import annotations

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
NEW_FUNCTIONS = (
    "x_sign",
    "x_is_even",
    "x_digit_count",
    "x_isqrt",
    "x_is_perfect_square",
)


class DifSourceLibraryIntegerFoundationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / (
            "dif-library-integer-foundations-" + uuid.uuid4().hex[:8]
        )
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_foundations_are_x_dif_only_and_not_astdio_exports(self) -> None:
        path, text = bl.read_source_library("xalg.xh")
        self.assertEqual(path, ROOT / "lib" / "xalg.xh")
        program = Parser(text, str(path)).parse()
        self.assertEqual(program.statements, ())
        names = [fn.name for fn in program.functions]
        for name in NEW_FUNCTIONS:
            self.assertEqual(names.count(name), 1, name)
        descriptor = __import__("json").loads(
            bl.load_library("astdio.xh").path.read_text(encoding="utf-8")
        )
        for name in NEW_FUNCTIONS:
            self.assertNotIn(name, descriptor["exports"])
            self.assertNotIn(name, descriptor["declared_only"])

    def test_foundations_compile_native_and_return_checked_values(self) -> None:
        cases = {
            "x_sign": [(-10, -1), (0, 0), (7, 1), (4294967296, 1), (-4294967296, -1)],
            "x_is_even": [(-4, 1), (-3, 0), (0, 1), (1, 0), (2, 1), (4294967296, 1)],
            "x_digit_count": [
                (0, 1), (5, 1), (10, 2), (12345, 5), (-987, 3),
                (-4294967296, 10), (4294967296, 10),
            ],
            "x_isqrt": [
                (-1, 0), (0, 0), (1, 1), (2, 1), (3, 1), (4, 2),
                (8, 2), (9, 3), (15, 3), (16, 4), (24, 4), (25, 5),
                (99, 9), (100, 10), (65535, 255), (65536, 256),
                (4294967295, 65535), (4294967296, 65536),
            ],
            "x_is_perfect_square": [
                (-4, 0), (0, 1), (1, 1), (2, 0), (4, 1), (15, 0),
                (16, 1), (4294967295, 0), (4294967296, 1),
            ],
        }
        lines = ["#xiflook<xdif.xh, xalg.xh>"]
        expected = []
        for name, pairs in cases.items():
            for argument, value in pairs:
                lines.append(f"printif({name}({argument}))")
                expected.append(str(value))
        source = "\n".join(lines) + "\n"
        exe = self.tmp / "integer-foundations.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("host tool invoked")):
            module = self.compiler.frontend(source, str(self.tmp / "integer-foundations.x"))
            self.compiler.backend.build(module, exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8"), "\n".join(expected) + "\n")

    def test_foundations_compose_in_conditions_and_loops(self) -> None:
        source = (
            "#xiflook<xalg.xh, xdif.xh>\n"
            "if x_sign(-2) == -1:\n"
            "    printif(\"sign-ok\")\n"
            "if x_is_even(-4) == 1:\n"
            "    printif(\"parity-ok\")\n"
            "if x_digit_count(-4294967296) == 10:\n"
            "    printif(\"digits-ok\")\n"
            "n = 0\n"
            "squares = 0\n"
            "while n <= 100:\n"
            "    if x_is_perfect_square(n) == 1:\n"
            "        squares = squares + 1\n"
            "    n = n + 1\n"
            "printif(squares)\n"
            "printif(x_isqrt(4294967296))\n"
        )
        exe = self.tmp / "integer-foundations-conditions.exe"
        module = self.compiler.frontend(source, str(self.tmp / "integer-foundations-foreach.x"))
        self.compiler.backend.build(module, exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"sign-ok\nparity-ok\ndigits-ok\n11\n65536\n")


if __name__ == "__main__":
    unittest.main()
