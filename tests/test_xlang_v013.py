"""X grammar generation 0.1.3: numeric bounds, typed dif, and if-family."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xcf.diagnostics import DiagnosticError
from xlang import M_COMPATIBILITY_GENERATION, X_GRAMMAR_GENERATION
from xlang.backends.cpp import CppBackend
from xlang.driver import Compiler


class X013Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = ROOT / ".testtmp" / ("x013-" + uuid.uuid4().hex)
        cls.root.mkdir(parents=True, exist_ok=True)
        # Explicit legacy C++ checked arithmetic expectations below predate
        # admissibility of cyclic native arithmetic (ADR-0059).
        cls.compiler = Compiler(CppBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.root, ignore_errors=True)

    def build(self, source: str, name: str) -> tuple[int, bytes, bytes, int]:
        output = self.root / (name + ".exe")
        built = self.compiler.build_text(source, name + ".x", output)
        proc = subprocess.run(
            [str(output)], capture_output=True, timeout=12, check=False
        )
        return built.bytes, proc.returncode, proc.stdout, proc.stderr

    def failure(self, source: str) -> DiagnosticError:
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend(source, "v013-unit.x")
        return caught.exception

    def test_grammar_generation_0_1_3_keeps_runtime_version_and_ir(self) -> None:
        self.assertEqual(X_GRAMMAR_GENERATION, "X-0.1.3")
        self.assertEqual(M_COMPATIBILITY_GENERATION, "M-0.1.1")
        model = self.compiler.frontend("printif(1)\n", "v013-version.x")
        self.assertEqual(model.format, "xcf-ir/0.2")
        self.assertEqual(model.to_obj()["language_version"], "0.1.1")

    def test_numeric_literals_conversions_and_printing(self) -> None:
        source = """#xiflook<>
b = loint(200)
c = loint(-256)
printif(int(7))
printif(b)
printif(c)
printif(loint(256))
printif(str(loint(-256)))
printif(float(3))
printif(floats(1))
printif(double(2))
printif(str(float(1.25)))
printif(str(double(-3.5)))
printif(float(loint(-16)))
printif(int(float(15.6)))
printif(loint(float(-2.6)))
printif(loint(7) + loint(10))
printif(loint(7) * loint(-5))
printif(loint(200) / loint(3))
printif(loint(200) % loint(3))
printif(loint(7) / loint(-3))
printif(loint(-7) % loint(3))
"""
        _, code, out, err = self.build(source, "numeric")
        self.assertEqual(code, 0, err.decode("utf-8", "replace"))
        self.assertEqual(
            out.decode("utf-8").splitlines(),
            [
                "7", "200", "-256", "256", "-256", "3.00", "1.00", "2.00",
                "1.25", "-3.50", "-16.00", "15", "-2", "17", "-35", "66",
                "2", "-2", "-1",
            ],
        )
        self.assertEqual(err, b"")

    def test_float_arithmetic_and_stringification_have_bounded_values(self) -> None:
        source = """#xiflook<>
a = float(1.5)
b = floats(2.25)
c = double(3.5)
printif(a * 2.0)
printif(b + floats(0.5))
printif(c - double(0.25))
printif(float(1.0) / float(3.0))
printif(float(2.0) / float(3.0))
printif(str(floats(-1.25)))
printif(float(1.25) + float(2.5))
"""
        _, code, out, err = self.build(source, "floats")
        self.assertEqual(code, 0, err.decode("utf-8", "replace"))
        self.assertEqual(
            out.decode("utf-8").splitlines(),
            ["3.00", "2.75", "3.25", "0.33", "0.67", "-1.25", "3.75"],
        )
        self.assertEqual(err, b"")

    def test_2_pow_32_and_64_are_the_new_closed_numeric_limits(self) -> None:
        source = """#xiflook<>
printif(4294967296)
printif(-4294967296)
printif(4294967296 - 1)
printif(loint(18446744073709551616))
printif(loint(-18446744073709551616))
printif(loint(18446744073709551616) - loint(1))
printif(loint(18446744073709551616) * loint(-1))
printif(str(loint(-18446744073709551616)))
printif(float(4294967296))
printif(floats(-4294967296))
printif(double(4294967296))
"""
        _, code, out, err = self.build(source, "limits-2pow")
        self.assertEqual(code, 0, err.decode("utf-8", "replace"))
        self.assertEqual(
            out.decode("utf-8").splitlines(),
            [
                "4294967296", "-4294967296", "4294967295",
                "18446744073709551616", "-18446744073709551616",
                "18446744073709551615", "-18446744073709551616",
                "-18446744073709551616", "4294967296.00",
                "-4294967296.00", "4294967296.00",
            ],
        )
        self.assertEqual(err, b"")

    def test_typed_dif_python_style_parameters_recursion_and_returns(self) -> None:
        source = """#xiflook<>
dif add3(a: int, b: loint, c: float) -> float:
    aa = loint(a)
    z = aa + b
    y = loint(c)
    out = float(z) + c + float(y)
    ruturn out

dif label(x: int) -> str:
    s = "zero"
    if x < 0:
        s = "neg"
    elif x == 0:
        s = "zero"
    else:
        s = "pos"
    ruturn s

dif fact(n: loint) -> loint:
    if n <= 1:
        ruturn loint(1)
    else:
        ruturn n * fact(n - loint(1))

dif sub(a: int, b: int):
    ruturn a - b

dif greet(name: str) -> str:
    ruturn "hi " + name

printif(add3(2, loint(3), 1.25))
printif(label(-1) + "/" + label(0) + "/" + label(1))
printif(fact(loint(5)))
printif(sub(3, 7))
printif(greet("Aster"))
"""
        _, code, out, err = self.build(source, "typed-dif")
        self.assertEqual(code, 0, err.decode("utf-8", "replace"))
        self.assertEqual(
            out.decode("utf-8").splitlines(),
            ["7.25", "neg/zero/pos", "120", "-4", "hi Aster"],
        )
        self.assertEqual(err, b"")

    def test_if_ifs_elif_else_families_and_mixed_numeric_comparison(self) -> None:
        source = """#xiflook<>
small = int(7)
wide = loint(200)
approx = float(1.25)
half = floats(2.5)
if small == 1:
    printif("bad-if")
elif small == 2:
    printif("bad-elif")
elif small == 7:
    printif("elif")
else:
    printif("bad-else")
ifs small < 3:
    printif("bad-ifs")
else:
    printif("ifs-else")
ifs small == 7:
    printif("ifs-elif")
else:
    printif("bad-ifs-elif")
if approx > 1:
    printif("float-cond")
else:
    printif("bad")
if small >= 7:
    printif("if-without-else")
if wide > small:
    printif("wide-cross")
else:
    printif("bad")
if half == 2.5:
    printif("real-equal")
else:
    printif("bad")
"""
        _, code, out, err = self.build(source, "if-family")
        self.assertEqual(code, 0, err.decode("utf-8", "replace"))
        self.assertEqual(
            out.decode("utf-8").splitlines(),
            ["elif", "ifs-else", "ifs-elif", "float-cond", "if-without-else", "wide-cross", "real-equal"],
        )
        self.assertEqual(err, b"")

    def test_runtime_overflow_and_zero_division_are_reported(self) -> None:
        cases = {
            "loint-add": (
                "x = loint(18446744073709551616)\nprintif(x + loint(1))\n", "loint overflow in +", "XRT04"
            ),
            "loint-mul": (
                "x = loint(18446744073709551616)\nprintif(x * loint(2))\n", "loint overflow in *", "XRT04"
            ),
            "int-add": (
                "x = 4294967296\nprintif(x + 1)\n", "int overflow in +", "XRT01"
            ),
            "float-mul": (
                "x = float(4294967296)\nprintif(x * 2.0)\n", "float overflow in *", "XRT04"
            ),
            "wide-conversion": (
                "x = loint(4294967297)\nprintif(float(x))\n", "float overflow in conversion", "XRT04"
            ),
            "narrow-conversion": (
                "x = loint(4294967297)\nprintif(int(x))\n", "int overflow in conversion", "XRT04"
            ),
            "float-div-zero": (
                "printif(float(1) / float(0))\n", "division by zero", "XRT04"
            ),
        }
        for name, (source, needle, error_code) in cases.items():
            with self.subTest(name=name):
                _, code, out, err = self.build(source, name)
                self.assertEqual(code, 4)
                self.assertEqual(out, b"")
                self.assertIn("runtime error " + error_code, err.decode("utf-8"))
                self.assertIn(needle, err.decode("utf-8"))

    def test_static_bounds_and_typed_return_diagnostics(self) -> None:
        cases = {
            "XV3101": "printif(4294967297)\n",
            "XV3105": "x = loint(18446744073709551617)\n",
            "XV3106": "x = double(-4294967297)\n",
            "XV3401": "dif f(a: int) -> int:\n    if a > 0:\n        ruturn a\n",
            "XV3402": "dif f(a: int) -> float:\n    ruturn a\n",
            "XV3403": 'dif f(a: int) -> str:\n    printif("x")\n    ruturn "x"\n',
            "XV3404": 'dif f(a: int) -> str:\n    uibox("t", "b")\n    ruturn "x"\n',
            "XV3215": "dif f(a: float) -> float:\n    ruturn a\nprintif(f(1))\n",
        }
        for expected, source in cases.items():
            with self.subTest(code=expected):
                self.assertEqual(self.failure(source).code, expected)
        for source in (
            "dif f(a: bool) -> int:\n    ruturn 1\n",
            "dif f(a: int) -> bool:\n    ruturn 1\n",
        ):
            with self.subTest(invalid_type=source):
                self.assertEqual(self.failure(source).code, "XV3104")
        self.assertEqual(self.failure("x = float(4294967297)\n").code, "XV3106")
        self.assertEqual(
            self.failure("ifs 1 == 1:\n    printif(1)\nelif 0 == 0:\n    printif(2)\n").code,
            "XV2021",
        )
        self.assertEqual(self.failure("x = float(1.5)\nprintif(x + 1)\n").code, "XV3203")


if __name__ == "__main__":
    unittest.main()
