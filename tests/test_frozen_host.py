"""Regression checks for X Studio's bundled-Python subprocess entry."""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest import mock
import uuid

from xlang import M_COMPATIBILITY_GENERATION
from xlang import multilang
from xlang.frozen_host import HOST_FLAG, _prepare_imports, python_argv, run_host

ROOT = Path(__file__).resolve().parents[1]


class FrozenHostTests(unittest.TestCase):
    def test_beta_compatibility_generation_is_still_long_term_beta(self) -> None:
        self.assertEqual(M_COMPATIBILITY_GENERATION, "M-0.1.1")
        self.assertEqual(multilang.badge(multilang.C), "● C11 · GCC 借用后端")
        self.assertEqual(multilang.badge(multilang.PYTHON), "● Python · CPython 借用运行时")

    def test_source_checkout_keeps_using_borrowed_python(self) -> None:
        argv = python_argv("-c", "print('ok')")
        self.assertTrue(Path(argv[0]).is_file())
        self.assertEqual(argv[1:5], ["-B", "-X", "utf8", "-c"])
        self.assertEqual(argv[5], "print('ok')")
        self.assertTrue(str(multilang._python()).lower().endswith("python.exe"))

    def test_frozen_argv_and_python_probe_use_the_bundle_entry(self) -> None:
        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "_MEIPASS", str(ROOT), create=True):
            argv = python_argv("-c", "print('ok')")
            self.assertEqual(argv, [sys.executable, HOST_FLAG, "-c", "print('ok')"])
            self.assertEqual(multilang._python(), Path(sys.executable))

    def test_worker_c_mode_stdout_and_exit_code(self) -> None:
        cap = io.StringIO()
        with mock.patch.object(sys, "argv", ["XStudio.exe"]), \
                contextlib.redirect_stdout(cap):
            code = run_host(["-c", "print('宿主输出'); raise SystemExit(7)"])
        self.assertEqual(code, 7)
        self.assertIn("宿主输出", cap.getvalue())

    def test_worker_runs_a_python_script_file(self) -> None:
        temp = ROOT / ".testtmp" / str(uuid.uuid4())
        temp.mkdir(parents=True)
        script = temp / "hello.py"
        script.write_text("import sys\nprint('file-host-ok')\nprint(len(sys.argv))\n",
                          encoding="utf-8")
        cap = io.StringIO()
        with mock.patch.object(sys, "argv", ["XStudio.exe"]), \
                contextlib.redirect_stdout(cap):
            code = run_host([str(script)])
        self.assertEqual(code, 0)
        self.assertEqual(cap.getvalue().splitlines(), ["file-host-ok", "1"])

    def test_worker_compiles_python_bytecode_and_reports_failure(self) -> None:
        temp = ROOT / ".testtmp" / str(uuid.uuid4())
        temp.mkdir(parents=True)
        script = temp / "compile_me.py"
        script.write_text("value = 6 * 7\n", encoding="utf-8")
        with mock.patch.object(sys, "argv", ["XStudio.exe"]):
            code = run_host(["-m", "py_compile", str(script)])
        self.assertEqual(code, 0)
        self.assertTrue((temp / "__pycache__" /
                         f"compile_me.cpython-{sys.version_info.major}{sys.version_info.minor}.pyc").is_file())
        err = io.StringIO()
        with mock.patch.object(sys, "argv", ["XStudio.exe"]), \
                contextlib.redirect_stderr(err):
            code = run_host(["-c", "raise ValueError('broken')"])
        self.assertEqual(code, 1)
        self.assertIn("ValueError: broken", err.getvalue())

    def test_source_launcher_dispatches_the_self_host_flag(self) -> None:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        completed = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(ROOT / "XStudio.pyw"),
             HOST_FLAG, "-c", "print('entry-host-ok')"],
            cwd=str(ROOT), env=env, capture_output=True, timeout=15,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", "replace"))
        self.assertIn(b"entry-host-ok", completed.stdout)

    def test_bundled_stdlib_is_behind_user_code_and_before_frozen_imports(self) -> None:
        temp = ROOT / ".testtmp" / uuid.uuid4().hex
        library = temp / "pylib"
        library.mkdir(parents=True)
        original = ["<frozen-import>", "<site-packages>"]
        with mock.patch.object(sys, "_MEIPASS", str(temp), create=True), \
                mock.patch.object(sys, "path", list(original)):
            _prepare_imports(str(temp / "user"))
            self.assertEqual(sys.path[0], str(temp / "user"))
            self.assertEqual(sys.path[1], str(library))
            self.assertEqual(sys.path[2:], original)

    def test_archive_is_a_fallback_when_no_stdlib_directory_exists(self) -> None:
        temp = ROOT / ".testtmp" / uuid.uuid4().hex
        temp.mkdir(parents=True)
        archive = temp / "python314.zip"
        archive.write_bytes(b"PK\x05\x06" + b"\0" * 18)
        original = ["<frozen-import>"]
        with mock.patch.object(sys, "_MEIPASS", str(temp), create=True), \
                mock.patch.object(sys, "path", list(original)):
            _prepare_imports("")
            self.assertEqual(sys.path, ["", str(archive), *original])

    def test_already_imported_frozen_package_sees_complete_stdlib(self) -> None:
        temp = ROOT / ".testtmp" / uuid.uuid4().hex
        (temp / "pylib" / "sample_frozen_pkg").mkdir(parents=True)
        package = types.ModuleType("sample_frozen_pkg")
        package.__path__ = ["<frozen-archive>"]
        with mock.patch.object(sys, "_MEIPASS", str(temp), create=True), \
                mock.patch.object(sys, "path", []), \
                mock.patch.dict(sys.modules, {"sample_frozen_pkg": package}):
            _prepare_imports("")
            self.assertEqual(package.__path__, [
                "<frozen-archive>", str(temp / "pylib" / "sample_frozen_pkg")
            ])


if __name__ == "__main__":
    unittest.main()
