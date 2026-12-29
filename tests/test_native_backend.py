"""Regression tests for the own native x86-64 backend and X Studio route."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import unittest
from unittest import mock
import uuid

from xlang.__main__ import main as cli_main
from xlang.backends.native import NativeBackend, NativeUnsupported
from xlang.driver import Compiler, compile_file
from xlang.ir import IRBinary, IRFloatConst, IRModule, IRPrint, XType


ROOT = Path(__file__).resolve().parents[1]


class NativeBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-backend-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.backend = NativeBackend()
        cls.compiler = Compiler(cls.backend)

    @classmethod
    def tearDownClass(cls) -> None:
        import shutil
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, name: str, source: str) -> Path:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        self.compiler.build_ir(compile_file(str(path)), exe)
        return exe

    def run_exe(self, exe: Path, timeout: float = 15) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([str(exe)], capture_output=True, timeout=timeout)

    def test_compiler_without_backend_uses_native_default(self) -> None:
        compiler = Compiler()
        self.assertIsInstance(compiler.backend, NativeBackend)
        exe = self.tmp / "default-compiler.exe"
        compiler.build_text('printif("native-default")\n', "default-compiler.x", exe)
        result = self.run_exe(exe)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(result.stdout, b"native-default\n")

    def test_console_control_flow_recursion_and_strings(self) -> None:
        exe = self.build(
            "core",
            'dummy = 0\n'  # force a global slot; checked arithmetic remains independent
            'greeting = "X native"\n'
            'sum = 0\n'
            'i = 0\n'
            'while i < 6:\n'
            '    sum = sum + i\n'
            '    i = i + 1\n'
            'if sum == 15:\n'
            '    printif(greeting + ":" + str(sum))\n'
            'else:\n'
            '    printif("wrong")\n'
            'dif fib(n: int) -> int:\n'
            '    if n <= 1:\n'
            '        ruturn n\n'
            '    ruturn fib(n - 1) + fib(n - 2)\n'
            'printif("fib=" + str(fib(10)))\n'
            'printif(str(-4294967296 / 3))\n'
        )
        result = self.run_exe(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "X native:15\nfib=55\n-1431655765\n",
        )

    def test_cyclic_arithmetic_wraps_at_the_closed_boundary(self) -> None:
        exe = self.build(
            "cyclic-wrap",
            'printif("before")\n'
            'x = 4294967296\n'
            'printif(x)\n'
            'x = x + 1\n'
            'printif(x)\n'
            'printif("continued")\n',
        )
        result = self.run_exe(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout, b"before\n4294967296\n-4294967296\ncontinued\n"
        )

    def test_pe_headers_and_gui_subsystem_with_uibox(self) -> None:
        console = self.build("console", 'printif("ok")\n')
        gui = self.build("window", 'uibox("Native X", "message from X")\n')
        for path, expected in ((console, 3), (gui, 2)):
            data = path.read_bytes()
            self.assertEqual(data[:2], b"MZ")
            pe = struct.unpack_from("<I", data, 0x3C)[0]
            self.assertEqual(data[pe:pe + 4], b"PE\0\0")
            off = pe + 24
            self.assertEqual(struct.unpack_from("<H", data, off)[0], 0x20B)
            self.assertEqual(struct.unpack_from("<H", data, off + 68)[0], expected)
        # This is a PE subsystem check; the desktop dialog was separately
        # exercised with a real window and WM_CLOSE in the evidence run.

    def test_native_build_never_launches_host_compiler_or_interpreter(self) -> None:
        source = self.tmp / "no-host-calls.x"
        source.write_text('printif(str(1 + 2))\n', encoding="utf-8")
        target = self.tmp / "no-host-calls.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            self.compiler.build_ir(compile_file(str(source)), target)
        self.assertTrue(target.exists())
        result = self.run_exe(target)
        self.assertEqual((result.returncode, result.stdout), (0, b"3\n"))

    def test_unsupported_ir_is_explicit_and_never_silently_host_compiled(self) -> None:
        target = self.tmp / "unsupported.exe"
        # float/floats/double now have native support.  Their front end still
        # forbids a non-integer remainder, so exercise the backend refusal
        # contract with a hand-built typed IR node that has no native lowering.
        module = IRModule(
            source="<unsupported-native-ir>",
            symbols=(),
            functions=(),
            statements=(
                IRPrint(IRBinary(
                    "%",
                    IRFloatConst(5.5, XType.DOUBLE),
                    IRFloatConst(2.0, XType.DOUBLE),
                    XType.DOUBLE,
                )),
            ),
        )
        with self.assertRaises(NativeUnsupported) as caught:
            self.compiler.build_ir(module, target)
        self.assertEqual(caught.exception.code, "XNAT9001")
        self.assertIn("暂不支持", str(caught.exception))
        self.assertFalse(target.exists())

    @unittest.skipUnless(os.name == "nt", "Win32 uibox desktop smoke")
    def test_real_uibox_window_closes_with_zero_exit(self) -> None:
        from PIL import ImageGrab  # existing build-time dependency only
        exe = self.build(
            "native-uibox-smoke",
            'uibox("X native uibox smoke", "native message")\n',
        )
        process = subprocess.Popen([str(exe)])
        user32 = ctypes.windll.user32
        proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        found: list[int] = []

        def callback(hwnd, _):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == process.pid and user32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, buf, 256)
                if buf.value == "X native uibox smoke":
                    found.append(int(hwnd))
            return True

        cb = proc_type(callback)
        try:
            deadline = time.time() + 8
            while time.time() < deadline and not found:
                user32.EnumWindows(cb, 0)
                if not found:
                    time.sleep(0.05)
            self.assertTrue(found, "native MessageBoxW window not found")
            user32.PostMessageW(found[0], 0x0010, 0, 0)  # WM_CLOSE
            self.assertEqual(process.wait(timeout=8), 0)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)

    def test_cli_info_reports_native_default_and_cli_build_runs_without_gpp(self) -> None:
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli_main(["info"]), 0)
        text = buf.getvalue()
        self.assertIn("backend: native-x64", text)
        self.assertIn("planned exit", text)
        source = self.tmp / "cli.x"
        source.write_text('printif("via cli")\n', encoding="utf-8")
        target = self.tmp / "cli.exe"
        env = os.environ.copy()
        env["X_GXX"] = str(self.tmp / "no-gxx.exe")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli_main(["build", str(source), "-o", str(target)]), 0)
        self.assertIn("backend=native-x64", out.getvalue())
        result = self.run_exe(target)
        self.assertEqual((result.returncode, result.stdout), (0, b"via cli\n"))
        # Explicit borrowed backend remains opt-in for diagnostics.
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli_main(["info", "--backend", "cpp"]), 0)
        self.assertIn("backend: cpp", out.getvalue())


if __name__ == "__main__":
    unittest.main()
