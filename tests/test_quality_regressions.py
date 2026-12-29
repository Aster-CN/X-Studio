"""Regression tests for compiler diagnostics and X Studio editing safety."""
from __future__ import annotations

import gc
import os
import shutil
import subprocess
import sys
import time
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
from xlang.proc import run_clean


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
            "printif(double(1.065))\n"
            "printif(floats(1.065))\n"
        )
        for stmt, ty in zip(module.statements, (XType.DOUBLE, XType.FLOATS)):
            literal = stmt.value
            self.assertIsInstance(literal, IRFloatConst)
            self.assertIs(literal.ty, ty)
            self.assertEqual(literal.value.hex(), float(1.065).hex())
        tmp = ROOT / ".testtmp" / ("quality-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            source = (
                "printif(double(1.065))\n"
                "printif(double(0.335))\n"
                "printif(floats(1.065))\n"
                "printif(double(1.25))\n"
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


class AdditionalQualityRegressionTests(unittest.TestCase):
    """Regression coverage for the second independent quality audit."""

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

    def test_float_to_integer_truncates_toward_zero_once(self) -> None:
        tmp = ROOT / ".testtmp" / ("audit-float-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            source = (
                "printif(int(double(2.59)))\n"
                "printif(int(float(2.59)))\n"
                "printif(int(floats(2.59)))\n"
                "printif(int(double(-2.59)))\n"
                "printif(int(double(2.5001)))\n"
                "printif(int(float(15.6)))\n"
                "printif(loint(double(-2.6)))\n"
            )
            artifact = Compiler().build_text(source, "audit-float.x", tmp / "float.exe")
            result = subprocess.run([str(artifact.output)], capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            self.assertEqual(result.stdout.decode("utf-8"), "2\n2\n2\n-2\n2\n15\n-2\n")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_long_flat_add_chain_is_a_diagnostic_not_recursion_error(self) -> None:
        expression = "+".join(["1"] * 1200)
        with self.assertRaises(DiagnosticError) as caught:
            Compiler().frontend("#xiflook<>\nx = " + expression + "\nprintif(x)\n", "long.x")
        self.assertEqual(caught.exception.code, "XV2014")
        self.assertIn("安全递归上限", caught.exception.render())

    @unittest.skipUnless(os.name == "nt", "Windows Job Object regression")
    def test_borrowed_tool_timeout_kills_whole_process_tree(self) -> None:
        tmp = ROOT / ".testtmp" / ("audit-proc-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        pidfile = tmp / "child.pid"
        try:
            script = (
                "import subprocess,sys,time\n"
                "from pathlib import Path\n"
                "child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(90)'])\n"
                f"Path({str(pidfile)!r}).write_text(str(child.pid), encoding='ascii')\n"
                "print('child-started',flush=True)\n"
                "time.sleep(90)\n"
            )
            started = time.perf_counter()
            with self.assertRaises(subprocess.TimeoutExpired):
                run_clean([sys.executable, "-B", "-c", script], capture_output=True, timeout=1.5, cwd=tmp)
            elapsed = time.perf_counter() - started
            self.assertLess(elapsed, 8.0, "timeout returned only after the 90s grandchild")
            self.assertTrue(pidfile.is_file())
            pid = int(pidfile.read_text(encoding="ascii"))
            alive = True
            for _ in range(20):
                probe = subprocess.run(
                    ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                    capture_output=True, text=True, timeout=10,
                )
                alive = str(pid) in probe.stdout
                if not alive:
                    break
                time.sleep(0.1)
            self.assertFalse(alive, "the grandchild survived the host-tool timeout")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_busy_save_does_not_discard_dirty_state_or_output(self) -> None:
        app = None
        tmp = ROOT / ".testtmp" / ("audit-busy-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            target = tmp / "busy.x"
            original = "#xiflook<>\nprintif(1)\n"
            target.write_text(original, encoding="utf-8", newline="\n")
            app = self._app()
            app._set_active_sample(None)
            app._load_text(original, target.name, target)
            app.text.insert("end-1c", "printif(2)\n")
            app.update()
            app._set_output_hint("previous compile report")
            before_output = app.output.get("1.0", "end-1c")
            app._set_busy(True)
            try:
                self.assertFalse(app._action_save())
                self.assertEqual(target.read_text(encoding="utf-8"), original)
                self.assertTrue(app._dirty)
                self.assertEqual(app.output.get("1.0", "end-1c"), before_output)
                self.assertFalse(app._action_new())
            finally:
                app._set_busy(False)
        finally:
            self._close(app)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_failed_save_as_is_transactional(self) -> None:
        app = None
        tmp = ROOT / ".testtmp" / ("audit-saveas-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            app = self._app()
            app._set_active_sample(None)
            app._load_text("#xiflook<>\nprintif(1)\n", "untitled.x", None)
            app.text.insert("end-1c", "printif(2)\n")
            app.update()
            target = tmp / "would-be.py"
            with (
                mock.patch.object(xg.filedialog, "asksaveasfilename", return_value=str(target)),
                mock.patch.object(Path, "write_text", side_effect=OSError("disk full")),
                mock.patch.object(xg.messagebox, "showerror") as shown,
            ):
                self.assertFalse(app._action_save_as())
            shown.assert_called_once()
            self.assertEqual(app._current_title, "untitled.x")
            self.assertIsNone(app._current_path)
            self.assertEqual(app._language, ml.X)
            self.assertIsNone(app._active_sample)
            self.assertTrue(app._dirty)
            self.assertFalse(target.exists())
        finally:
            self._close(app)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_undo_after_save_marks_document_dirty_again(self) -> None:
        app = None
        tmp = ROOT / ".testtmp" / ("audit-undo-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            target = tmp / "undo.x"
            original = "#xiflook<>\nprintif(1)\n"
            target.write_text(original, encoding="utf-8", newline="\n")
            app = self._app()
            app._set_active_sample(None)
            app._load_text(original, target.name, target)
            app.text.insert("end-1c", "printif(2)\n")
            app.update()
            self.assertTrue(app._dirty)
            self.assertTrue(app._action_save())
            self.assertFalse(app._dirty)
            app.text.edit_undo()
            app.update()
            self.assertEqual(app.text.get("1.0", "end-1c"), original)
            self.assertTrue(app._dirty)
            self.assertIn("未保存", app.dirty_label.cget("text"))
            app.text.edit_redo()
            app.update()
            self.assertFalse(app._dirty)
            self.assertIn("已保存", app.dirty_label.cget("text"))
        finally:
            self._close(app)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_live_find_keeps_current_selection_and_next_starts_after_it(self) -> None:
        app = None
        try:
            app = self._app()
            app._set_active_sample(None)
            app._load_text("alpha beta\nalpha gamma\nalpha\n", "find.x", None)
            app._open_find()
            app.find_var.set("alpha")
            app.update()
            app._find_refresh(None)
            self.assertEqual(app.find_count.cget("text"), "1 / 3")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "alpha")
            app.text.insert("1.0", "X")
            app.update()
            self.assertEqual(app.find_count.cget("text"), "1 / 3")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "alpha")
            self.assertEqual(app.text.index("sel.first"), "1.1")
            app._find_refresh(1)
            self.assertEqual(app._find_index, 1)
            self.assertEqual(app.text.index("sel.first"), "2.0")
        finally:
            self._close(app)

    def test_startup_sample_is_synchronous_without_delayed_overwrite(self) -> None:
        app = None
        try:
            app = self._app()
            self.assertIsNone(app._auto_job)
            self.assertEqual(app._active_sample, "flow")
            self.assertEqual(app.text.get("1.0", "end-1c"), xg.SAMPLE_BY_KEY["flow"].code)
        finally:
            self._close(app)


if __name__ == "__main__":
    unittest.main()
