"""Value-returning ``dif`` with explicit ``ruturn`` (first slice)."""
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
from xlang import Compiler
from xlang.backends.cpp import CppBackend
from xlang.ir import IRCall, IRFunction, IRReturn, IRSumFunction


RECSUM = (
    "dif sumto(int):\n"
    "    ifs a == 0:\n"
    "        ruturn 0\n"
    "    ruturn a + sumto(a - 1)\n"
)


class DifFrontTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = Compiler()

    def ir(self, text: str):
        return self.compiler.frontend(text, "dif-unit.x")

    def failure(self, text: str) -> DiagnosticError:
        with self.assertRaises(DiagnosticError) as caught:
            self.ir(text)
        return caught.exception

    def test_explicit_return_function_has_typed_ir_and_direct_recursion(self) -> None:
        module = self.ir(RECSUM)
        function = module.functions[0]
        self.assertIsInstance(function, IRFunction)
        self.assertEqual(function.name, "sumto")
        self.assertEqual([ty.value for ty in function.parameter_types], ["int"])
        self.assertEqual(function.parameter_names, ("a",))
        self.assertIsInstance(function.body[-1], IRReturn)
        last = function.body[-1].value
        # ``ruturn a + sumto(a - 1)``: the recursive call is the right side.
        self.assertIsInstance(last.right, IRCall)
        self.assertEqual(last.right.name, "sumto")
        self.assertEqual(len(last.right.args), 1)

    def test_one_two_and_str_parameters_all_type_check(self) -> None:
        cases = {
            "one": "dif twice(int):\n    x = a * 2\n    ruturn x\nprintif(twice(7))\n",
            "two": "dif add2(int/int):\n    ruturn a + b\nprintif(add2(3, 4))\n",
            "str": (
                "dif isbang(str):\n"
                '    ifs a == "!":\n'
                "        ruturn 1\n"
                "    ruturn 0\n"
                'printif(str(isbang("!")))\n'
            ),
        }
        self.ir(cases["one"])
        two = self.ir(cases["two"]).functions[0]
        self.assertEqual(two.parameter_names, ("a", "b"))
        self.assertEqual([ty.value for ty in two.parameter_types], ["int", "int"])
        self.ir(cases["str"])

    def test_legacy_variadic_sum_still_uses_old_ir_node(self) -> None:
        module = self.ir(
            "dif sum(int/int……):\n"
            "    sum=a+b+……\n"
            "printif(sum(1, 2, 3))\n"
        )
        self.assertIsInstance(module.functions[0], IRSumFunction)

    def test_return_shape_errors_are_explicit(self) -> None:
        cases = {
            "top-level": ("ruturn 1\n", "XV3400"),
            "missing-path": ("dif f(int):\n    ifs a == 0:\n        ruturn 1\n", "XV3401"),
            "explicit-return-mismatch": (
                'dif f(int)-> str:\n    ruturn 1\n',
                "XV3402",
            ),
            "explicit-bare-return": (
                "dif f(int)-> int:\n    ruturn\n",
                "XV3409",
            ),
            "print-in-function": (
                'dif f(int):\n    printif("inside")\n    ruturn 1\n',
                "XV3403",
            ),
            "ui-in-function": (
                'dif f(int):\n    uibox("t", "b")\n    ruturn 0\n',
                "XV3404",
            ),
        }
        for name, (text, code) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.failure(text).code, code)

    def test_call_arity_and_types_are_checked(self) -> None:
        cases = {
            "too-few-args": (
                "dif f(int/int):\n    ruturn a\nprintif(f(1))\n",
                "XV3214",
            ),
            "too-many-args": (
                "dif f(int):\n    ruturn a\nprintif(f(1, 2))\n",
                "XV3214",
            ),
            "wrong-arg-type": (
                'dif f(int):\n    ruturn a\nprintif(f("s"))\n',
                "XV3215",
            ),
            "unknown-callee": ("printif(nope(1))\n", "XV3213"),
        }
        for name, (text, code) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.failure(text).code, code)


class DifNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dif-" + uuid.uuid4().hex[:10])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        # Keep exercising the legacy explicit C++ checked semantics here;
        # Compiler() itself now defaults to the native x64 backend.
        cls.compiler = Compiler(CppBackend())
        cls.exe: dict[str, Path] = {}
        programs = {
            "recsum": RECSUM + "printif(sumto(5))\n",
            "fib": (
                "dif fib(int):\n"
                "    if a == 0:\n"
                "        ruturn 0\n"
                "    elif a == 1:\n"
                "        ruturn 1\n"
                "    ruturn fib(a - 1) + fib(a - 2)\n"
                "printif(fib(6))\n"
            ),
            "two": (
                "dif add2(int/int):\n"
                "    ruturn a + b\n"
                'printif("sum=" + str(add2(3, 4)))\n'
            ),
            "local": (
                "dif twice(int):\n"
                "    x = a * 2\n"
                "    ifs x > 10:\n"
                "        ruturn x\n"
                "    ruturn a\n"
                "printif(twice(7))\nprintif(twice(2))\n"
            ),
            "str": (
                "dif isbang(str):\n"
                '    ifs a == "!":\n'
                "        ruturn 1\n"
                "    ruturn 0\n"
                'printif(str(isbang("!")) + str(isbang("?")))\n'
            ),
            "overflow": "dif inc(int):\n    ruturn a + 1\nprintif(inc(4294967296))\n",
        }
        for name, text in programs.items():
            cls.exe[name] = cls.compiler.build_text(
                text, f"<dif-test:{name}>", cls.tmp / f"{name}.exe"
            ).output

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_exe(self, name: str):
        return subprocess.run(
            [str(self.exe[name])], stdin=subprocess.DEVNULL,
            capture_output=True, timeout=15,
        )

    def test_direct_recursion_and_elif(self) -> None:
        expected = {"recsum": b"15\n", "fib": b"8\n"}
        for name, output in expected.items():
            with self.subTest(name=name):
                done = self.run_exe(name)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(done.stdout, output)
                self.assertEqual(done.stderr, b"")

    def test_two_parameters_locals_and_str_condition(self) -> None:
        expected = {"two": b"sum=7\n", "local": b"14\n2\n", "str": b"10\n"}
        for name, output in expected.items():
            with self.subTest(name=name):
                done = self.run_exe(name)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(done.stdout, output)
                self.assertEqual(done.stderr, b"")

    def test_bounded_arithmetic_is_still_checked_inside_function(self) -> None:
        done = self.run_exe("overflow")
        self.assertEqual(done.returncode, 4)
        self.assertEqual(
            done.stderr,
            b"runtime error XRT01: int overflow in + (4294967296 + 1 = 4294967297); use loint\n",
        )


if __name__ == "__main__":
    unittest.main()
