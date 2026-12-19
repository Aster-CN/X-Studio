"""Behavioural tests for the X Studio workbench and every built-in sample."""
from __future__ import annotations

import gc
import os
import shutil
import subprocess
import time
import tkinter as tk
import unittest
import uuid
from pathlib import Path
from unittest import mock

from xlang import gui as xg
from xlang.driver import Compiler
from xlang.modes import inspect_source

ROOT = xg.ROOT


class StudioSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("xstudio-" + uuid.uuid4().hex[:10])
        cls.tmp.mkdir(parents=True, exist_ok=True)
        cls.built: dict[str, object] = {}
        cls.compiler = Compiler()
        for sample in xg.SAMPLES:
            cls.built[sample.key] = cls.compiler.build_text(
                sample.code,
                f"sample-{sample.file_name}",
                cls.tmp / f"{sample.key}.exe",
            )

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _run(self, key: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [str(self.built[key].output)],
            cwd=str(ROOT),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=12,
        )

    def test_editor_samples_match_the_examples_directory(self) -> None:
        modes = {}
        for sample in xg.SAMPLES:
            info = inspect_source(sample.code)
            modes[sample.key] = info.name
            self.assertNotIn("#x headed", sample.code, sample.key)
            disk = ROOT / "examples" / f"x_v010_{sample.key}.x"
            self.assertTrue(disk.is_file(), disk)
            self.assertEqual(disk.read_bytes().decode("utf-8-sig"), sample.code)
        self.assertEqual(modes, {
            "hello": "headed", "flow": "headed", "sum": "headless",
            "window": "headed", "overflow": "headless",
        })

    def test_samples_cover_both_header_spellings_and_headless_source(self) -> None:
        hello = next(sample for sample in xg.SAMPLES if sample.key == "hello")
        flow = next(sample for sample in xg.SAMPLES if sample.key == "flow")
        sum_sample = next(sample for sample in xg.SAMPLES if sample.key == "sum")
        self.assertTrue(hello.code.startswith("#include<>\n"))
        self.assertTrue(flow.code.startswith("#xiflook<>\n"))
        self.assertTrue(sum_sample.code.startswith("# 无头示例"))
        self.assertEqual(Compiler().frontend(sum_sample.code).mode, "headless")

    def test_hello_sample_runs_as_a_real_console_pe(self) -> None:
        run = self._run("hello")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(
            run.stdout.decode("utf-8"),
            "你好，Aster！  X v0.1.1 已就绪。\n1 + 2 + 3 + 4 = 10\n",
        )
        self.assertEqual(run.stderr, b"")

    def test_flow_sample_is_the_default_and_outputs_expected_values(self) -> None:
        self.assertEqual(xg.SAMPLES[1].key, "flow")
        run = self._run("flow")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(
            run.stdout.decode("utf-8"),
            "X v0.1.1 · even=6, odd=4\nadd=11\nprecedence=7\n",
        )
        self.assertEqual(run.stderr, b"")

    def test_sum_sample_is_headless_and_uses_current_dif_sum_body(self) -> None:
        module = Compiler().frontend(xg.SAMPLE_BY_KEY["sum"].code)
        self.assertEqual(module.mode, "headless")
        run = self._run("sum")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(
            run.stdout.decode("utf-8"),
            "sum(1, 2, 3, 4) = 10\nsum(-16, 16, 16) = 16\n",
        )

    def test_overflow_sample_shows_the_formal_runtime_diagnostic(self) -> None:
        run = self._run("overflow")
        self.assertEqual(run.returncode, 4)
        self.assertEqual(run.stdout, b"before overflow: 14\n")
        self.assertEqual(
            run.stderr.decode("utf-8"),
            "runtime error XRT01: int overflow in + (14 + 3 = 17); use loint\n",
        )

    def test_window_sample_builds_as_native_gui_subsystem(self) -> None:
        result = self.built["window"]
        self.assertTrue(result.uses_gui)
        self.assertGreater(result.bytes, 100_000)
        pe = result.output.read_bytes()
        pe_offset = int.from_bytes(pe[0x3C:0x40], "little")
        optional_header = pe_offset + 24
        magic = int.from_bytes(pe[optional_header:optional_header + 2], "little")
        self.assertEqual(magic, 0x20B)  # PE32+
        subsystem = int.from_bytes(pe[optional_header + 68:optional_header + 70], "little")
        self.assertEqual(subsystem, 2)  # IMAGE_SUBSYSTEM_WINDOWS_GUI


class StudioTkTests(unittest.TestCase):
    def test_new_button_and_shortcut_are_exposed(self) -> None:
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk display unavailable: {exc}")
            self.assertEqual(app.btn_new.cget("text"), "新建")
            self.assertTrue(app.bind_all("<Control-n>"))
            deadline = time.time() + 0.8
            while time.time() < deadline and not app._active_sample:
                app.update()
                time.sleep(0.03)
            self.assertIn("有头", app.mode_label.cget("text"))
            self.assertIn("#xiflook<>", app.mode_label.cget("text"))
            parsed = Compiler().frontend(xg.NEW_SOURCE_TEMPLATE, "untitled.x")
            self.assertEqual(parsed.format, "xcf-ir/0.2")
            self.assertEqual(parsed.mode, "headed")
            self.assertIn("IRPrint", {type(stmt).__name__ for stmt in parsed.statements})
            if os.name == "nt":
                self.assertTrue(app._app_identity_applied)
        finally:
            if app is not None:
                app.destroy()
            app = None
            # Tk widget trees contain small reference cycles. Collect them in
            # the main thread; collecting a destroyed Tcl interpreter later in
            # a compiler worker can crash (Tcl_AsyncDelete).
            gc.collect()

    def test_new_file_is_headed_and_can_be_saved_without_overwriting_sample(self) -> None:
        tmp = ROOT / ".testtmp" / ("xstudio-new-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=True)
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk display unavailable: {exc}")
            deadline = time.time() + 0.6
            while time.time() < deadline:
                app.update()
                time.sleep(0.03)
            self.assertEqual(app._active_sample, "flow")
            self.assertTrue(app._action_new())
            self.assertEqual(app.text.get("1.0", "end-1c"), xg.NEW_SOURCE_TEMPLATE)
            self.assertTrue(xg.NEW_SOURCE_TEMPLATE.startswith("#xiflook<>\n"))
            self.assertIsNone(app._active_sample)
            self.assertIsNone(app._current_path)
            self.assertFalse(app._dirty)
            self.assertEqual(app.file_title.cget("text"), "untitled.x")
            self.assertIn("新文件", app.dirty_label.cget("text"))
            self.assertIn("有头模式", app.output.get("1.0", "end"))

            target = tmp / "fresh.x"
            with mock.patch.object(xg.filedialog, "asksaveasfilename", return_value=str(target)):
                self.assertTrue(app._action_save_as())
            self.assertEqual(target.read_text(encoding="utf-8"), xg.NEW_SOURCE_TEMPLATE)
            self.assertEqual(app._current_path, target.resolve())
            self.assertIsNone(app._active_sample)
            self.assertIn("已保存", app.dirty_label.cget("text"))

            # Declining "save changes?" keeps the edited new file in memory.
            app.text.insert("end", 'printif("kept")\n')
            app.update()
            self.assertTrue(app._dirty)
            with mock.patch.object(xg.messagebox, "askyesnocancel", return_value=None) as ask:
                self.assertFalse(app._action_new())
                ask.assert_called_once()
            self.assertIn('printif("kept")', app.text.get("1.0", "end-1c"))
            self.assertEqual(app._current_path, target.resolve())
        finally:
            if app is not None:
                try:
                    app.destroy()
                except tk.TclError:
                    pass
            app = None
            gc.collect()
            shutil.rmtree(tmp, ignore_errors=True)

    def test_mode_badge_follows_c_x_headers_and_hides_for_headless(self) -> None:
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk display unavailable: {exc}")
            app._load_text("#include<>\nprintif(1)\n", "c.x", None)
            self.assertEqual(app._source_mode.name, "headed")
            self.assertIn("C 头", app.mode_label.cget("text"))
            self.assertIn("#include<>", app.mode_label.cget("text"))
            app._load_text("#xiflook<>\nprintif(1)\n", "x.x", None)
            self.assertEqual(app._source_mode.name, "headed")
            self.assertIn("X 头", app.mode_label.cget("text"))
            self.assertIn("#xiflook<>", app.mode_label.cget("text"))
            app._load_text("#include<>\n#xiflook<x>\nprintif(1)\n", "both.x", None)
            self.assertIn("C 头 + X 头", app.mode_label.cget("text"))
            app._load_text("printif(1)\n", "bare.x", None)
            self.assertEqual(app._source_mode.name, "headless")
            self.assertIn("无头", app.mode_label.cget("text"))
            self.assertEqual(app.mode_label.cget("fg"), xg.SKY)
            app._load_text("#x headed\nprintif(1)\n", "legacy.x", None)
            self.assertEqual(app._source_mode.name, "headless")
            self.assertIn("无头", app.mode_label.cget("text"))
            app._load_text("printif(2)\n", "edit.x", None)
            app.text.insert("1.0", "#xiflook<>\n")
            app.update()
            self.assertEqual(app._source_mode.name, "headed")
            self.assertIn("有头", app.mode_label.cget("text"))
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_valid_mode_headers_are_highlighted_above_comments(self) -> None:
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk display unavailable: {exc}")
            app._load_text(
                "#include<>\n"
                "# ordinary\n"
                "  #xiflook<raw # payload>\n"
                "#x headed\n"
                'printif("#xiflook<>")\n',
                "headers.x",
                None,
            )
            app._highlight_all()
            app.update()
            # Only the two valid directive tokens get the chip style.  The
            # leading indentation, trailing comments and legacy/string text do not.
            self.assertEqual(
                tuple(str(i) for i in app.text.tag_ranges("mode_header")),
                ("1.0", "1.10", "3.2", "3.25"),
            )
            self.assertIn("mode_header", app.text.tag_names("1.0"))
            self.assertEqual(app.text.tag_names("1.0")[-1], "mode_header")
            self.assertIn("mode_header", app.text.tag_names("3.2"))
            self.assertEqual(app.text.tag_names("3.2")[-1], "mode_header")
            for position in ("2.2", "4.2", "5.13"):
                self.assertNotIn("mode_header", app.text.tag_names(position))
            self.assertEqual(app.text.tag_cget("mode_header", "background"), xg.ACCENT)
            self.assertNotEqual(
                app.text.tag_cget("mode_header", "foreground"),
                app.text.tag_cget("comment", "foreground"),
            )
            self.assertNotEqual(
                app.text.tag_cget("mode_header", "font"),
                app.text.tag_cget("comment", "font"),
            )
            # Editing the file rehighlights with the same distinction.
            app.text.delete("1.0", "1.end")
            app.text.insert("1.0", "#xiflook<>\n")
            app._highlight_all()
            self.assertIn("mode_header", app.text.tag_names("1.0"))
        finally:
            if app is not None:
                app.destroy()
            app = None
            gc.collect()

    def test_window_edit_ir_and_console_run_workflow(self) -> None:
        old_build = xg.BUILD_DIR
        tmp = ROOT / ".testtmp" / ("xstudio-gui-" + uuid.uuid4().hex[:10])
        tmp.mkdir(parents=True, exist_ok=True)
        app = None
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except tk.TclError as exc:
                self.skipTest(f"Tk display unavailable: {exc}")
            # Let the scheduled start-up load the built-in sample.
            deadline = time.time() + 0.6
            while time.time() < deadline:
                app.update()
                time.sleep(0.03)
            self.assertIn("X Studio", app.title())
            self.assertIn("Beta", app.title())
            self.assertTrue(app._window_icon_applied)
            code = app.text.get("1.0", "end-1c")
            self.assertIn("dif add", code)
            self.assertEqual(app._active_sample, "flow")
            # Syntax tags become available after the idle highlight callback.
            app._highlight_all()
            self.assertIn("keyword", app.text.tag_names("4.0"))
            self.assertIn("string", app.text.tag_names("3.13"))
            # Editing marks the document dirty.
            app.text.insert("end", "# studio edit\n")
            app.update()
            self.assertTrue(app._dirty)
            self.assertIn("未保存", app.dirty_label.cget("text"))

            app._action_ir()
            # Under a cold/full-suite run the Tk poll may service this event
            # later than five seconds; wait longer for the real result.
            deadline = time.time() + 20
            while app._busy and time.time() < deadline:
                app.update()
                time.sleep(0.02)
            self.assertFalse(app._busy, "IR workflow did not return to idle")
            text = app.output.get("1.0", "end")
            self.assertIn("xcf-ir/0.2", text)
            self.assertIn('"format": "xcf-ir/0.2"', text)
            self.assertIn("IR 就绪", app.status_badge.cget("text"))

            xg.BUILD_DIR = tmp
            app._action_run()
            deadline = time.time() + 45
            while app._busy and time.time() < deadline:
                app.update()
                time.sleep(0.025)
            self.assertFalse(app._busy, "GUI workflow did not return to idle")
            text = app.output.get("1.0", "end")
            self.assertIn("进程退出码 0", text)
            self.assertIn("X v0.1.1 · even=6, odd=4", text)
            self.assertIn("add=11", text)
            self.assertIn("运行成功", app.status_badge.cget("text"))
            self.assertEqual(len(list(tmp.glob("*.exe"))), 1)
        finally:
            xg.BUILD_DIR = old_build
            if app is not None:
                try:
                    app.destroy()
                except tk.TclError:
                    pass
            app = None
            gc.collect()
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
