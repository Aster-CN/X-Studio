"""The confirmed two-operand ``&`` / ``=&=`` printable link slice.

Aster's definition ledger §31b says both spellings are one link operator:
operands are printed in order as printable values, separated by the
full-width comma ``，``; the confirmed example is ``1&2`` → ``1，2``.
Storable results, longer chains, precedence/associativity and nesting are
still undefined.  These tests pin only the confirmed statement slice.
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


class LinkOperatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("link-operator-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _native(self, source: str, name: str) -> str:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        Compiler(NativeBackend()).build_ir(compile_file(str(path)), exe)
        run = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", "replace"))
        self.assertEqual(run.stderr, b"")
        return run.stdout.decode("utf-8")

    def test_lexer_keeps_logical_and_arrow_spellings_separate(self) -> None:
        lines = Lexer(
            "1 & 2\n1 =&= 2\nprintif(true && false)\n"
            "a <== 1\n1 ==> a\nprintif(a === 1)\n"
        ).lex()
        self.assertEqual(
            [t.kind for t in lines[0].tokens[:4]],
            ["INT", "LINK", "INT", "EOF"],
        )
        self.assertEqual(lines[0].tokens[1].value, "&")
        self.assertEqual(
            [t.kind for t in lines[1].tokens[:4]],
            ["INT", "LINK", "INT", "EOF"],
        )
        self.assertEqual(lines[1].tokens[1].value, "=&=")
        self.assertIn("ANDAND", [t.kind for t in lines[2].tokens])
        self.assertIn("ASSIGN_LEFT", [t.kind for t in lines[3].tokens])
        self.assertIn("ASSIGN_RIGHT", [t.kind for t in lines[4].tokens])
        self.assertIn("EQ", [t.kind for t in lines[5].tokens])

    def test_native_both_spellings_and_headed_headless(self) -> None:
        for mode, header in (("headed", "#xiflook<>\n"), ("headless", "")):
            with self.subTest(mode=mode):
                got = self._native(
                    header + "1&2\n1 =&= 2\n",
                    f"native-link-{mode}",
                )
                self.assertEqual(got, "1，2\n1，2\n")

    def test_native_printable_operands_follow_printif_formatting(self) -> None:
        source = (
            "#xiflook<>\n"
            '-3 & 4\n'
            'true =&= false\n'
            'True & False\n'
            '"Aster" & "中文"\n'
            'loint(4294967297) & floats(1.5)\n'
            'if true:\n'
            '    7 & 8\n'
        )
        got = self._native(source, "native-link-types")
        self.assertEqual(
            got,
            "-3，4\ntrue，false\nTrue，False\nAster，中文\n4294967297，1.50\n7，8\n",
        )

    def test_native_link_is_a_statement_in_loop_bodies(self) -> None:
        source = (
            "#xiflook<>\n"
            "for i in 2:\n"
            "    i & (i + 1)\n"
            "    if i == 1:\n"
            "        break\n"
        )
        self.assertEqual(self._native(source, "native-link-loop"), "0，1\n1，2\n")

    def test_cpp_diagnostic_backend_matches_two_operand_link(self) -> None:
        source = (
            "#xiflook<>\n"
            "1&2\n"
            "1 =&= 2\n"
            '-3 & 4\n'
            'true =&= false\n'
            'True & False\n'
            '"Aster" & "中文"\n'
        )
        path = self.tmp / "cpp-link.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / "cpp-link.exe"
        Compiler(CppBackend()).build_ir(compile_file(str(path)), exe)
        run = subprocess.run([str(exe)], capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", "replace"))
        self.assertEqual(
            run.stdout.decode("utf-8").replace("\r\n", "\n"),
            "1，2\n1，2\n-3，4\ntrue，false\nTrue，False\nAster，中文\n",
        )

    def test_undefined_chains_nesting_storage_and_value_use_are_rejected(self) -> None:
        frontend = Compiler(NativeBackend())
        invalid = (
            "1 & 2 & 3\n",
            "printif(1 & 2)\n",
            "x = 1 & 2\n",
            "x <== 1 =&= 2\n",
            "if 1 & 2:\n    printif(1)\n",
            "(1 & 2)\n",
        )
        for source in invalid:
            with self.subTest(source=source):
                with self.assertRaises(DiagnosticError) as caught:
                    frontend.frontend(source)
                self.assertEqual(caught.exception.code, "XV2031")

    def test_returning_dif_cannot_use_side_effect_link(self) -> None:
        source = "dif f(int):\n    1 & 2\n    ruturn 0\n"
        with self.assertRaises(DiagnosticError) as caught:
            Compiler(NativeBackend()).frontend(source)
        self.assertEqual(caught.exception.code, "XV3403")


if __name__ == "__main__":
    unittest.main()
