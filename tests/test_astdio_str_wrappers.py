"""a-stdio independence: numeric/str formatting enters through X source wrappers."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xcf.diagnostics import DiagnosticError
from xlang import basiclib as bl
from xlang.ast import Call, DifFunction, ReturnStmt
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.parser import Parser
from xlang.sema import analyze
from xlang.ir import (
    IRBoolToStr,
    IRCall,
    IRIntToStr,
    IRListToStr,
    IRNumberToStr,
    IRStrQuote,
    XType,
)


ROOT = Path(__file__).resolve().parents[1]


class AstdIoStrWrapperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("astdio-str-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.native = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_source_overloads_are_plain_x_and_do_not_claim_list_bool_any(self) -> None:
        path, source = bl.read_astdio_source()
        program = Parser(source, str(path), load_astdio=False).parse()
        str_functions = [fn for fn in program.functions if fn.name == "str"]
        self.assertTrue(all(isinstance(fn, DifFunction) for fn in str_functions))
        self.assertEqual(
            [fn.parameter_types for fn in str_functions],
            [("int",), ("loint",), ("float",), ("floats",), ("double",), ("str",)],
        )
        for fn in str_functions:
            self.assertEqual(fn.return_type, "str")
            self.assertEqual(len(fn.body), 1)
            self.assertIsInstance(fn.body[0], ReturnStmt)
            self.assertIsInstance(fn.body[0].value, Call)
            self.assertEqual(fn.body[0].value.name, "__astdio_str_value")
            self.assertEqual(len(fn.body[0].value.args), 1)
        # These overloads remain compiler-carried in this slice.
        self.assertNotIn(("bool",), [fn.parameter_types for fn in str_functions])
        self.assertNotIn(("list",), [fn.parameter_types for fn in str_functions])
        self.assertNotIn(("any",), [fn.parameter_types for fn in str_functions])
        # The manifest's fully source-backed export list is deliberately
        # unchanged: str has only partial overload coverage so far.
        lib = bl.load_library("astdio.xh")
        self.assertEqual(lib.exports.count("str"), 1)
        import json

        contract = json.loads(lib.path.read_text(encoding="utf-8"))
        self.assertEqual(contract["source_backed_exports"], ["scunif", "ifinput"])
        self.assertEqual(
            contract["source_backed_overloads"]["str"],
            ["int", "loint", "float", "floats", "double", "str"],
        )
        self.assertEqual(contract["compiler_retained_str_overloads"], ["bool", "any", "list"])

    def test_frontend_lowers_wrappers_to_typed_nodes_not_raw_calls(self) -> None:
        source = (
            "a = str(7)\n"
            "b = str(loint(4294967297))\n"
            "c = str(float(1.25))\n"
            "d = str(floats(2.5))\n"
            "e = str(double(3.75))\n"
            'f = str("x")\n'
        )
        program = Parser(source, "<str-wrappers>").parse()
        model = analyze(program)
        self.assertEqual([fn.name for fn in model.functions], ["str"] * 6)
        self.assertNotIn("__astdio_str_value", repr(model))
        self.assertEqual(
            [fn.parameter_types for fn in model.functions],
            [
                (XType.INT,), (XType.LOINT,), (XType.FLOAT,),
                (XType.FLOATS,), (XType.DOUBLE,), (XType.STR,),
            ],
        )
        expected_nodes = (
            IRIntToStr, IRIntToStr, IRNumberToStr, IRNumberToStr, IRNumberToStr, IRStrQuote
        )
        for fn, node_type in zip(model.functions, expected_nodes):
            returned = fn.body[0].value
            self.assertEqual(returned.ty, XType.STR)
            self.assertIsInstance(returned, node_type)
            self.assertNotIsInstance(returned, IRCall)
        # A normal call in user code has an IRCall to the source wrapper.
        call = model.statements[0].expression
        self.assertIsInstance(call, IRCall)
        self.assertEqual(call.name, "str")
        self.assertTrue(call.symbol)

    def test_all_six_overloads_run_native_and_explicit_cpp_without_host_codegen(self) -> None:
        source = (
            "printif(str(-42))\n"
            "printif(str(loint(4294967297)))\n"
            "printif(str(3.75))\n"
            "printif(str(floats(-1.25)))\n"
            "printif(str(double(2.675)))\n"
            's = "a\\"b\\\\c\\n"\n'
            "printif(str(s))\n"
        )
        escaped = '"a\\"b\\\\c\\n"'
        expected = "-42\n4294967297\n3.75\n-1.25\n2.67\n" + escaped + "\n"
        for backend in (NativeBackend(), CppBackend()):
            with self.subTest(backend=type(backend).__name__):
                exe = self.tmp / (type(backend).__name__ + ".exe")
                with mock.patch(
                    "subprocess.Popen", side_effect=AssertionError("host codegen invoked")
                ):
                    module = self.native.frontend(source, str(self.tmp / "all-str.x"))
                    self.assertEqual([fn.name for fn in module.functions], ["str"] * 6)
                    if isinstance(backend, NativeBackend):
                        Compiler(backend).build_ir(module, exe)
                if not isinstance(backend, NativeBackend):
                    # The explicit legacy comparison backend still uses g++
                    # for its own (non-default) artifact.
                    Compiler(backend).build_ir(module, exe)
                result = subprocess.run([str(exe)], capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.decode("utf-8"), expected)
                self.assertEqual(result.stderr, b"")

    def test_bool_any_list_paths_keep_previous_semantics(self) -> None:
        source = (
            "x = 1 < 2\n"
            "printif(str(true))\n"
            "printif(str(True))\n"
            "printif(str(x))\n"
            'items = [1, "a"]\n'
            "printif(str(items))\n"
            "printif(str(items[0]))\n"
        )
        exe = self.tmp / "retained.exe"
        self.native.build_ir(self.native.frontend(source, str(self.tmp / "retained.x")), exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.decode("utf-8"),
            '"true"\n"True"\n"True"\n[1, "a"]\n1\n',
        )
        # A plain `str` call loads only the relevant source overloads plus the
        # compiler-retained cases; it must not pull unrelated raw input wrappers.
        module = self.native.frontend(source, str(self.tmp / "retained.x"))
        self.assertEqual([fn.name for fn in module.functions], ["str"] * 6)

    def test_private_boundary_is_only_callable_from_shipped_astdio_source(self) -> None:
        with self.assertRaises(DiagnosticError) as caught:
            self.native.frontend('s = __astdio_str_value(1)\n', "<private-str>")
        self.assertEqual(caught.exception.code, "XV3213")
        with self.assertRaises(DiagnosticError) as caught:
            self.native.frontend('dif str() -> str:\n    ruturn "x"\n', "<shadow-str>")
        self.assertEqual(caught.exception.code, "XV3102")
        with self.assertRaises(DiagnosticError) as caught:
            self.native.frontend(
                'dif __astdio_str_value(v: int) -> str:\n    ruturn "x"\n', "<shadow-raw>"
            )
        self.assertEqual(caught.exception.code, "XV3102")


if __name__ == "__main__":
    unittest.main()
