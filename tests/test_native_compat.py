"""Owned native-x64 compatibility slices for small C11 and Python sources."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock
import uuid

from xcf.diagnostics import DiagnosticError
from xlang import multilang as ml
from xlang import native_compat as nc

ROOT = Path(__file__).resolve().parent.parent


class NativeCompatibilityCompilerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = ROOT / ".testtmp" / ("native-compat-" + uuid.uuid4().hex[:10])
        self.tmp.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_c_and_python_templates_compile_native_and_run(self) -> None:
        for language, template, expected in (
            (ml.C, ml.C_SOURCE_TEMPLATE, "Hello from C in X Studio!"),
            (ml.PYTHON, ml.PYTHON_SOURCE_TEMPLATE, "Hello from Python in X Studio!"),
        ):
            with self.subTest(language=language):
                self.assertTrue(ml.native_compatible(language, template))
                # A regression would call this borrowed host path.  Native
                # sources must never reach it.
                with mock.patch.object(
                    ml, "run_host_action", side_effect=AssertionError("borrowed host called")
                ):
                    outcome = ml.run_language_action(
                        language, "run", template, "template", str(ROOT), self.tmp
                    )
                self.assertTrue(outcome.native)
                self.assertEqual(outcome.returncode, 0)
                self.assertEqual(outcome.stdout.decode("utf-8"), expected + "\n")
                self.assertEqual(outcome.stderr, b"")
                self.assertTrue(outcome.path.is_file())
                self.assertIn("原生", ml.native_badge(language))

    def test_c_puts_and_format_free_printf_preserve_newlines(self) -> None:
        source = (
            '#include <stdio.h>\n'
            'int main(void) {\n'
            '  puts("alpha");\n'
            '  printf("beta\\n");\n'
            '  printf("two\\nlines\\n");\n'
            '  return 0;\n'
            '}\n'
        )
        outcome = ml.run_native_action(
            ml.C, "run", source, "lines.c", str(ROOT), self.tmp
        )
        self.assertEqual(outcome.returncode, 0)
        self.assertEqual(outcome.stdout, b"alpha\nbeta\ntwo\nlines\n")

    def test_c_non_native_features_have_explicit_diagnostics_and_no_artifact(self) -> None:
        cases = {
            "XNC1102": (
                '#include <stdio.h>\nint main(void) { printf("%d\\n", 7); return 0; }\n'
            ),
            "XNC1103": (
                '#include <stdio.h>\nint main(void) { printf("x\\n"); return 3; }\n'
            ),
        }
        for code, source in cases.items():
            with self.subTest(code=code):
                out = self.tmp / (code + ".exe")
                with self.assertRaises(DiagnosticError) as caught:
                    nc.build(ml.C, source, "unsupported.c", out)
                self.assertEqual(caught.exception.diagnostic.code, code)
                self.assertFalse(out.exists())

    def test_c_statement_after_return_is_not_silently_executed(self) -> None:
        source = (
            '#include <stdio.h>\nint main(void) {\n'
            '  printf("before\\n");\n  return 0;\n  printf("after\\n");\n}\n'
        )
        with self.assertRaises(DiagnosticError) as caught:
            nc.compile_module(ml.C, source, "unreachable.c")
        self.assertEqual(caught.exception.diagnostic.code, "XNC1103")

    def test_python_subset_variables_loops_print_and_arithmetic(self) -> None:
        source = (
            '"""module docstring ignored"""\n'
            "total = 0\n"
            "i = 0\n"
            "while i < 6:\n"
            "    total += i\n"
            "    i += 1\n"
            'print("sum", total)\n'
            "print(2 + 3 * 4)\n"
            "print(-2 * 3 - 1)\n"
        )
        outcome = ml.run_native_action(
            ml.PYTHON, "run", source, "loops.py", str(ROOT), self.tmp
        )
        self.assertTrue(outcome.native)
        self.assertEqual(outcome.stdout.decode("utf-8"), "sum 15\n14\n-7\n")
        self.assertEqual(outcome.returncode, 0)

    def test_python_branches_strings_and_comparisons(self) -> None:
        source = (
            "x = 2\n"
            'label = "low"\n'
            "if x == 2:\n"
            '    label += "-two"\n'
            "elif x > 2:\n"
            '    label = "high"\n'
            "else:\n"
            '    label = "other"\n'
            "if label == \"low-two\":\n"
            '    print("string-equal")\n'
            "if label != \"x\":\n"
            '    print("string-not-equal")\n'
            "if 3 >= 4:\n"
            '    print("wrong")\n'
            "else:\n"
            '    print("int-compare-ok")\n'
        )
        outcome = ml.run_native_action(
            ml.PYTHON, "run", source, "branches.py", str(ROOT), self.tmp
        )
        self.assertEqual(outcome.returncode, 0)
        self.assertEqual(
            outcome.stdout.decode("utf-8"),
            "string-equal\nstring-not-equal\nint-compare-ok\n",
        )

    def test_python_language_boundaries_are_explicit(self) -> None:
        cases = (
            ("XNC2101", "x = 4294967297\n"),
            ("XNC2102", "x = 7 // 2\n"),
            ("XNC2101", "x = True\n"),
            ("XNC2001", "if True\n    print(1)\n"),
        )
        for index, (code, source) in enumerate(cases):
            with self.subTest(code=code, case=index):
                with self.assertRaises(DiagnosticError) as caught:
                    nc.compile_module(ml.PYTHON, source, "boundary.py")
                self.assertEqual(caught.exception.diagnostic.code, code)

    def test_python_int_arithmetic_uses_x_cyclic_int_not_python_bignum(self) -> None:
        source = "x = 4294967296\nprint(x + 1)\n"
        outcome = ml.run_native_action(
            ml.PYTHON, "run", source, "overflow.py", str(ROOT), self.tmp
        )
        # The Python-compat slice lowers ordinary int arithmetic to the same
        # X-0.1.5 closed cyclic int as headed/headless X; it must not silently
        # acquire Python's arbitrary-precision result 4294967297.
        self.assertEqual(outcome.returncode, 0)
        self.assertEqual(outcome.stderr, b"")
        self.assertEqual(outcome.stdout, b"-4294967296\n")

    def test_non_native_source_falls_back_to_borrowed_host_only_when_available(self) -> None:
        unsupported = (
            '#include <stdio.h>\n'
            'int main(void) { printf("%d\\n", 7); return 0; }\n'
        )
        self.assertFalse(ml.native_compatible(ml.C, unsupported))
        sentinel = ml.HostOutcome(ml.C, "build", self.tmp / "host.exe", 0.1, 0.2)
        with mock.patch.object(ml, "run_host_action", return_value=sentinel) as host:
            outcome = ml.run_language_action(
                ml.C, "build", unsupported, "host.c", str(ROOT), self.tmp
            )
        self.assertIs(outcome, sentinel)
        self.assertFalse(outcome.native)
        host.assert_called_once()

    def test_cli_native_compat_builds_real_pe_without_borrowed_host(self) -> None:
        from xlang.__main__ import main

        source = self.tmp / "hello.py"
        target = self.tmp / "hello.exe"
        source.write_text('print("native", 6 * 7)\n', encoding="utf-8")
        with mock.patch.object(ml, "run_host_action", side_effect=AssertionError("host called")):
            self.assertEqual(
                main(["native-compat", "python", str(source), "-o", str(target)]), 0
            )
        self.assertTrue(target.is_file())
        result = subprocess.run([str(target)], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"native 42\n")


if __name__ == "__main__":
    unittest.main()
