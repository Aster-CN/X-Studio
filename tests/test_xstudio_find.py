"""X Studio in-editor find bar (Ctrl+F / toolbar)."""
from __future__ import annotations

import gc
import tkinter as tk
import unittest

from xlang import gui as xg


class StudioFindTests(unittest.TestCase):
    def _app(self) -> xg.XStudio:
        try:
            app = xg.XStudio()
            app.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        # Keep only the deterministic widgets; prevent the startup auto-run
        # timer from replacing our fixture while this synchronous test runs.
        app._closing = True
        return app

    def _children_text(self, widget: tk.Misc) -> list[str]:
        found: list[str] = []
        for child in widget.winfo_children():
            if isinstance(child, tk.Button):
                found.append(str(child.cget("text")))
            found.extend(self._children_text(child))
        return found

    def test_toolbar_and_shortcut_expose_find_and_selection_seeds_query(self) -> None:
        app = None
        try:
            app = self._app()
            self.assertTrue(app.bind_all("<Control-f>"))
            self.assertIn("查找 Ctrl+F", self._children_text(app))
            app._load_text("one needle two\nneedle three\n", "find.x", None)
            app.text.tag_add("sel", "1.4", "1.10")
            self.assertEqual(app._open_find(), "break")
            self.assertTrue(app._find_visible)
            self.assertEqual(app.find_var.get(), "needle")
            self.assertEqual(app.find_count.cget("text"), "1 / 2")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "needle")
            ranges = app.text.tag_ranges("find_hit")
            self.assertEqual(len(ranges), 4)  # two hits -> two start/end pairs
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_find_is_literal_case_insensitive_wraps_and_updates_count(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("Value = 1\nvalue = Value\n[value]\n", "find.x", None)
            app._open_find()
            app.find_var.set("value")
            self.assertEqual(app.find_count.cget("text"), "1 / 4")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "Value")
            app._find_refresh(1)
            self.assertEqual(app.find_count.cget("text"), "2 / 4")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "value")
            app._find_refresh(1)
            self.assertEqual(app.find_count.cget("text"), "3 / 4")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "Value")
            app._find_refresh(1)
            self.assertEqual(app.find_count.cget("text"), "4 / 4")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "value")
            app._find_refresh(1)
            self.assertEqual(app.find_count.cget("text"), "1 / 4")
            self.assertEqual(app.text.get("sel.first", "sel.last"), "Value")
            app._find_refresh(-1)
            self.assertEqual(app.find_count.cget("text"), "4 / 4")
            app.find_var.set(".*")  # literal, not a regex
            self.assertEqual(app.find_count.cget("text"), "无匹配")
            self.assertEqual(app.text.tag_ranges("find_hit"), ())
            app.find_var.set("")
            self.assertEqual(app.find_count.cget("text"), "输入关键词")
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_escape_close_hides_bar_and_clears_search_highlights(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("alpha beta alpha\n", "find.x", None)
            app._open_find()
            app.find_var.set("alpha")
            self.assertEqual(app.find_count.cget("text"), "1 / 2")
            self.assertEqual(app._find_shortcut(0), "break")
            self.assertFalse(app._find_visible)
            self.assertEqual(str(app.find_bar.winfo_manager()), "")
            self.assertEqual(app.text.tag_ranges("find_hit"), ())
            self.assertEqual(app.text.tag_ranges("sel"), ())
            # Reopening recomputes from the current source and resets to 1.
            app._load_text("alpha alpha\n", "find.x", None)
            app._open_find()
            self.assertEqual(app.find_var.get(), "alpha")
            self.assertEqual(app.find_count.cget("text"), "1 / 2")
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()


if __name__ == "__main__":
    unittest.main()
