"""Regression coverage for the two X Studio GUI bugs reported on 2026-12-22."""
from __future__ import annotations

import gc
import sys
import tkinter as tk
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xlang import gui as xg
from xlang import multilang as ml


class ReportedGuiBugTests(unittest.TestCase):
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

    def _assert_collapsed(self, app: xg.XStudio, letter: str) -> None:
        frame = app._sample_group_frames[letter]
        self.assertEqual(frame.winfo_manager(), "")
        for button in app._sample_group_bodies[letter]:
            self.assertEqual(button.winfo_manager(), "")
        self.assertNotIn("▼", app._sample_group_headers[letter].cget("text"))
        self.assertIn("▶", app._sample_group_headers[letter].cget("text"))

    def test_switching_or_closing_sample_groups_retracts_the_whole_body(self) -> None:
        app = None
        try:
            app = self._app()
            app.update_idletasks()
            # Initially only F is open.  Every other group frame must be hidden,
            # not left behind as an empty strip that reserves height.
            self.assertEqual(app._sample_group_frames["F"].winfo_manager(), "pack")
            for letter in app._sample_group_headers:
                if letter != "F":
                    self._assert_collapsed(app, letter)

            # Opening H must close F's frame itself, without an empty gap.
            app._toggle_sample_group("H")
            app.update_idletasks()
            self._assert_collapsed(app, "F")
            self.assertEqual(app._sample_group_frames["H"].winfo_manager(), "pack")
            self.assertGreater(app._sample_group_frames["H"].winfo_height(), 1)
            headers = list(app._sample_group_headers.values())
            y_f, y_h, y_o = [h.winfo_y() for h in headers[:3]]
            self.assertLess(y_f, y_h)
            self.assertLess(y_h, y_o)
            # A fully retracted F section leaves only its header between F and
            # H (plus the tiny pack gap), not a stale 44px empty body.
            self.assertLess(
                y_h - y_f, app._sample_group_headers["F"].winfo_height() + 6
            )
            # The open H section does reserve its real body between H and O.
            self.assertGreater(
                y_o - y_h, app._sample_group_headers["H"].winfo_height() + 30
            )

            # Toggling the open group closes it completely; toggling back opens
            # its buttons again and restores pack order after its own header.
            app._toggle_sample_group("H")
            app.update_idletasks()
            self._assert_collapsed(app, "H")
            self.assertEqual(app._sample_expanded, None)
            app.update_idletasks()
            y_h, y_o = [h.winfo_y() for h in list(app._sample_group_headers.values())[1:3]]
            self.assertLess(
                y_o - y_h, app._sample_group_headers["H"].winfo_height() + 6
            )
            app._toggle_sample_group("H")
            app.update_idletasks()
            self.assertEqual(app._sample_group_frames["H"].winfo_manager(), "pack")
            self.assertTrue(
                all(button.winfo_manager() == "pack" for button in app._sample_group_bodies["H"])
            )
            self.assertTrue(all(b.winfo_height() > 1 for b in app._sample_group_bodies["H"]))
        finally:
            self._close(app)

    def test_enter_and_tab_replace_only_the_prefix_after_indentation(self) -> None:
        for language, name, typed, completed in (
            (ml.X, "reported.x", "pri", "printif"),
            (ml.C, "reported.c", "pri", "printf"),
            (ml.PYTHON, "reported.py", "pri", "print"),
        ):
            with self.subTest(language=language, key="Return"):
                app = None
                try:
                    app = self._app()
                    app._load_text("value = 1\n    " + typed, name, None)
                    app.text.mark_set("insert", "2.end")
                    app._show_completions(True)
                    self.assertEqual(app._completion_prefix, typed)
                    self.assertIn(completed, app._completion_values)
                    self.assertEqual(app._insert_newline_indent(), "break")
                    self.assertEqual(
                        app.text.get("1.0", "end-1c"),
                        "value = 1\n    " + completed,
                    )
                    self.assertEqual(app.text.index("insert"), f"2.{4 + len(completed)}")
                    self.assertIsNone(app._completion_popup)
                finally:
                    self._close(app)

            with self.subTest(language=language, key="Tab"):
                app = None
                try:
                    app = self._app()
                    app._load_text("value = 1\n    " + typed, name, None)
                    app.text.mark_set("insert", "2.end")
                    app._show_completions(True)
                    self.assertEqual(app._insert_tab(), "break")
                    self.assertEqual(
                        app.text.get("1.0", "end-1c"),
                        "value = 1\n    " + completed,
                    )
                finally:
                    self._close(app)

    def test_completion_in_middle_of_line_preserves_spaces_and_suffix(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("value = 1\n    pri + 1\n## 注释之后\n", "reported.x", None)
            app.text.mark_set("insert", "2.7")
            app._show_completions(True)
            self.assertEqual(app._completion_values, ("printif",))
            app._accept_completion()
            self.assertEqual(
                app.text.get("1.0", "end-1c"),
                "value = 1\n    printif + 1\n## 注释之后\n",
            )
            self.assertEqual(app.text.index("insert"), "2.11")
            # ASCII prefix after non-ASCII text must not drift either.
            app.text.mark_set("insert", "2.7")
            app._load_text("## 中文说明\n    值 = 1\n    pri\n", "unicode.x", None)
            app.text.mark_set("insert", "3.end")
            app._show_completions(True)
            app._accept_completion()
            self.assertEqual(
                app.text.get("1.0", "end-1c"),
                "## 中文说明\n    值 = 1\n    printif\n",
            )
        finally:
            self._close(app)


if __name__ == "__main__":
    unittest.main()
