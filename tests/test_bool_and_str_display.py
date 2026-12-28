"""First-hand bool literal and string-display coverage on the default native path.

Aster §36-§39 confirms ``true/True/false/False`` as reserved boolean spellings.
The literals keep their source spelling in direct ``printif`` / ``str`` display;
values obtained from variables or computed comparisons use canonical
``True/False``.  ``str`` also accepts a string value and returns an escaped,
double-quoted display, for both literal and dynamically stored strings.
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


ROOT = Path(__file__).resolve().parents[1]


class BoolAndStrDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("bool-str-display-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=True)
        cls.frontend = Compiler()
        cls.native = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_source(
        self, name: str, source: str, backend: object | None = None,
    ) -> subprocess.CompletedProcess[bytes]:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        compiler = self.native if backend is None else Compiler(backend)  # type: ignore[arg-type]
        exe = self.tmp / f"{name}.exe"
        compiler.build_ir(compile_file(str(path)), exe)
        return subprocess.run([str(exe)], capture_output=True, timeout=20)

    def assert_runs(
        self, name: str, source: str, expected: list[str],
        backend: object | None = None,
    ) -> None:
        result = self.run_source(name, source, backend)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8").splitlines(), expected)

    def test_boolean_spellings_and_display_on_native_and_explicit_cpp(self) -> None:
        source = (
            "printif(true)\nprintif(True)\nprintif(false)\nprintif(False)\n"
            "a = True\nb = false\nprintif(a)\nprintif(b)\n"
            "printif(str(true))\nprintif(str(True))\nprintif(str(false))\nprintif(str(False))\n"
            "printif(str(a))\nprintif(str(b))\n"
        )
        expected = [
            "true", "True", "false", "False", "True", "False",
            '"true"', '"True"', '"false"', '"False"', '"True"', '"False"',
        ]
        self.assert_runs("native-literals", "#xiflook<>\n" + source, expected)
        self.assert_runs("cpp-literals", source, expected, CppBackend())

    def test_computed_comparisons_can_be_stored_and_displayed(self) -> None:
        source = (
            "flag = 1 < 2\nother = 2 < 1\n"
            "printif(flag)\nprintif(str(flag))\nprintif(other)\nprintif(str(other))\n"
            "printif(3 >= 3)\nprintif(str(4 > 5))\n"
        )
        expected = ["True", '"True"', "False", '"False"', "True", '"False"']
        self.assert_runs("native-computed", source, expected)
        self.assert_runs("cpp-computed", source, expected, CppBackend())

    def test_booleans_drive_if_and_while_conditions(self) -> None:
        source = (
            "flag = True\ncount = 0\n"
            "while flag:\n"
            "    count = count + 1\n"
            "    if count == 3:\n"
            "        flag = False\n"
            "printif(count)\n"
            "if flag:\n"
            "    printif(\"bad\")\n"
            "else:\n"
            "    printif(\"else-ok\")\n"
            "if 1 < 2:\n"
            "    printif(\"computed-condition-ok\")\n"
            "if True:\n"
            "    printif(\"literal-if-ok\")\n"
            "if false:\n"
            "    printif(\"bad\")\n"
            "else:\n"
            "    printif(\"literal-else-ok\")\n"
            "while false:\n"
            "    printif(\"bad\")\n"
            "printif(\"while-false-skipped\")\n"
        )
        expected = [
            "3", "else-ok", "computed-condition-ok", "literal-if-ok",
            "literal-else-ok", "while-false-skipped",
        ]
        self.assert_runs("native-conditions", source, expected)
        self.assert_runs("cpp-conditions", source, expected, CppBackend())

    def test_str_of_string_escapes_literals_and_variables(self) -> None:
        source = (
            'printif(str("a\\"b\\\\c\\n"))\n'
            'printif(str("x\\ty"))\n'
            's = "a\\"b\\\\c\\n"\n'
            "printif(str(s))\n"
            'printif("前缀" + str(s))\n'
        )
        escaped = '"a\\"b\\\\c\\n"'
        expected = [escaped, '"x\\ty"', escaped, "前缀" + escaped]
        self.assert_runs("native-strstr", source, expected)
        self.assert_runs("cpp-strstr", source, expected, CppBackend())

    def test_mixed_case_boolean_words_rejected_and_all_spellings_reserved(self) -> None:
        for word in ("TRUE", "FALSE", "TrUe", "fAlse"):
            with self.subTest(word=word):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(f"printif({word})\n", "<bool-negative>")
                self.assertEqual(caught.exception.code, "XV3206")
                message = caught.exception.diagnostic.message
                self.assertIn("true", message)
                self.assertIn("false", message)
        for spelling in ("true", "True", "false", "False"):
            with self.subTest(reserved=spelling):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(f"{spelling} = 1\n", "<bool-reserved>")
                self.assertEqual(caught.exception.code, "XV3102")

    def test_invalid_uses_stay_diagnostics_instead_of_host_fallback(self) -> None:
        for source, code in (
            ("x = True\nx = 1\n", "XV3302"),
            ("printif(true + 1)\n", "XV3203"),
            ("printif(str())\n", "XV3210"),
            ("printif(str(True, False))\n", "XV3210"),
        ):
            with self.subTest(source=source.strip()):
                with self.assertRaises(DiagnosticError) as caught:
                    self.frontend.frontend(source, "<bool-str-negative>")
                self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()
