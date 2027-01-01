"""X-0.1.3 / M-0.1.1 regression tests: X generation, C/Python host modes."""
from __future__ import annotations

import gc
import os
from pathlib import Path
import shutil
import time
import tkinter as tk
import unittest
import uuid

from xcf.diagnostics import DiagnosticError
from xlang import (
    X_GRAMMAR_GENERATION,
    M_COMPATIBILITY_GENERATION,
    X_LANGUAGE_VERSION,
    __version__,
)
from xlang import basiclib as bl
from xlang import dictionary as xd
from xlang import gui as xg
from xlang import multilang as ml
from xlang.driver import Compiler
from xlang.modes import HEADED, HEADLESS, inspect_source


ROOT = Path(__file__).resolve().parents[1]


class GenerationAndLibraryTests(unittest.TestCase):
    def test_version_and_generation_constants_are_independent(self) -> None:
        self.assertEqual(__version__, "0.1.1-beta")
        self.assertEqual(X_LANGUAGE_VERSION, "X v0.1.1")
        self.assertEqual(X_GRAMMAR_GENERATION, "X-0.1.3")
        self.assertEqual(M_COMPATIBILITY_GENERATION, "M-0.1.1")

    def test_empty_x_header_selects_default_astdio_and_removes_c_header_semantics(self) -> None:
        for text in ("#xiflook<>\nprintif(1)\n", "## 无头\nprintif(1)\n"):
            info = inspect_source(text)
            self.assertEqual(info.c_header_lines, ())
            self.assertEqual(bl.resolve_libraries(text), ("astdio.xh",))
            self.assertEqual(Compiler().frontend(text).mode, HEADLESS if text.startswith("##") else HEADED)
        info = inspect_source("#include<>\nprintif(1)\n")
        self.assertEqual(info.c_header_lines, (1,))
        self.assertEqual(info.x_header_lines, ())
        self.assertEqual(info.name, "headless")
        with self.assertRaises(DiagnosticError) as caught:
            Compiler().frontend("#include<>\nprintif(1)\n")
        self.assertEqual(caught.exception.code, "XV1010")

    def test_explicit_x_libraries_are_strict(self) -> None:
        self.assertEqual(
            bl.resolve_libraries("#xiflook<astdio.xh>\nprintif(1)\n"), ("astdio.xh",)
        )
        cases = {
            "#xiflook<unknown.xh>\nprintif(1)\n": "XV1013",
            "#xiflook<astdio>\nprintif(1)\n": "XV1011",
            "#xiflook<astdio.c>\nprintif(1)\n": "XV1011",
        }
        for text, code in cases.items():
            with self.subTest(code=code, text=text), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(text)
            self.assertEqual(caught.exception.code, code)

    def test_astdio_descriptor_is_honest_about_experimental_coverage(self) -> None:
        lib = bl.load_library("astdio.xh")
        self.assertEqual(lib.generation, "X-0.1.3")
        # ``exports`` is the default native-x64 availability claim.  The
        # explicit cpp backend now covers the same measured exports.
        self.assertEqual(
            lib.exports,
            ("printif", "scunif", "ifinput", "str", "dif", "if", "ifs", "elif",
             "else", "while", "int", "loint", "float", "floats", "double", "for", "list"),
        )
        self.assertEqual(
            lib.cpp_backend_exports,
            ("printif", "scunif", "ifinput", "str", "dif", "if", "ifs", "elif",
             "else", "while", "int", "loint", "float", "floats", "double", "for"),
        )
        self.assertEqual(
            lib.declared_only,
            ("andifs", "afts", "ifos", "rootos", "rtos"),
        )
        self.assertEqual(set(lib.exports) - set(lib.cpp_backend_exports), {"list"})
        self.assertTrue(set(lib.exports).isdisjoint(lib.declared_only))
        self.assertNotIn("uibox", lib.exports)
        self.assertNotIn("uibox", lib.cpp_backend_exports)
        with self.assertRaises(ValueError):
            bl.load_library("asdrd.xh")
        entry = xd.find_entry("astdio.xh")
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertIn("基本库源码层与契约（实验性）", entry.title)
        self.assertIn("不等于完整原始库", entry.tagline)
        self.assertIn("输入2项+数值/文本str 6重载为纯X包装", entry.tagline)
        self.assertIn("契约独立文件", entry.tagline)
        self.assertIn("默认原生实测17项", entry.tagline)
        notes = "\n".join(entry.notes)
        self.assertIn("native-x64", notes)
        self.assertIn("浮点直接生成 x64/SSE 机器码", notes)
        self.assertIn("显式 cpp", notes)

    def test_new_ready_tutorial_and_program_entry_use_x_header(self) -> None:
        start = xd.find_entry("start")
        assert start is not None
        self.assertTrue(start.example.startswith("#xiflook<>"))
        self.assertNotIn("#xiflook<...>", start.example)
        with self.assertRaises(DiagnosticError):
            Compiler().frontend(start.example.replace("#xiflook<>", "#include<>"))


class CompletionAndHighlightTests(unittest.TestCase):
    def test_language_specific_completion_prefixes_and_document_words(self) -> None:
        self.assertIn("printif", ml.completion_candidates(ml.X, "pri", "printif symbol"))
        self.assertIn("and", ml.completion_candidates(ml.X, "an"))
        self.assertIn("or", ml.completion_candidates(ml.X, "o"))
        self.assertIn("not", ml.completion_candidates(ml.X, "no"))
        self.assertIn("printf", ml.completion_candidates(ml.C, "pri", "printf symbol"))
        self.assertIn("print", ml.completion_candidates(ml.PYTHON, "pri", "print symbol"))
        self.assertNotIn("printif", ml.completion_candidates(ml.C, "pri"))
        self.assertNotIn("printf", ml.completion_candidates(ml.PYTHON, "pri"))
        self.assertIn("my_sum", ml.completion_candidates(ml.X, "my_", "my_sum = 1"))
        self.assertEqual(ml.completion_candidates(ml.X, "no-such"), ())
        self.assertIn("printif", ml.completion_candidates(ml.X, ""))

    def test_c_and_python_highlighters_keep_strings_and_comments_separate(self) -> None:
        c_text = '#include <stdio.h>\n// note\nint x = 1; printf("if");'
        c_spans = ml.highlight_spans(c_text, ml.C)
        tags = {c_text[s:e]: tag for tag, s, e in c_spans}
        self.assertEqual(tags["// note"], "comment")
        self.assertEqual(tags['"if"'], "string")
        self.assertEqual(tags["int"], "keyword")
        self.assertEqual(tags["#include <stdio.h>"], "mode_header")
        self.assertNotIn("#include <stdio.h>", [k for k, v in tags.items() if v == "comment"])
        py_text = '# note\ndef f():\n    return print("def")\n'
        py_spans = ml.highlight_spans(py_text, ml.PYTHON)
        tags = {py_text[s:e]: tag for tag, s, e in py_spans}
        self.assertEqual(tags["# note"], "comment")
        self.assertEqual(tags["def"], "keyword")
        self.assertEqual(tags['"def"'], "string")

    def test_x_editor_highlights_logical_symbols_and_word_keywords(self) -> None:
        source = "#xiflook<>\nflag = true && !false\nword = true and not false\n1 & 2\n1 =&= 2\n"
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk unavailable: {exc}")
            app._load_text(source, "logical.x", None)
            app.update()
            app._highlight_all()

            def tagged(tag: str) -> list[str]:
                ranges = app.text.tag_ranges(tag)
                return [
                    app.text.get(ranges[i], ranges[i + 1])
                    for i in range(0, len(ranges), 2)
                ]

            self.assertIn("&&", tagged("operator"))
            self.assertIn("&", tagged("operator"))
            self.assertIn("=&=", tagged("operator"))
            self.assertIn("!", tagged("operator"))
            self.assertIn("and", tagged("keyword"))
            self.assertIn("not", tagged("keyword"))
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_host_languages_map_to_extensions_templates_and_badges(self) -> None:
        self.assertEqual(ml.extension(ml.C), ".c")
        self.assertEqual(ml.extension(ml.PYTHON), ".py")
        self.assertEqual(ml.extension(ml.X), ".x")
        self.assertIn("#include <stdio.h>", ml.template(ml.C))
        self.assertIn('print("Hello from Python', ml.template(ml.PYTHON))
        self.assertIn("GCC", ml.badge(ml.C))
        self.assertIn("CPython", ml.badge(ml.PYTHON))
        self.assertEqual(ml.badge(ml.X), "")


class HostToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = ROOT / ".testtmp" / ("multilang-" + uuid.uuid4().hex[:10])
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.build = self.tmp / "build"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_python_run_and_build_use_borrowed_cpython(self) -> None:
        source = ml.PYTHON_SOURCE_TEMPLATE
        run = ml.run_host_action(ml.PYTHON, "run", source, "hello.py", str(self.tmp), self.build)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(
            run.stdout.decode("utf-8").replace("\r\n", "\n"),
            "Hello from Python in X Studio!\n",
        )
        built = ml.run_host_action(ml.PYTHON, "build", source, "hello.py", str(self.tmp), self.build)
        self.assertTrue(built.path.is_file())
        self.assertEqual(built.path.suffix, ".pyc")
        failed = ml.run_host_action(
            ml.PYTHON, "run", "raise RuntimeError('bad')\n", "bad.py", str(self.tmp), self.build
        )
        self.assertEqual(failed.returncode, 1)
        self.assertIn(b"RuntimeError: bad", failed.stderr)

    @unittest.skipUnless(os.name == "nt" and Path(r"D:\Dev\C-MSYS\ucrt64\bin\gcc.exe").is_file(), "host GCC required")
    def test_c_run_build_and_error_use_borrowed_gcc(self) -> None:
        source = ml.C_SOURCE_TEMPLATE
        run = ml.run_host_action(ml.C, "run", source, "hello.c", str(self.tmp), self.build)
        self.assertEqual(run.returncode, 0)
        self.assertIn("Hello from C in X Studio!", run.stdout.decode("utf-8").replace("\r\n", "\n"))
        built = ml.run_host_action(ml.C, "build", source, "hello.c", str(self.tmp), self.build)
        self.assertTrue(built.path.is_file())
        self.assertEqual(built.path.read_bytes()[:2], b"MZ")
        with self.assertRaises(ml.HostToolError) as caught:
            ml.run_host_action(ml.C, "run", "int main(void) { return nope; }\n", "bad.c", str(self.tmp), self.build)
        self.assertIn("GCC 编译失败", str(caught.exception))

    def test_only_x_is_an_owned_front_end_language(self) -> None:
        with self.assertRaises(ml.HostToolError):
            ml.run_host_action("C++", "run", "", "main.cpp", str(self.tmp), self.build)
        self.assertEqual(ml.template("C++"), "")


class StudioThreeLanguageTkTests(unittest.TestCase):
    def test_new_c_python_and_x_languages_are_separate_templates(self) -> None:
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk unavailable: {exc}")
            for language, suffix in ((ml.C, ".c"), (ml.PYTHON, ".py"), (ml.X, ".x")):
                with self.subTest(language=language):
                    app._action_new(language)
                    self.assertEqual(app._language, language)
                    self.assertEqual(app.file_title.cget("text"), "untitled" + suffix)
                    self.assertEqual(app._language, language)
                    if language == ml.C:
                        self.assertIn("int main", app.text.get("1.0", "end"))
                        self.assertIn("C11", app.mode_label.cget("text"))
                    elif language == ml.PYTHON:
                        self.assertIn("print(", app.text.get("1.0", "end"))
                        self.assertIn("CPython", app.mode_label.cget("text"))
                    else:
                        self.assertIn("#xiflook<>", app.text.get("1.0", "end"))
                        self.assertIn("astdio.xh", app.mode_label.cget("text"))
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_completion_popup_uses_current_language(self) -> None:
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk unavailable: {exc}")
            for language, text, prefix, expected in (
                (ml.X, "pri", "pri", "printif"),
                (ml.C, "int main(void) { pri", "pri", "printf"),
                (ml.PYTHON, "pri", "pri", "print"),
            ):
                with self.subTest(language=language):
                    app._load_text(text, "test" + ml.extension(language), None)
                    app.text.mark_set("insert", "end")
                    app._show_completions(True)
                    app.update()
                    self.assertIsNotNone(app._completion_popup)
                    self.assertIn(expected, app._completion_values[:12] or app._completion_values)
                    # The applied prefix is inserted through the same editor.
                    self.assertEqual(app._completion_prefix, prefix)
                    app._hide_completions()
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_gui_c_and_python_run_workflow_reaches_idle(self) -> None:
        old_build = xg.BUILD_DIR
        tmp_build = ROOT / ".testtmp" / ("studio-multilang-" + uuid.uuid4().hex[:10])
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk unavailable: {exc}")
            xg.BUILD_DIR = tmp_build
            for language, expected in (
                (ml.C, "Hello from C in X Studio!"),
                (ml.PYTHON, "Hello from Python in X Studio!"),
            ):
                with self.subTest(language=language):
                    app._action_new(language)
                    app._action_run()
                    deadline = time.time() + 45
                    while app._busy and time.time() < deadline:
                        app.update()
                        time.sleep(0.03)
                    self.assertFalse(app._busy, "host language run did not return to idle")
                    output = app.output.get("1.0", "end")
                    self.assertIn(expected, output)
                    self.assertIn("进程退出码 0", output)
                    self.assertIn("原生兼容首片", output)
                    self.assertIn("自有原生 x64", output)
                    self.assertIn("未调用 GCC 或 CPython", output)
        finally:
            xg.BUILD_DIR = old_build
            if app is not None:
                app.destroy()
            app = None
            gc.collect()
            shutil.rmtree(tmp_build, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
