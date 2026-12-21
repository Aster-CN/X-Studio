"""Borrowed C/Python dependency checks: report missing tools, keep editing."""
from __future__ import annotations

import contextlib
import gc
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import xlang.gui as xg  # noqa: E402
from xlang import multilang as ml  # noqa: E402
from xlang.__main__ import main as cli_main  # noqa: E402


class HostDependencyProbeTests(unittest.TestCase):
    def test_live_report_covers_both_borrowed_languages(self) -> None:
        report = {item.language: item for item in ml.host_dependencies()}
        self.assertEqual(set(report), {ml.C, ml.PYTHON})
        for language, dependency in report.items():
            with self.subTest(language=language):
                self.assertEqual(dependency.language, language)
                self.assertIn(dependency.tool, {"GCC", "CPython"})
                if dependency.available:
                    self.assertTrue(Path(dependency.executable).is_file())
                    self.assertTrue(dependency.version)
                    self.assertFalse(dependency.detail)
                else:
                    self.assertTrue(dependency.detail)

    def test_missing_gcc_is_reported_and_never_writes_a_temp_source(self) -> None:
        root = ROOT / ".testtmp" / ("missing-gcc-" + __import__("uuid").uuid4().hex[:10])
        root.mkdir(parents=True, exist_ok=True)
        try:
            absent = str(root / "no-such-gcc.exe")
            build = root / "build"
            with mock.patch.dict("os.environ", {"XSTUDIO_GCC": absent}):
                dependency = ml.check_host_dependency(ml.C)
                self.assertFalse(dependency.available)
                self.assertEqual(dependency.tool, "GCC")
                self.assertIn("XSTUDIO_GCC", dependency.detail)
                with self.assertRaises(ml.HostToolError):
                    ml.run_host_action(ml.C, "run", ml.C_SOURCE_TEMPLATE, "hello.c", str(root), build)
            self.assertFalse(build.exists())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_missing_python_is_reported_and_run_is_refused(self) -> None:
        root = ROOT / ".testtmp" / ("missing-python-" + __import__("uuid").uuid4().hex[:10])
        root.mkdir(parents=True, exist_ok=True)
        try:
            build = root / "build"
            with mock.patch.object(ml, "_python", side_effect=ml.HostToolError("未找到 CPython 解释器；仅能编辑 Python 源代码")):
                dependency = ml.check_host_dependency(ml.PYTHON)
                self.assertFalse(dependency.available)
                self.assertEqual(dependency.tool, "CPython")
                self.assertIn("仅能编辑", dependency.detail)
                with self.assertRaises(ml.HostToolError):
                    ml.run_host_action(ml.PYTHON, "run", "print(1)\n", "hello.py", str(root), build)
            self.assertFalse(build.exists())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_non_cpython_or_old_python_is_incompatible_but_not_silently_used(self) -> None:
        for label, stdout in (
            ("PyPy", b"PyPy\n3.11.0\n3 11\n"),
            ("old", b"CPython\n3.9.7\n3 9\n"),
        ):
            with self.subTest(label=label), mock.patch.object(ml, "_python", return_value=Path(sys.executable)), \
                    mock.patch.object(ml.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout, b"")):
                dependency = ml.check_host_dependency(ml.PYTHON)
                self.assertFalse(dependency.available)
                self.assertIn("仅可", dependency.detail)
                self.assertTrue("CPython" in dependency.detail or "不是 CPython" in dependency.detail)

    def test_doctor_reports_ready_or_missing_and_exit_code_matches(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli_main(["doctor", "--json"])
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["borrowed"])
        self.assertEqual([item["language"] for item in payload["tools"]], ["C", "Python"])
        self.assertEqual(code, 0 if payload["ok"] else 3)

        out = io.StringIO()
        missing = [ml.HostDependency(ml.C, "GCC", False, detail="模拟缺失")]
        with mock.patch("xlang.__main__.host_dependencies", return_value=tuple(missing)), \
                contextlib.redirect_stdout(out):
            code = cli_main(["doctor"])
        self.assertEqual(code, 3)
        self.assertIn("[MISSING]", out.getvalue())
        self.assertIn("仍可编辑源文件", out.getvalue())


class MissingDependencyStudioTests(unittest.TestCase):
    def test_missing_gcc_allows_editing_but_refuses_run_without_busy_or_source_loss(self) -> None:
        real_probe = ml.check_host_dependency

        def probe(language: str) -> ml.HostDependency:
            if language == ml.C:
                return ml.HostDependency(ml.C, "GCC", False, detail="模拟：本机没有兼容 GCC")
            return real_probe(ml.PYTHON)

        app = None
        old_build = xg.BUILD_DIR
        patcher = mock.patch.object(ml, "check_host_dependency", side_effect=probe)
        patcher.start()
        self.addCleanup(patcher.stop)
        try:
            try:
                app = xg.XStudio()
                app.withdraw()
            except Exception as exc:  # only Tk absence should skip
                if exc.__class__.__name__ == "TclError":
                    self.skipTest(f"Tk unavailable: {exc}")
                raise
            self.assertTrue(app._host_dependencies[ml.C].available is False)
            self.assertIn("C 兼容依赖 · ✕ GCC 不可用；仅可编写，不能调试或编译", app.output.get("1.0", "end"))
            self.assertIn("Python 兼容依赖 · ✓ CPython", app.output.get("1.0", "end"))
            app._action_new(ml.C)
            # The C template is now inside the native compatibility slice: it
            # must not be blocked or relabelled because borrowed GCC is absent.
            self.assertIn("C11 兼容首片", app.mode_label.cget("text"))
            self.assertIn("无 GCC 生成", app.mode_label.cget("text"))
            app._action_run()
            deadline = time.time() + 20
            while app._busy and time.time() < deadline:
                app.update()
                time.sleep(0.03)
            self.assertFalse(app._busy)
            native_output = app.output.get("1.0", "end")
            self.assertIn("C11 兼容首片编译成功", native_output)
            self.assertIn("Hello from C in X Studio!", native_output)
            self.assertIn("进程退出码 0", native_output)
            self.assertNotIn("宿主兼容依赖不可用", native_output)
            # Source outside the subset explicitly falls back to borrowed GCC;
            # when that is missing, preserve the edit and show "仅可编写".
            edit = "\n/* 本机无 GCC 时仍可继续编写 */\nint value = 42;\n"
            app.text.insert("end", edit)
            before = app.text.get("1.0", "end-1c")
            app._action_run()
            self.assertFalse(app._busy)
            self.assertEqual(app.text.get("1.0", "end-1c"), before)
            self.assertIn("仅可编写", app.mode_label.cget("text"))
            self.assertEqual(app.mode_label.cget("fg"), xg.ROSE)
            output = app.output.get("1.0", "end")
            self.assertIn("宿主兼容依赖不可用 · 当前仅可编写", output)
            self.assertIn("模拟：本机没有兼容 GCC", output)
            self.assertIn("不能调试或编译", output)
            self.assertIn("暂为借用宿主", output)
            self.assertIn("宿主依赖不可用", app.status_badge.cget("text"))
            self.assertIsNone(app._current_path)   # writing/save target choice is unchanged
        finally:
            xg.BUILD_DIR = old_build
            if app is not None:
                app.destroy()
            app = None
            gc.collect()


if __name__ == "__main__":
    unittest.main()
