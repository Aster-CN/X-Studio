"""Regression: code snippets in the dictionary must retain block indentation."""
from __future__ import annotations

import gc
import tkinter as tk
import unittest

from xlang import dictionary as xd
from xlang import gui as xg


class DictionarySyntaxLayoutTests(unittest.TestCase):
    def test_nested_syntax_keeps_its_relative_indentation(self) -> None:
        break_syntax = xd.find_entry("break").syntax
        self.assertEqual(
            break_syntax,
            (
                "for i in 5:",
                "    if i == 3:",
                "        break",
                "## 循环外写 break 会产生编译错误",
            ),
        )

        continue_syntax = xd.find_entry("continue").syntax
        self.assertIn("    i = i + 1", continue_syntax)
        self.assertIn("    if i == 2:", continue_syntax)
        self.assertIn("        continue", continue_syntax)

        dif_syntax = xd.find_entry("dif").syntax
        self.assertIn("    add=a+b+……", dif_syntax)
        self.assertIn("        ruturn 0", dif_syntax)

        ruturn_syntax = xd.find_entry("ruturn").syntax
        self.assertTrue(any(line.startswith("    ruturn 表达式") for line in ruturn_syntax))
        # Standalone lines are not accidentally indented by the normalization.
        self.assertIn("ruturn                ← 仅无值函数：提前结束，不产生返回值", ruturn_syntax)

    def test_search_and_plain_text_still_work_after_layout_normalization(self) -> None:
        self.assertEqual(xd.search_entries("break")[0].key, "break")
        self.assertEqual(xd.search_entries("ruturn")[0].key, "ruturn")
        for entry in xd.DICTIONARY_ENTRIES:
            self.assertFalse(any("\r" in line for line in entry.syntax))
            self.assertTrue(all(line == line.strip("\n") for line in entry.syntax))

    def test_real_dictionary_window_renders_nested_code_with_spaces(self) -> None:
        try:
            app = xg.XStudio()
            app.withdraw()
            app.update()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        try:
            app.command_var.set("help")
            app._submit_command()
            app.update()
            window = app._dictionary_window
            self.assertIsNotNone(window)
            assert window is not None
            window.search_var.set("break")
            app.update()
            detail = window.detail.get("1.0", "end").splitlines()
            self.assertIn("    if i == 3:", detail)
            self.assertIn("        break", detail)
        finally:
            try:
                for after_id in app.tk.call("after", "info"):
                    app.after_cancel(after_id)
                app.destroy()
            except tk.TclError:
                pass
            # Collect Tk widget cycles on the main thread.
            gc.collect()


if __name__ == "__main__":
    unittest.main()
