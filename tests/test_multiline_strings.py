"""X multiline strings: triple single and triple double quoted literals."""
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
from xlang.modes import comment_spans, header_spans


ROOT = Path(__file__).resolve().parents[1]


class MultilineStringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("multiline-str-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.native = Compiler(NativeBackend())
        cls.cpp = Compiler(CppBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_source(self, name: str, source: str, compiler: Compiler | None = None) -> subprocess.CompletedProcess[bytes]:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        (self.native if compiler is None else compiler).build_ir(compile_file(str(path)), exe)
        return subprocess.run([str(exe)], capture_output=True, timeout=20)

    def test_native_both_triple_delimiters_preserve_body_newlines(self) -> None:
        source = "\n".join([
            "#xiflook<>",
            "## comment delimiters inside the body are data",
            'multiline_text = """line one',
            "    # not a comment",
            'line three"""',
            "single = '''alpha",
            "beta'''",
            "printif(multiline_text)",
            "printif(len(multiline_text))",
            "printif(str(multiline_text))",
            "printif(single)",
            "",
        ])
        result = self.run_source("native-bodies", source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "line one\n    # not a comment\nline three\n39\n"
            '"line one\\n    # not a comment\\nline three"\nalpha\nbeta\n',
        )

    def test_same_escape_rules_and_other_quote_characters(self) -> None:
        source = "\n".join([
            "## quoted examples",
            'a = """left\\nright\\tend\\\\slash\\"quote\\u4e2d"""',
            'b = "left\\nright\\tend\\\\slash\\"quote\\u4e2d"',
            "printif(a == b)",
            "printif(len(a))",
            "printif(a)",
            'doubles = """it\'s a "quoted" line"""',
            "printif(doubles)",
            'single = \'\'\'他说"你好"\'\'\'',
            "printif(single)",
            'tail = """one',
            'two""" + "!"',
            "printif(tail)",
            "",
        ])
        result = self.run_source("native-escapes", source)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8").splitlines(),
            ["True", "27", "left", "right\tend\\slash\"quote中",
             'it\'s a "quoted" line', '他说"你好"', "one", "two!"],
        )

    def test_explicit_cpp_backend_receives_the_same_string_value(self) -> None:
        source = 'text = """first\nsecond \'quote\' "double" """\nprintif(text)\nprintif(len(text))\n'
        result = self.run_source("cpp-body", source, self.cpp)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8"), 'first\nsecond \'quote\' "double" \n30\n')

    def test_header_comment_and_highlight_scanners_ignore_string_bodies(self) -> None:
        text = 'text = """\n#xiflook<>\n## not a comment\n# not a block\n"""\n## real comment\n'
        self.assertEqual(header_spans(text), ())
        comments = comment_spans(text)
        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0].kind, "line")
        self.assertEqual(comments[0].start, text.index("## real"))
        self.assertEqual(comments[0].end, len(text) - 1)

    def test_missing_triple_close_and_single_line_newline_are_rejected(self) -> None:
        for name, source in (
            ("unterminated", 'text = """open\nstill open\nprintif(1)\n'),
            ("single-line", 'printif("open\nnext")\n'),
            ("bad-escape", 'text = """bad\\q"""\n'),
        ):
            with self.subTest(name=name):
                path = self.tmp / f"{name}.x"
                path.write_text(source, encoding="utf-8", newline="\n")
                with self.assertRaises(DiagnosticError) as caught:
                    self.native.frontend(source, str(path))
                self.assertEqual(caught.exception.code, "XV1002")


if __name__ == "__main__":
    unittest.main()
