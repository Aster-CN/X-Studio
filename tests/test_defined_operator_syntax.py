"""First-hand X-0.1.x directional-assignment and identity-comparison syntax.

Aster's 定义填空录 §23/§31 confirms:
* ``a <== 1+1`` and ``1+1 ==> a`` assign to the variable at the arrow tip;
  ``1+1 <== a`` and ``a ==> 1+1`` are invalid.
* ``===`` is an identity-comparison spelling with ordinary equality semantics
  (not JavaScript strict typing) and a bool result usable in conditions/printif.
Both forms lower to the existing typed Assignment/Compare nodes, so native x64
and the explicit cpp backend share their type, scope and runtime semantics.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

from xcf.diagnostics import DiagnosticError
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler, compile_file
from xlang.lexer import Lexer


ROOT = Path(__file__).resolve().parents[1]


class DefinedOperatorSyntaxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("defined-operator-syntax-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_lexer_uses_longest_first_arrow_and_identity_tokens(self) -> None:
        lines = Lexer("a === b ## identity\n1+1 ==> a\nb <== 2*3\n").lex()
        self.assertEqual([t.kind for t in lines[0].tokens[:3]], ["IDENT", "EQ", "IDENT"])
        self.assertEqual([t.value for t in lines[0].tokens[:3]], ["a", "==", "b"])
        self.assertIn("ASSIGN_RIGHT", [t.kind for t in lines[1].tokens])
        self.assertEqual([t.value for t in lines[1].tokens[:-1][-2:]], ["==>", "a"])
        self.assertEqual([t.kind for t in lines[2].tokens[:2]], ["IDENT", "ASSIGN_LEFT"])
        self.assertEqual(lines[2].tokens[1].value, "<==")

    def test_native_directional_assignments_and_identity_comparison(self) -> None:
        source = (
            "#xiflook<>\n"
            'value = 0\n'
            'value <== 1 + 2 * 3\n'
            'printif(value)\n'
            'value + 6 ==> value\n'
            'printif(value)\n'
            'printif(value === 13)\n'
            'printif(value === 12)\n'
            'flag <== 2*3 === 6\n'
            'printif(flag)\n'
            'if flag:\n'
            '    printif("identity-ok")\n'
        )
        path = self.tmp / "native-arrows.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / "native-arrows.exe"
        Compiler(NativeBackend()).build_ir(compile_file(str(path)), exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8"), "7\n13\nTrue\nFalse\nTrue\nidentity-ok\n")

    def test_native_direction_assigns_create_variables_for_strings_in_both_modes(self) -> None:
        for mode, header in (("headed", "#xiflook<>\n"), ("headless", "")):
            with self.subTest(mode=mode):
                source = (
                    header
                    + 'left <== "Aster"\n'
                    + '"-X" ==> right\n'
                    + 'printif(left + right)\n'
                    + 'printif("ab" === "ab")\n'
                    + 'printif("ab" === "ac")\n'
                )
                path = self.tmp / f"native-strings-{mode}.x"
                path.write_text(source, encoding="utf-8", newline="\n")
                exe = self.tmp / f"native-strings-{mode}.exe"
                Compiler(NativeBackend()).build_ir(compile_file(str(path)), exe)
                result = subprocess.run([str(exe)], capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertEqual(result.stdout.decode("utf-8"), "Aster-X\nTrue\nFalse\n")

    def test_explicit_cpp_matches_existing_assignment_and_comparison_types(self) -> None:
        source = (
            "#xiflook<>\n"
            'score = 0\n'
            'score <== 4\n'
            'score + 5 ==> score\n'
            'if score === 9:\n'
            '    ans = "nine"\n'
            'else:\n'
            '    ans = "other"\n'
            'printif(ans)\n'
            'printif(score === 9)\n'
        )
        path = self.tmp / "cpp-arrows.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / "cpp-arrows.exe"
        Compiler(CppBackend()).build_ir(compile_file(str(path)), exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stdout.decode("utf-8").replace("\r\n", "\n"), "nine\nTrue\n")

    def test_arrow_points_to_receiver_not_literal_or_expression(self) -> None:
        frontend = Compiler(NativeBackend())
        invalid = (
            "1 + 1 <== a",
            "a ==> 1 + 1",
            "1 + 1 ==> 2",
            "1 + 1 ==> f()",
            "a <== b <== 1",
            "1+1 ==> a + 2",
        )
        for expression in invalid:
            with self.subTest(expression=expression):
                with self.assertRaises(DiagnosticError) as caught:
                    frontend.frontend(expression + "\n")
                self.assertEqual(caught.exception.code, "XV2001")
                self.assertEqual(caught.exception.diagnostic.span.line, 1)

    def test_direction_assignment_keeps_type_checking_and_operator_precedence(self) -> None:
        frontend = Compiler(NativeBackend())
        ir = frontend.frontend('a <== 1+2*3 === 7\n')
        self.assertIsNotNone(ir)
        with self.assertRaises(DiagnosticError) as caught:
            frontend.frontend('x <== 1+1\n4 ==> y\nx = "not-int"\n')
        self.assertEqual(caught.exception.code, "XV3302")
        # A bool result is not silently accepted as an int; an int result can
        # then be reassigned with either arrow spelling.
        with self.assertRaises(DiagnosticError) as caught:
            frontend.frontend('x <== 1+1\nx = x === 2\nprintif(x)\n')
        self.assertEqual(caught.exception.code, "XV3302")


if __name__ == "__main__":
    unittest.main()
