"""X-0.1.5 prefix slice: the fixed ``^//`` square-root-of-two literal.

Aster §88–§89 defines ``^//`` as a zero-argument numeric literal whose
default type is binary32 ``float``.  Explicit ``floats(...)`` / ``double(...)``
retain binary64 precision.  This is not a general square-root operator.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import struct
import subprocess
import unittest
import uuid

from xcf.diagnostics import DiagnosticError
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler, compile_file
from xlang.lexer import lex


ROOT = Path(__file__).resolve().parents[1]
SQRT2 = 1.4142135623730951


class Sqrt2LiteralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("sqrt2-literal-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=True)
        cls.frontend = Compiler()
        cls.native = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_source(
        self,
        name: str,
        source: str,
        backend: object | None = None,
    ) -> subprocess.CompletedProcess[bytes]:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        compiler = self.native if backend is None else Compiler(backend)  # type: ignore[arg-type]
        exe = self.tmp / f"{name}.exe"
        compiler.build_ir(compile_file(str(path)), exe)
        return subprocess.run([str(exe)], capture_output=True, timeout=20)

    def test_lexer_keeps_the_fixed_token_and_source_column(self) -> None:
        line = lex("printif(^//)")[0]
        kinds = [token.kind for token in line.tokens]
        self.assertEqual(kinds, ["IDENT", "LPAREN", "SQRT2", "RPAREN", "EOF"])
        sqrt2 = line.tokens[2]
        self.assertEqual(sqrt2.value, "^//")
        self.assertEqual(sqrt2.span.column, 9)

    def test_frontend_lowers_the_literal_to_float_by_default(self) -> None:
        module = self.frontend.frontend(
            "printif(^//)\nprintif(floats(^//))\nprintif(double(^//))\n",
            "<sqrt2-types>",
        )
        values = [stmt.value for stmt in module.statements]
        self.assertEqual([item.ty.value for item in values], ["float", "floats", "double"])
        self.assertTrue(all(abs(item.value - SQRT2) < 1e-15 for item in values))

    def test_default_native_prints_arithmetic_and_negation(self) -> None:
        source = (
            "x = ^//\n"
            "printif(^//)\n"
            "printif(x + float(1.0))\n"
            "printif(^// * ^//)\n"
            "printif(float(2.0) * ^//)\n"
            "printif(-^//)\n"
            "printif(str(^//))\n"
        )
        result = self.run_source("native-basic", "#xiflook<>\n" + source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8").splitlines(),
            ["1.41", "2.41", "2.00", "2.83", "-1.41", "1.41"],
        )

    def test_default_native_float_is_nearest_binary32_and_explicit_is_binary64(self) -> None:
        source = (
            "printif(int(float(^//) * float(1000000000.0)))\n"
            "printif(int(floats(^//) * floats(1000000000.0)))\n"
            "printif(int(double(^//) * double(1000000000.0)))\n"
            "if ^// == 1.4142135:\n"
            "    printif(1)\n"
            "else:\n"
            "    printif(0)\n"
            "if ^// < 1.4142136:\n"
            "    printif(1)\n"
            "else:\n"
            "    printif(0)\n"
        )
        result = self.run_source("native-width", source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8").splitlines(),
            ["1414213504", "1414213562", "1414213562", "1", "1"],
        )

    def test_same_constant_is_available_in_both_modes(self) -> None:
        for name, source in (
            ("headed", "#xiflook<>\nprintif(^//)\n"),
            ("headless", "printif(^//)\n"),
        ):
            with self.subTest(mode=name):
                result = self.run_source("mode-" + name, source)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, b"")
                self.assertEqual(result.stdout, b"1.41\n")

    def test_explicit_cpp_backend_also_accepts_the_literal(self) -> None:
        result = self.run_source("cpp", "printif(^//)\n", CppBackend())
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"1.41\n")

    def test_not_a_general_sqrt_operator_or_bare_prefix(self) -> None:
        for source in ("printif(^//(2))\n", "printif(^//2)\n", "printif(^ //)\n"):
            with self.subTest(source=source):
                with self.assertRaises(DiagnosticError):
                    self.frontend.frontend(source, "<sqrt2-negative>")


if __name__ == "__main__":
    unittest.main()
