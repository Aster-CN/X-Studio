"""a-stdio independence slice: public input wrappers are loaded from X source."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xcf.diagnostics import DiagnosticError
from xlang import basiclib as bl
from xlang.ast import DifFunction, Call
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.parser import Parser


ROOT = Path(__file__).resolve().parents[1]


class AstdIoSourceIndependentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("a-stdio-source-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_manifest_and_x_source_are_separate_files(self) -> None:
        lib = bl.load_library("astdio.xh")
        self.assertEqual(lib.path, ROOT / "lib" / "astdio.contract.json")
        self.assertEqual(lib.exports.count("scunif"), 1)
        self.assertEqual(lib.exports.count("ifinput"), 1)
        path, source = bl.read_astdio_source()
        self.assertEqual(path, ROOT / "lib" / "astdio.xh")
        self.assertTrue(source.lstrip().startswith("##"))
        program = Parser(source, str(path), load_astdio=False).parse()
        self.assertEqual(program.statements, ())
        self.assertEqual(
            [(fn.name, fn.parameter_types, fn.return_type) for fn in program.functions],
            [
                ("scunif", (), "str"),
                ("ifinput", (), "str"),
                ("str", ("int",), "str"),
                ("str", ("loint",), "str"),
                ("str", ("float",), "str"),
                ("str", ("floats",), "str"),
                ("str", ("double",), "str"),
                ("str", ("str",), "str"),
            ],
        )
        self.assertTrue(all(isinstance(fn, DifFunction) for fn in program.functions))

    def test_default_prelude_is_loaded_on_demand_only(self) -> None:
        plain = self.compiler.frontend("## unrelated program\nprintif(1)\n", "plain.x")
        self.assertEqual(plain.functions, ())
        for text, expected in (
            ("line = scunif()\n", ["scunif"]),
            ("line = ifinput()\n", ["ifinput"]),
            ("a = scunif()\nb = ifinput()\n", ["scunif", "ifinput"]),
        ):
            with self.subTest(expected=expected):
                module = self.compiler.frontend(text, "input.x")
                self.assertEqual([fn.name for fn in module.functions], expected)
        mixed = self.compiler.frontend(
            "#xiflook<xdif.xh, xalg.xh>\nline = scunif()\nprintif(x_abs(-3))\n",
            "mixed.x",
        )
        names = [fn.name for fn in mixed.functions]
        self.assertEqual(names[0], "scunif")
        self.assertIn("x_abs", names)
        self.assertIn("x_isqrt", names)
        self.assertNotIn("ifinput", names)

    def test_wrapper_calls_raw_boundary_and_user_cannot(self) -> None:
        module = self.compiler.frontend("line = scunif()\n", "wrapper.x")
        wrapper = next(fn for fn in module.functions if fn.name == "scunif")
        self.assertEqual(type(wrapper).__name__, "IRFunction")
        self.assertEqual(wrapper.parameter_types, ())
        self.assertEqual(wrapper.return_type.value, "str")
        # The internal boundary is only recognized inside the shipped source
        # layer; user code cannot bypass the public wrappers.
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend(
                "line = __astdio_readline_raw()\n", "user.x"
            )
        self.assertEqual(caught.exception.code, "XV3213")
        self.assertIn("内部输入边界", str(caught.exception))
        # Ordinary zero-argument user functions remain outside the approved
        # language slice, despite the two internal library wrappers.
        with self.assertRaises(DiagnosticError) as caught:
            self.compiler.frontend(
                "dif accidental() -> int:\n    ruturn 1\nprintif(accidental())\n",
                "user.x",
            )
        self.assertEqual(caught.exception.code, "XV3108")

    def test_reserved_input_names_remain_reserved_for_user_definitions(self) -> None:
        for name in ("scunif", "ifinput"):
            with self.subTest(name=name), self.assertRaises(DiagnosticError) as caught:
                self.compiler.frontend(
                    f"dif {name}() -> str:\n    ruturn \"shadow\"\nprintif({name}())\n",
                    "user.x",
                )
            self.assertEqual(caught.exception.code, "XV3102")

    def test_both_public_wrappers_compile_and_run_native_without_host_codegen(self) -> None:
        source = (
            '#xiflook<>\n'
            'first = scunif()\n'
            'printif("A:" + first)\n'
            'second = ifinput()\n'
            'printif("B:" + second)\n'
        )
        exe = self.tmp / "stdio-wrapped-input.exe"
        with mock.patch(
            "subprocess.Popen", side_effect=AssertionError("host codegen invoked")
        ):
            module = self.compiler.frontend(source, str(self.tmp / "input.x"))
            self.assertEqual(
                [fn.name for fn in module.functions], ["scunif", "ifinput"]
            )
            self.compiler.backend.build(module, exe)
        result = subprocess.run(
            [str(exe)], input="hello\n世界\n".encode("utf-8"),
            capture_output=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8"), "A:hello\nB:世界\n")


if __name__ == "__main__":
    unittest.main()
