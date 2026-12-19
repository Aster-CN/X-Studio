"""Behavioural tests for the X Studio workbench and every built-in sample."""
from __future__ import annotations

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
        for sample in xg.SAMPLES:
            self.assertTrue(sample.code.startswith("#x headed\n"), sample.key)
            disk = ROOT / "examples" / f"x_v010_{sample.key}.x"
            self.assertTrue(disk.is_file(), disk)
            self.assertEqual(disk.read_bytes().decode("utf-8-sig"), sample.code)

    def test_hello_sample_runs_as_a_real_console_pe(self) -> None:
        run = self._run("hello")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(
            run.stdout.decode("utf-8"),
            "你好，Aster！  X v0.1.0 已就绪。\n1 + 2 + 3 + 4 = 10\n",
        )
        self.assertEqual(run.stderr, b"")

    def test_flow_sample_is_the_default_and_outputs_expected_values(self) -> None:
        self.assertEqual(xg.SAMPLES[1].key, "flow")
        run = self._run("flow")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(
            run.stdout.decode("utf-8"),
            "X v0.1.0 · even=6, odd=4\nadd=11\nprecedence=7\n",
        )
        self.assertEqual(run.stderr, b"")

    def test_sum_sample_uses_old_bounded_dif_form(self) -> None:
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
            self.assertIn("有头模式", app.mode_label.cget("text"))
            self.assertIn("#x headed", app.mode_label.cget("text"))
            parsed = Compiler().frontend(xg.NEW_SOURCE_TEMPLATE, "untitled.x")
            self.assertEqual(parsed.format, "xcf-ir/0.2")
            self.assertIn("IRPrint", {type(stmt).__name__ for stmt in parsed.statements})
            if os.name == "nt":
                self.assertTrue(app._app_identity_applied)
        finally:
            if app is not None:
                app.destroy()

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
            self.assertTrue(xg.NEW_SOURCE_TEMPLATE.startswith("#x headed\n"))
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
            shutil.rmtree(tmp, ignore_errors=True)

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
            deadline = time.time() + 5
            while app._busy and time.time() < deadline:
                app.update()
                time.sleep(0.02)
            self.assertFalse(app._busy)
            text = app.output.get("1.0", "end")
            self.assertIn("xcf-ir/0.2", text)
            self.assertIn('"format": "xcf-ir/0.2"', text)
            self.assertIn("IR 就绪", app.status_badge.cget("text"))

            xg.BUILD_DIR = tmp
            app._action_run()
            deadline = time.time() + 30
            while app._busy and time.time() < deadline:
                app.update()
                time.sleep(0.025)
            self.assertFalse(app._busy, "GUI workflow did not return to idle")
            text = app.output.get("1.0", "end")
            self.assertIn("进程退出码 0", text)
            self.assertIn("X v0.1.0 · even=6, odd=4", text)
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
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
