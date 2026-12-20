"""Regression tests for compiler diagnostics and X Studio editing safety."""
from __future__ import annotations

import gc
import shutil
import subprocess
import sys
import tkinter as tk
import unittest
import uuid
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xcf.diagnostics import DiagnosticError
from xlang import Compiler
from xlang import gui as xg
from xlang import multilang as ml
from xlang.ir import IRFloatConst, XType


class CompilerRobustnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = Compiler()

    def ir(self, text: str):
        return self.compiler.frontend(text, "regression.x")

    def failure(self, text: str) -> DiagnosticError:
        with self.assertRaises(DiagnosticError) as caught:
            self.ir(text)
        return caught.exception

    def test_program_scope_visible_after_block_and_single_typed_storage(self) -> None:
        module = self.ir(
            "ifs 1 == 1:\n"
            "    inside = 1\n"
            "printif(inside)\n"
        )
        self.assertEqual([(name, ty.value) for name, ty in module.symbols],
                         [("inside", "int")])
        # Same variable storage must not pretend to be str in one sibling.
        error = self.failure(
            'ifs 1 == 1:\n'
            '    value = 1\n'
            'else:\n'
            '    value = "s"\n'
            'printif(value)\n'
        )
        self.assertEqual(error.code, "XV3302")

    def test_large_integer_is_a_diagnostic_not_a_python_exception(self) -> None:
        error = self.failure("printif(" + "9" * 5000 + ")\n")
        self.assertEqual(error.code, "XV3101")
        self.assertIn("loint", error.render())
        # The explicit wide constructor still accepts its closed upper bound.
        module = self.ir("printif(loint(18446744073709551616))\n")
        self.assertEqual(len(module.statements), 1)

    def test_deep_expression_nesting_is_a_diagnostic_not_recursion_crash(self) -> None:
        text = "printif(" + "(" * 400 + "1" + ")" * 400 + ")\n"
        error = self.failure(text)
        self.assertEqual(error.code, "XV2014")
        self.assertIn("嵌套过深", error.render())

    def test_legacy_sum_rejects_ignored_return_annotation(self) -> None:
        error = self.failure(
            "dif sum（int/int……） -> str：\n    sum=a+b+……\n"
        )
        self.assertEqual(error.code, "XV2026")

    def test_top_level_calls_cannot_forward_reference(self) -> None:
        error = self.failure(
            "printif(later(1))\n"
            "dif later(a: int) -> int:\n"
            "    ruturn a + 1\n"
        )
        self.assertEqual(error.code, "XV3213")
        self.assertIn("此前定义", error.render())
        # Recursive calls and calls to earlier functions remain valid.
        self.ir(
            "dif fact(n: int) -> int:\n"
            "    ifs n <= 1:\n"
            "        ruturn 1\n"
            "    ruturn n * fact(n - 1)\n"
            "printif(fact(5))\n"
        )

    def test_parameter_names_cannot_shadow_functions(self) -> None:
        prefix = "dif f(a: int) -> int:\n    ruturn a\n"
        for text in (
            prefix + "dif g(f: int) -> int:\n    ruturn f + 1\n",
            "dif f(f: int) -> int:\n    ruturn f + 1\n",
        ):
            with self.subTest(bad=text.splitlines()[-2]):
                self.assertEqual(self.failure(text).code, "XV3301")

    def test_double_literal_keeps_target_precision_and_number_formats(self) -> None:
        module = self.ir(
            "printif(dabou(1.065))\n"
            "printif(floats(1.065))\n"
        )
        for stmt, ty in zip(module.statements, (XType.DABOU, XType.FLOATS)):
            literal = stmt.value
            self.assertIsInstance(literal, IRFloatConst)
            self.assertIs(literal.ty, ty)
            self.assertEqual(literal.value.hex(), float(1.065).hex())
        tmp = ROOT / ".testtmp" / ("quality-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            source = (
                "printif(dabou(1.065))\n"
                "printif(dabou(0.335))\n"
                "printif(floats(1.065))\n"
                "printif(dabou(1.25))\n"
            )
            artifact = self.compiler.build_text(source, "regression-float.x", tmp / "float.exe")
            result = subprocess.run([str(artifact.output)], capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            # printif keeps the established two-decimal display; the typed
            # constants above prove that narrowing happens only for float.
            self.assertEqual(result.stdout.decode("utf-8"), "1.06\n0.34\n1.06\n1.25\n")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class EditorSafetyTests(unittest.TestCase):
    def _app(self) -> xg.XStudio:
        try:
            app = xg.XStudio()
            app.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        app._closing = True
        return app

    def _close(self, app) -> None:
        if app is not None:
            app.destroy()
        gc.collect()

    def test_editing_while_find_open_does_not_move_caret_or_overwrite(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("alpha beta\nalpha gamma\nprintif(1)\n", "find.x", None)
            app._open_find()
            app.find_var.set("alpha")
            app.update_idletasks()
            app.text.mark_set("insert", "2.11")
            app.text.insert("2.11", "X")
            app.update_idletasks()
            app.text.insert("insert", "Y")
            app.update_idletasks()
            self.assertEqual(app.text.get("1.0", "2.end"), "alpha beta\nalpha gammaXY")
            self.assertEqual(app.text.index("insert"), "2.13")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "alpha")
        finally:
            self._close(app)

    def test_clicking_elsewhere_dismisses_popup_and_tab_is_plain_indent(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("value = 1\npri\n", "t.py", None)
            app.text.mark_set("insert", "2.end")
            app._show_completions(True)
            self.assertIsNotNone(app._completion_popup)
            # Simulate the mouse placing the caret at line 1 after popup opened.
            app.text.mark_set("insert", "1.end")
            app._on_text_click()
            self.assertIsNone(app._completion_popup)
            self.assertEqual(app._insert_tab(), "break")
            self.assertEqual(app.text.get("1.0", "2.end"), "value = 1    \npri")
        finally:
            self._close(app)

    def test_apostrophe_in_x_comment_does_not_open_multiline_string(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("## don't split this line\nx = 1\ny = 'hi'\nprintif(x)\n",
                           "comment.x", None)
            app._highlight_all()
            ranges = app.text.tag_ranges("string")
            self.assertEqual(len(ranges), 2)
            self.assertEqual(app.text.get(ranges[0], ranges[1]), "'hi'")
            self.assertTrue(app.text.tag_ranges("comment"))
        finally:
            self._close(app)

    def test_save_as_updates_language_for_new_extension(self) -> None:
        app = None
        tmp = ROOT / ".testtmp" / ("ui-save-as-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            app = self._app()
            app._load_text("#xiflook<>\nprintif(1)\n", "untitled.x", None)
            target = tmp / "converted.py"
            with mock.patch.object(xg.filedialog, "asksaveasfilename", return_value=str(target)):
                self.assertTrue(app._action_save_as())
            self.assertEqual(app._language, ml.PYTHON)
            self.assertTrue(target.is_file())
            self.assertIn("Python", app.mode_label.cget("text"))
        finally:
            self._close(app)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_python_shebang_survives_line_comment_toggle(self) -> None:
        app = None
        try:
            app = self._app()
            original = "#!/usr/bin/env python3\nprint('hi')\n"
            app._load_text(original, "script.py", None)
            app.text.mark_set("insert", "1.0")
            app._toggle_line_comment()
            self.assertEqual(app.text.get("1.0", "end-1c"), original)
            app.text.tag_add("sel", "1.0", "2.end")
            app._toggle_line_comment()
            self.assertEqual(app.text.get("1.0", "end-1c"),
                             "#!/usr/bin/env python3\n# print('hi')\n")
            app.text.tag_add("sel", "1.0", "2.end")
            app._toggle_line_comment()
            self.assertEqual(app.text.get("1.0", "end-1c"), original)
        finally:
            self._close(app)

    def test_tab_and_enter_replace_selected_text(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("alpha beta\n", "select.py", None)
            app.text.tag_add("sel", "1.0", "1.5")
            app.text.mark_set("insert", "1.5")
            app._insert_tab()
            self.assertEqual(app.text.get("1.0", "end-1c"), "     beta\n")
            app._load_text("alpha beta gamma\nsecond\n", "select.x", None)
            app.text.tag_add("sel", "1.0", "1.5")
            app.text.mark_set("insert", "1.5")
            app._insert_newline_indent()
            self.assertEqual(app.text.get("1.0", "end-1c"), "\n  beta gamma\nsecond\n")
        finally:
            self._close(app)


if __name__ == "__main__":
    unittest.main()
