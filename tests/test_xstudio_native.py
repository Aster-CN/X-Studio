"""Real Win32 smoke tests for the native-preview Studio seed.

The GUI is built from C only to bootstrap this experiment.  The launched GUI
is given a system-only PATH and uses the already-built native xseed compiler;
it then emits and runs a native PE without CPython, Tk, GCC or a linker in the
application's compile/run path.  This is a bounded preview, not full Studio.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import unittest
import uuid

from xlang.multilang import DEFAULT_GCC


ROOT = Path(__file__).resolve().parents[1]
GCC = Path(DEFAULT_GCC) if Path(DEFAULT_GCC).is_file() else None
if GCC is None:
    found = shutil.which("gcc")
    GCC = Path(found) if found else None
WINDRES = GCC.parent / "windres.exe" if GCC is not None else None
OBJDUMP = GCC.parent / "objdump.exe" if GCC is not None else None

user32 = ctypes.windll.user32
WM_SETTEXT = 0x000C
WM_GETTEXT = 0x000D
WM_GETTEXTLENGTH = 0x000E
WM_CLOSE = 0x0010
WM_COMMAND = 0x0111
EM_SETSEL = 0x00B1
EM_REPLACESEL = 0x00C2
ID_RUN = 101
ID_SAVE = 103
ID_SOURCE = 106
ID_OUTPUT = 107

SendMessageW = user32.SendMessageW
SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
SendMessageW.restype = ctypes.c_ssize_t
PostMessageW = user32.PostMessageW
PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
PostMessageW.restype = wintypes.BOOL
GetWindowTextW = user32.GetWindowTextW
GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
GetWindowTextW.restype = ctypes.c_int
GetDlgItem = user32.GetDlgItem
GetDlgItem.argtypes = [wintypes.HWND, ctypes.c_int]
GetDlgItem.restype = wintypes.HWND


def get_text(hwnd: int) -> str:
    length = int(SendMessageW(hwnd, WM_GETTEXTLENGTH, 0, 0))
    buf = ctypes.create_unicode_buffer(length + 1)
    SendMessageW(hwnd, WM_GETTEXT, length + 1, ctypes.addressof(buf))
    return buf.value


def set_text(hwnd: int, text: str) -> None:
    # A real user edit emits EN_CHANGE.  Windows deliberately does not emit
    # EN_CHANGE for ES_MULTILINE WM_SETTEXT, so drive the edit control through
    # select-all + EM_REPLACESEL (with undo enabled) instead.
    buf = ctypes.create_unicode_buffer(text)
    SendMessageW(hwnd, EM_SETSEL, 0, -1)
    SendMessageW(hwnd, EM_REPLACESEL, 1, ctypes.addressof(buf))


def window_title(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(512)
    GetWindowTextW(hwnd, buf, 512)
    return buf.value


@unittest.skipUnless(
    sys.platform == "win32" and GCC is not None and WINDRES is not None
    and WINDRES.is_file() and OBJDUMP is not None and OBJDUMP.is_file(),
    "native preview GUI needs Win64, GCC resource compiler and objdump",
)
class XStudioNativePreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-studio-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.cache = cls.tmp / "cache"
        cls.cache.mkdir()
        env = os.environ.copy()
        env["PATH"] = str(GCC.parent) + os.pathsep + env.get("PATH", "")
        cls.seed = cls.tmp / "xseed.exe"
        cls.gui = cls.tmp / "xstudio_native.exe"
        res = cls.tmp / "xstudio_native_res.o"
        for title, cmd in (
            ("xseed C build", [
                str(GCC), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                str(ROOT / "seed" / "xseed.c"), "-o", str(cls.seed),
            ]),
            ("Studio native resource build", [
                str(WINDRES), "-I", str(ROOT), "-O", "coff",
                str(ROOT / "seed" / "xstudio_native.rc"), "-o", str(res),
            ]),
            ("Studio native GUI build", [
                str(GCC), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                "-municode", "-mwindows", "-o", str(cls.gui), str(res),
                str(ROOT / "seed" / "xstudio_native.c"),
                "-lcomdlg32", "-lshell32", "-luser32", "-lgdi32", "-lkernel32",
            ]),
        ):
            built = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", env=env, timeout=90)
            if built.returncode != 0:
                raise AssertionError(title + " failed:\n" + built.stdout + built.stderr)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def launch(self, source: Path, *, auto_run: bool = False) -> tuple[subprocess.Popen, int, Path, Path]:
        suffix = uuid.uuid4().hex[:8]
        out = self.tmp / f"out-{suffix}.exe"
        report = self.tmp / f"report-{suffix}.txt"
        env = {
            "PATH": str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"),
            "SystemRoot": os.environ.get("SystemRoot", r"C:\Windows"),
            "XSTUDIO_NATIVE_TMP": str(self.cache),
        }
        args = [str(self.gui), "--open", str(source), "--output", str(out),
                "--report", str(report)]
        if auto_run:
            args.append("--auto-run")
        proc = subprocess.Popen(args, cwd=str(self.tmp), env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        hwnd = 0
        deadline = time.monotonic() + 12
        EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                self.fail(f"native Studio exited early: {proc.returncode}")
            found: list[int] = []

            def callback(h, _):
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
                if pid.value == proc.pid and user32.IsWindowVisible(h) and "X Studio" in window_title(h):
                    found.append(int(h))
                return True

            cb = EnumProc(callback)
            user32.EnumWindows(cb, 0)
            if found:
                hwnd = found[0]
                break
            time.sleep(0.05)
        if not hwnd:
            proc.kill()
            proc.wait()
            self.fail("native Studio window was not found")
        return proc, hwnd, out, report

    def wait_report(self, path: Path, *, until: str = "运行成功", timeout: float = 20) -> str:
        deadline = time.monotonic() + timeout
        last = ""
        while time.monotonic() < deadline:
            if path.is_file():
                try:
                    last = path.read_text(encoding="utf-8")
                except (OSError, UnicodeError):
                    last = ""
                if until in last:
                    return last
            time.sleep(0.05)
        self.fail(f"timed out waiting for native report containing {until!r}; got {last!r}")

    def close(self, proc: subprocess.Popen, hwnd: int) -> int:
        if proc.poll() is None:
            PostMessageW(hwnd, WM_CLOSE, 0, 0)
            try:
                return proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
                self.fail("native Studio did not close cleanly")
        return proc.returncode

    def test_executable_uses_only_system_gui_dlls_not_python_or_tk(self) -> None:
        listing = subprocess.run([str(OBJDUMP), "-p", str(self.gui)], capture_output=True,
                                 text=True, encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(listing.returncode, 0, listing.stderr)
        imports = re.findall(r"DLL Name:\s*([^\s]+)", listing.stdout, re.I)
        self.assertTrue(imports, listing.stdout)
        lowered = [x.lower() for x in imports]
        self.assertIn("kernel32.dll", lowered)
        self.assertIn("user32.dll", lowered)
        self.assertIn("gdi32.dll", lowered)
        for name in lowered:
            self.assertNotIn("python", name)
            self.assertNotIn("tcl", name)
            self.assertNotIn("tk", name)
        # The C bootstrap seed uses the OS UCRT/UCRT API-set façade.  That is
        # the build-time C seed boundary; it does not embed CPython or Tk.
        for name in lowered:
            self.assertTrue(
                name in {"kernel32.dll", "user32.dll", "gdi32.dll", "comdlg32.dll", "shell32.dll"}
                or name.startswith("api-ms-win-crt-") or name == "ucrtbase.dll",
                name,
            )

    def test_native_gui_compiles_and_runs_x_with_isolated_system_path(self) -> None:
        source = self.tmp / "flow.x"
        shutil.copyfile(ROOT / "examples" / "xseed-flow.x", source)
        proc, hwnd, out, report = self.launch(source, auto_run=True)
        try:
            text = self.wait_report(report)
            self.assertIn("编译成功 · 自有原生 xseed x64 → Windows PE", text)
            self.assertIn("编译链未调用 Python、GCC、汇编器或链接器；生成物只导 KERNEL32。", text)
            self.assertIn("运行成功 · 进程退出码 0", text)
            self.assertTrue(text.endswith("6\n9\neven-sum-ok\nodd-small\n"), repr(text))
            self.assertTrue(out.is_file())
            blob = out.read_bytes()
            self.assertEqual(blob[:2], b"MZ")
            lower = blob.lower()
            self.assertIn(b"kernel32.dll", lower)
            for forbidden in (b"python", b"tcl", b"msvcrt", b"libgcc"):
                self.assertNotIn(forbidden, lower)
            controls = get_text(int(GetDlgItem(hwnd, ID_OUTPUT)))
            self.assertIn("运行成功", controls)
            self.assertGreater(int(GetDlgItem(hwnd, ID_SOURCE)), 0)
            self.assertIn("flow.x", window_title(hwnd))
        finally:
            self.assertEqual(self.close(proc, hwnd), 0)

    def test_edit_save_and_run_uses_current_buffer_not_stale_file(self) -> None:
        source = self.tmp / "edit.x"
        source.write_bytes(b"a = 1\nprintif(a)\n")
        proc, hwnd, out, report = self.launch(source)
        try:
            source_hwnd = int(GetDlgItem(hwnd, ID_SOURCE))
            output_hwnd = int(GetDlgItem(hwnd, ID_OUTPUT))
            self.assertGreater(source_hwnd, 0)
            self.assertEqual(get_text(source_hwnd), "a = 1\r\nprintif(a)\r\n")
            self.assertIn("已打开", get_text(output_hwnd))
            edited = (
                "x = 7\r\ny = 8\r\nwhile y > 0:\r\n    x = x + 2\r\n"
                "    y = y - 2\r\nprintif(x)\r\n"
            )
            set_text(source_hwnd, edited)
            self.assertTrue(window_title(hwnd).startswith("● "),
                            f"title={window_title(hwnd)!r} buffer={get_text(source_hwnd)!r}")
            SendMessageW(hwnd, WM_COMMAND, ID_SAVE, 0)
            self.assertEqual(source.read_bytes().decode("utf-8"), edited)
            self.assertFalse(window_title(hwnd).startswith("● "))
            PostMessageW(hwnd, WM_COMMAND, ID_RUN, 0)
            text = self.wait_report(report)
            self.assertIn("运行成功 · 进程退出码 0", text)
            self.assertTrue(text.endswith("\r\n15\r\n") or text.endswith("\n15\n"), repr(text))
            self.assertTrue(out.is_file())
        finally:
            self.assertEqual(self.close(proc, hwnd), 0)

    def test_unsupported_source_is_reported_as_native_failure_without_fallback(self) -> None:
        source = self.tmp / "reject.x"
        source.write_text("x = 1.5\nprintif(x)\n", encoding="utf-8", newline="\n")
        proc, hwnd, out, report = self.launch(source, auto_run=True)
        try:
            text = self.wait_report(report, until="编译失败")
            self.assertIn("编译失败 · xseed 退出码", text)
            self.assertNotIn("运行成功", text)
            self.assertFalse(out.exists())
            self.assertNotIn("GCC generated", text)
        finally:
            self.assertEqual(self.close(proc, hwnd), 0)


if __name__ == "__main__":
    unittest.main()
