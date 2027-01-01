"""First-generation dif closure: inferred/void returns and name overloading."""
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
from xlang.backends.native import NativeBackend
from xlang.ir import IRCall, IRExprStmt, IRFunction, IRReturn, XType


CLOSURE = """\
#xiflook<>
dif twice(int):
    ruturn a + a
dif suffix(str):
    ruturn a + "!"
dif prepend(str):
    ruturn a + "x"
dif stars(int):
    if a == 0:
        ruturn ""
    ruturn "*" + stars(a - 1)
dif pick(int):
    ruturn "one-int"
dif pick(int/int):
    ruturn a + b
dif pick(str):
    ruturn "str:" + a
dif emit(int):
    printif("I=" + str(a))
    ruturn
dif emit(str):
    printif("S=" + a)
dif helper(str):
    printif("H=" + a)
dif announce(str):
    helper(a)
    ruturn
dif maybe(int):
    if a < 0:
        printif("negative")
        ruturn
    printif("nonnegative")
printif(twice(7))
printif(suffix("X"))
printif(prepend("a"))
printif(stars(3))
printif(pick(4))
printif(pick(4, 5))
printif(pick("x"))
emit(1)
emit("z")
announce("go")
maybe(-1)
maybe(2)
"""


class DifClosureFrontTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = Compiler()

    def ir(self, text: str):
        return self.compiler.frontend(text, "dif-closure.x")

    def failure(self, text: str) -> DiagnosticError:
        with self.assertRaises(DiagnosticError) as caught:
            self.ir(text)
        return caught.exception

    def test_returns_are_inferred_and_unit_has_no_value(self) -> None:
        module = self.ir(
            "dif twice(int):\n"
            "    ruturn a + a\n"
            "dif suffix(str):\n"
            '    ruturn a + "!"\n'
            "dif emit(int):\n"
            '    printif("v=" + str(a))\n'
            "    ruturn\n"
            "dif quiet(int):\n"
            "    x = a\n"
            "printif(twice(2))\n"
            "printif(suffix(\"x\"))\n"
            "emit(3)\n"
            "quiet(4)\n"
        )
        by_name = {f.name: f for f in module.functions if isinstance(f, IRFunction)}
        self.assertEqual(by_name["twice"].return_type, XType.INT)
        self.assertEqual(by_name["suffix"].return_type, XType.STR)
        self.assertEqual(by_name["emit"].return_type, XType.UNIT)
        self.assertEqual(by_name["quiet"].return_type, XType.UNIT)
        # astdio.xh may contribute source-defined overloads (e.g. numeric/bool
        # to str) ahead of user functions; inspect the named user function,
        # not a positional slot in module.functions.
        self.assertIs(by_name["emit"].body[-1].value, None)
        self.assertIsInstance(module.statements[2], IRExprStmt)
        self.assertIsInstance(module.statements[3], IRExprStmt)
        self.assertIsInstance(module.statements[2].expression, IRCall)

    def test_return_shape_conflicts_are_explicit(self) -> None:
        cases = {
            "mixed-inferred": (
                'dif f(int):\n    if a == 0:\n        ruturn 1\n    ruturn "x"\n',
                "XV3402",
            ),
            "mixed-bare-first": (
                "dif f(int):\n    if a == 0:\n        ruturn\n    ruturn 1\n",
                "XV3409",
            ),
            "mixed-value-first": (
                "dif f(int):\n    if a == 0:\n        ruturn 1\n    ruturn\n",
                "XV3409",
            ),
            "annotated-bare": (
                "dif f(int)-> int:\n    if a == 0:\n        ruturn\n    ruturn 1\n",
                "XV3409",
            ),
            "inferred-valued-missing-path": (
                "dif f(int):\n    if a == 0:\n        ruturn 1\n",
                "XV3401",
            ),
        }
        for name, (text, code) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.failure(text).code, code)

    def test_void_calls_only_as_statements_and_only_in_void_functions(self) -> None:
        cases = {
            "assign-void": (
                "dif f(int):\n    ruturn\nx = f(1)\n",
                "XV3215",
            ),
            "print-void": (
                "dif f(int):\n    ruturn\nprintif(f(1))\n",
                "XV3215",
            ),
            "discard-valued": (
                "dif f(int):\n    ruturn a\nf(1)\n",
                "XV3215",
            ),
            "value-calls-void": (
                "dif v(int):\n    printif(a)\n"
                "dif f(int)-> int:\n    v(a)\n    ruturn a\n",
                "XV3403",
            ),
            "valued-prints": (
                "dif f(int):\n    printif(a)\n    ruturn a\n",
                "XV3403",
            ),
            "valued-uibox": (
                'dif f(int):\n    uibox("t", "b")\n    ruturn 1\n',
                "XV3404",
            ),
        }
        for name, (text, code) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.failure(text).code, code)

    def test_overloads_use_arity_and_parameter_types_with_unique_symbols(self) -> None:
        module = self.ir(
            "dif pick(int):\n"
            '    ruturn "one"\n'
            "dif pick(int/int):\n"
            "    ruturn a + b\n"
            "dif pick(str):\n"
            '    ruturn "s:" + a\n'
            "dif emit(int):\n"
            '    printif("i")\n'
            "    ruturn\n"
            "dif emit(str):\n"
            '    printif("s")\n'
            "    ruturn\n"
            'printif(pick(4))\n'
            "printif(pick(4, 5))\n"
            'printif(pick("x"))\n'
            "emit(1)\n"
            'emit("x")\n'
        )
        functions = [f for f in module.functions if isinstance(f, IRFunction)]
        self.assertEqual(len({f.symbol for f in functions}), 5)
        calls = []
        for stmt in module.statements:
            if isinstance(stmt, IRExprStmt):
                calls.append(stmt.expression)
            else:
                calls.append(stmt.value)  # type: ignore[union-attr]
        self.assertEqual(
            [call.symbol for call in calls if isinstance(call, IRCall)],
            ["df0", "df1", "df2", "df3", "df4"],
        )
        self.assertEqual(
            [call.ty for call in calls if isinstance(call, IRCall)],
            [XType.STR, XType.INT, XType.STR, XType.UNIT, XType.UNIT],
        )

    def test_invalid_overloads_and_legacy_mixing_are_rejected(self) -> None:
        cases = {
            "duplicate": (
                "dif f(int)-> int:\n    ruturn a\n"
                "dif f(int)-> int:\n    ruturn a\n",
                "XV3103",
            ),
            "return-only": (
                "dif f(int)-> int:\n    ruturn a\n"
                'dif f(int)-> str:\n    ruturn "x"\n',
                "XV3103",
            ),
            "wrong-type": (
                "dif f(int)-> int:\n    ruturn a\n"
                'dif g(int)-> int:\n    ruturn f("s")\n',
                "XV3215",
            ),
            "wrong-arity": (
                "dif f(int)-> int:\n    ruturn a\n"
                "dif g(int)-> int:\n    ruturn f(a, a)\n",
                "XV3214",
            ),
            "mix-with-legacy-sum": (
                "dif f(int/int……):\n    f=a+b+……\n"
                "dif f(int)-> int:\n    ruturn a\n",
                "XV3103",
            ),
        }
        for name, (text, code) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.failure(text).code, code)


class DoubleRenameTests(unittest.TestCase):
    def test_double_is_the_canonical_spelling_and_dabou_is_retired(self) -> None:
        compiler = Compiler(NativeBackend())
        module = compiler.frontend("printif(double(2.5))\n", "double-rename.x")
        self.assertIs(module.statements[0].value.ty, XType.DOUBLE)
        with self.assertRaises(DiagnosticError) as caught:
            compiler.frontend("printif(dabou(2.5))\n", "old-spelling.x")
        self.assertEqual(caught.exception.code, "XV3213")

    def test_double_round_trips_through_both_backends(self) -> None:
        source = (
            "#xiflook<>\n"
            "dif show(double):\n"
            "    printif(a + double(0.5))\n"
            "    ruturn\n"
            "show(double(1.25))\n"
        )
        tmp = ROOT / ".testtmp" / ("double-rename-" + uuid.uuid4().hex[:8])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            for name, backend in (("native", NativeBackend()), ("cpp", CppBackend())):
                with self.subTest(backend=name):
                    exe = Compiler(backend).build_text(source, f"<double:{name}>", tmp / f"{name}.exe").output
                    done = subprocess.run([str(exe)], stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual(done.stdout, b"1.75\n")
                    self.assertEqual(done.stderr, b"")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class DifClosureRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dif-closure-" + uuid.uuid4().hex[:10])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.backends = {
            "native": Compiler(NativeBackend()),
            "cpp": Compiler(CppBackend()),
        }
        cls.exe: dict[str, Path] = {}
        for backend, compiler in cls.backends.items():
            cls.exe[backend] = compiler.build_text(
                CLOSURE, f"<dif-closure:{backend}>", cls.tmp / f"{backend}.exe"
            ).output

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_inference_void_effects_and_overloads_match_on_both_backends(self) -> None:
        expected = (
            b"14\nX!\nax\n***\none-int\n9\nstr:x\nI=1\nS=z\nH=go\n"
            b"negative\nnonnegative\n"
        )
        for backend in ("native", "cpp"):
            with self.subTest(backend=backend):
                done = subprocess.run(
                    [str(self.exe[backend])], stdin=subprocess.DEVNULL,
                    capture_output=True, timeout=20,
                )
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(done.stdout, expected)
                self.assertEqual(done.stderr, b"")


if __name__ == "__main__":
    unittest.main()
