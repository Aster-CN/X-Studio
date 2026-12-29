"""Mode-specific logical operators, confirmed by Aster on 2026-12-28.

Headed X uses C-style ``&&``, ``||`` and ``!``.  Headless X uses Python-style
``and``, ``or`` and ``not``.  Both produce bool and short-circuit from left to
right.  ``!`` binds tighter than comparison in headed mode, while ``not``
binds looser than comparison in headless mode.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

from xcf.diagnostics import DiagnosticError
from xlang.ast import BoolLiteral, Compare, LogicalOp, UnaryNot
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler, compile_file
from xlang.ir import IRAssign, IRLogical, IRUnaryNot
from xlang.parser import Parser


ROOT = Path(__file__).resolve().parents[1]


class LogicalOperatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("logical-ops-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=True)
        cls.frontend = Compiler()
        cls.native = Compiler(NativeBackend())
        cls.cpp = Compiler(CppBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_source(
        self, name: str, source: str, backend: Compiler | None = None,
        input_data: bytes = b"",
    ) -> subprocess.CompletedProcess[bytes]:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        (backend or self.native).build_ir(compile_file(str(path)), exe)
        return subprocess.run(
            [str(exe)], input=input_data, capture_output=True, timeout=20,
        )

    def assert_runs(
        self, name: str, source: str, expected: list[str],
        backend: Compiler | None = None, input_data: bytes = b"",
    ) -> None:
        result = self.run_source(name, source, backend, input_data)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8").splitlines(), expected)

    def test_headed_symbols_and_precedence_run_on_native_and_cpp(self) -> None:
        source = (
            "#xiflook<>\n"
            "printif(true && !false)\n"
            "printif(false || !false)\n"
            "printif(!false && true)\n"
            "printif(true || false && false)\n"
            "printif((true || false) && false)\n"
            "printif(!!true)\n"
            "printif(!(1 < 2))\n"
            "printif(!(2 == 3) || false)\n"
        )
        expected = ["True", "True", "True", "True", "False", "True", "False", "True"]
        self.assert_runs("native-headed", source, expected)
        self.assert_runs("cpp-headed", source, expected, self.cpp)

    def test_headless_words_short_circuit_and_precedence_run_on_native_and_cpp(self) -> None:
        source = (
            "printif(true and not false)\n"
            "printif(false or not false)\n"
            "printif(not not true)\n"
            "printif(not 1 < 2)\n"
            "printif(true or false and false)\n"
            "printif(not false and not false)\n"
            "printif(not (1 == 1) or true and true)\n"
        )
        expected = ["True", "True", "True", "False", "True", "True", "True"]
        self.assert_runs("native-headless", source, expected)
        self.assert_runs("cpp-headless", source, expected, self.cpp)

    def test_negation_precedence_is_mode_specific_at_parser_and_type_check(self) -> None:
        headed = Parser("#xiflook<>\nprintif(!true == false)\n").parse()
        headless = Parser("printif(not true == false)\n").parse()
        headed_expr = headed.statements[0].value
        headless_expr = headless.statements[0].value
        self.assertIsInstance(headed_expr, Compare)
        assert isinstance(headed_expr, Compare)
        self.assertEqual(headed_expr.op, "==")
        self.assertIsInstance(headed_expr.left, UnaryNot)
        self.assertIsInstance(headed_expr.left.operand, BoolLiteral)
        self.assertIsInstance(headless_expr, UnaryNot)
        assert isinstance(headless_expr, UnaryNot)
        self.assertIsInstance(headless_expr.operand, Compare)

        headed_and = Parser("#xiflook<>\nprintif(!true && false)\n").parse().statements[0].value
        headless_and = Parser("printif(not true and false)\n").parse().statements[0].value
        for expr, negated, other in ((headed_and, True, False), (headless_and, True, False)):
            self.assertIsInstance(expr, LogicalOp)
            assert isinstance(expr, LogicalOp)
            self.assertEqual(expr.op, "&&")
            self.assertIsInstance(expr.left, UnaryNot)
            assert isinstance(expr.left, UnaryNot)
            self.assertEqual(expr.left.operand.value, negated)
            self.assertEqual(expr.right.value, other)

        # X currently does not allow bool-to-bool ordering/equality.  The two
        # modes therefore both reject these examples, but their parse trees
        # above prove that the rejection comes from the confirmed precedence.
        for source in ("#xiflook<>\nprintif(!true == false)\n", "printif(not true == false)\n"):
            with self.subTest(source=source):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(source, "<logical-precedence>")
                self.assertEqual(caught.exception.code, "XV3221")

    def test_short_circuit_skips_division_by_zero_on_both_backends(self) -> None:
        source = (
            "#xiflook<>\n"
            "printif(false && ((1 / 0) == 0))\n"
            "printif(true || ((1 / 0) == 0))\n"
            "printif(true && false)\n"
            "printif(false || true)\n"
        )
        expected = ["False", "True", "False", "True"]
        self.assert_runs("native-short-zero", source, expected)
        self.assert_runs("cpp-short-zero", source, expected, self.cpp)

    def test_required_right_operand_is_still_evaluated_and_reports_xrt02(self) -> None:
        for name, source in (
            ("needed-and", "#xiflook<>\nprintif(true && ((1 / 0) == 0))\n"),
            ("needed-or", "#xiflook<>\nprintif(false || ((1 / 0) == 0))\n"),
        ):
            for label, backend in (("native", self.native), ("cpp", self.cpp)):
                with self.subTest(name=name, backend=label):
                    result = self.run_source(f"{name}-{label}", source, backend)
                    self.assertEqual(result.returncode, 4)
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(
                        result.stderr.decode("utf-8", "replace").strip(),
                        "runtime error XRT02: int division by zero",
                    )

    def test_skipped_rhs_does_not_consume_input_on_native_or_cpp(self) -> None:
        source = (
            "#xiflook<>\n"
            'a = true || (scunif() == "skip")\n'
            'b = false && (scunif() == "skip")\n'
            "printif(a)\n"
            "printif(b)\n"
            "printif(scunif())\n"
        )
        expected = ["True", "False", "first"]
        feed = b"first\nsecond\n"
        self.assert_runs("native-short-input", source, expected, input_data=feed)
        self.assert_runs("cpp-short-input", source, expected, self.cpp, feed)

    def test_required_rhs_side_effect_runs_once_and_consumes_its_line(self) -> None:
        source = (
            "#xiflook<>\n"
            'printif(true && (scunif() == "yes"))\n'
            "printif(scunif())\n"
            'printif(false || (scunif() == "ok"))\n'
            "printif(scunif())\n"
        )
        expected = ["True", "next", "True", "last"]
        feed = b"yes\nnext\nok\nlast\n"
        self.assert_runs("native-needed-input", source, expected, input_data=feed)
        self.assert_runs("cpp-needed-input", source, expected, self.cpp, feed)

    def test_logical_values_drive_bounded_loop_and_reassignment(self) -> None:
        source = (
            "#xiflook<>\n"
            "i = 0\n"
            "flag = true\n"
            "while i < 6 && flag:\n"
            "    i = i + 1\n"
            "    if i == 3 || i == 5:\n"
            "        printif(i)\n"
            "    if i == 5:\n"
            "        flag = false\n"
            "printif(flag || i == 5)\n"
            "printif(!(i < 5) && flag)\n"
            "flag = !(i < 5) || false\n"
            "printif(flag && !(i == 6))\n"
        )
        expected = ["3", "5", "True", "False", "True"]
        self.assert_runs("native-loop-logic", source, expected)
        self.assert_runs("cpp-loop-logic", source, expected, self.cpp)

    def test_wrong_mode_spellings_are_rejected(self) -> None:
        cases = (
            ("#xiflook<>\nprintif(true and false)\n", "XV2030"),
            ("#xiflook<>\nprintif(true or false)\n", "XV2030"),
            ("#xiflook<>\nprintif(not true)\n", "XV2030"),
            ("printif(true && false)\n", "XV2030"),
            ("printif(true || false)\n", "XV2030"),
            ("printif(!true)\n", "XV2030"),
            ("#xiflook<>\nprintif(true && false or true)\n", "XV2030"),
            ("printif(true || false && true)\n", "XV2030"),
        )
        for source, code in cases:
            with self.subTest(source=source.strip()):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(source, "<logical-mode>")
                self.assertEqual(caught.exception.code, code)
        for word in ("and", "or", "not"):
            with self.subTest(reserved=word):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(f"{word} = true\n", "<logical-reserved>")
                self.assertEqual(caught.exception.code, "XV3102")
        for symbol, code in (("|", "XV1001"), ("&", "XV2031")):
            with self.subTest(single_symbol=symbol):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(f"printif(true {symbol} false)\n", "<logical-symbol>")
                # A bare & is no longer an unknown symbol: it is the confirmed
                # link operator, and a link used as a printif value is out of
                # the implemented statement-only slice (XV2031).
                self.assertEqual(caught.exception.code, code)

    def test_logical_operands_must_be_bool_even_when_rhs_would_be_skipped(self) -> None:
        cases = (
            ("#xiflook<>\nprintif(!1)\n", "XV3207"),
            ("printif(not 1)\n", "XV3207"),
            ("#xiflook<>\nprintif(true && 1)\n", "XV3208"),
            ("#xiflook<>\nprintif(false && 1)\n", "XV3208"),
            ("#xiflook<>\nprintif(1 || true)\n", "XV3208"),
            ("printif(true and 1)\n", "XV3208"),
            ("printif(false or \"x\")\n", "XV3208"),
        )
        for source, code in cases:
            with self.subTest(source=source.strip()):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(source, "<logical-types>")
                self.assertEqual(caught.exception.code, code)

    def test_ir_records_typed_logical_nodes_and_canonicalizes_word_spellings(self) -> None:
        headed = self.frontend.frontend(
            "#xiflook<>\nflag = true && (!false)\nprintif(flag)\n", "<logical-ir>",
        )
        self.assertEqual(headed.mode, "headed")
        first = headed.statements[0]
        self.assertIsInstance(first, IRAssign)
        assert isinstance(first, IRAssign)
        self.assertIsInstance(first.expression, IRLogical)
        expression = first.expression
        self.assertEqual(expression.op, "&&")
        self.assertIsInstance(expression.right, IRUnaryNot)
        self.assertEqual(headed.to_obj()["statements"][0]["expression"]["kind"], "ir.logical")

        headless = self.frontend.frontend(
            "flag = true and not false\nprintif(flag)\n", "<logical-ir-headless>",
        )
        self.assertEqual(headless.mode, "headless")
        self.assertIsInstance(headless.statements[0], IRAssign)
        assert isinstance(headless.statements[0], IRAssign)
        expression = headless.statements[0].expression
        self.assertIsInstance(expression, IRLogical)
        self.assertEqual(expression.op, "&&")
        self.assertIsInstance(expression.right, IRUnaryNot)
        self.assertEqual(headless.to_obj()["statements"][0]["expression"]["kind"], "ir.logical")


if __name__ == "__main__":
    unittest.main()
