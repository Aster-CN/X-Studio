"""Regressions from the 2026-12-21 native/front-end/integration audit."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import gc
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import tkinter as tk
import unittest
import uuid
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xcf.diagnostics import DiagnosticError
from xlang.ast import pretty
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.backends.native_asm import build_imports
from xlang.driver import Compiler, compile_file
from xlang.multilang import C, PYTHON
from xlang.modes import inspect_source
from xlang.native_compat import compile_module, compatible
from xlang.parser import parse_text
from xlang.proc import run_clean


class AuditCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("audit-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.native = Compiler(NativeBackend())
        cls.cpp = Compiler(CppBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, compiler: Compiler, name: str, source: str) -> Path:
        path = self.tmp / f"{name}.x"
        path.write_text(source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        compiler.build_ir(compile_file(str(path)), exe)
        return exe

    def test_native_locals_start_zero_like_cpp_for_branch_only_assignments(self) -> None:
        source = (
            "dif pick(x: int) -> int:\n"
            "    if x > 0:\n"
            "        value = 7\n"
            "    else:\n"
            "        ruturn value\n"
            "    ruturn value\n"
            "printif(pick(0))\n"
        )
        for backend, compiler in (("native", self.native), ("cpp", self.cpp)):
            with self.subTest(backend=backend):
                exe = self.build(compiler, f"zero-int-{backend}", source)
                result = subprocess.run([str(exe)], capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, b"0\n")

    def test_native_str_slot_zero_before_assignment_prints_empty_not_crash(self) -> None:
        source = (
            "dif pick(x: int) -> str:\n"
            "    if x > 0:\n"
            '        text = "set"\n'
            "    ruturn text\n"
            "printif(pick(0))\n"
        )
        for backend, compiler in (("native", self.native), ("cpp", self.cpp)):
            with self.subTest(backend=backend):
                exe = self.build(compiler, f"zero-str-{backend}", source)
                result = subprocess.run([str(exe)], capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, b"\n")

    def test_native_string_concat_appends_nul_for_uibox(self) -> None:
        exe = self.build(
            self.native, "concat-nul",
            'text = "1234567" + "8"\n'
            'uibox("X audit concat", text)\n',
        )
        self.assertIn("12345678", self._messagebox_texts(exe, "X audit concat"))

    def _messagebox_texts(self, exe: Path, expected_title: str) -> list[str]:
        if os.name != "nt":
            self.skipTest("Win32 MessageBoxW")
        user32 = ctypes.windll.user32
        proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        process = subprocess.Popen([str(exe)])
        found: list[int] = []
        children: list[str] = []

        def collect(hwnd, _):
            buf = ctypes.create_unicode_buffer(1024)
            user32.GetWindowTextW(hwnd, buf, len(buf))
            if buf.value:
                children.append(buf.value)
            return True

        child_cb = proc_type(collect)

        def callback(hwnd, _):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == process.pid and user32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, buf, 256)
                if buf.value == expected_title:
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
            deadline = time.time() + 3
            while time.time() < deadline and not children:
                children.clear()
                user32.EnumChildWindows(found[0], child_cb, 0)
                if not children:
                    time.sleep(0.05)
            user32.PostMessageW(found[0], 0x0010, 0, 0)  # WM_CLOSE
            self.assertEqual(process.wait(timeout=8), 0)
            return list(children)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)

    def test_native_string_arena_oom_is_diagnostic_not_access_violation(self) -> None:
        exe = self.build(
            self.native, "arena-oom",
            's = "x"\n'
            'i = 0\n'
            'while i < 30:\n'
            '    s = s + s\n'
            '    i = i + 1\n'
            'printif("unreachable")\n',
        )
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 4, result.stderr)
        self.assertNotIn(b"unreachable", result.stdout)
        self.assertIn(b"XNAT01", result.stderr)

    def test_c_line_splice_is_rejected_not_silently_ignored(self) -> None:
        source = (
            "#include <stdio.h>\n"
            "int main(void) {\n"
            "// looks like a comment to a naive lexer " + "\\" + "\n"
            'printf("hidden\\n");\n'
            "return 0;\n"
            "}\n"
        )
        with self.assertRaises(DiagnosticError) as caught:
            compile_module(C, source, "splice.c")
        self.assertEqual(caught.exception.code, "XNC1104")
        self.assertFalse(compatible(C, source, "splice.c"))

    def test_python_while_else_and_print_rebinding_are_rejected(self) -> None:
        cases = {
            "XNC2105": 'i = 0\nwhile i < 2:\n    i += 1\nelse:\n    print("done")\n',
            "XNC2104": 'print = "shadow"\nprint(print)\n',
        }
        for code, source in cases.items():
            with self.subTest(code=code):
                with self.assertRaises(DiagnosticError) as caught:
                    compile_module(PYTHON, source, "audit.py")
                self.assertEqual(caught.exception.code, code)
                self.assertFalse(compatible(PYTHON, source, "audit.py"))

    def test_python_deep_unary_is_diagnostic_not_recursion_error(self) -> None:
        source = "print(" + "-" * 5000 + "1)\n"
        with self.assertRaises(DiagnosticError) as caught:
            compile_module(PYTHON, source, "deep.py")
        self.assertEqual(caught.exception.code, "XNC2201")
        self.assertFalse(compatible(PYTHON, source, "deep.py"))

    def test_bool_words_are_reserved_and_unapproved_spellings_are_rejected(self) -> None:
        for source in ("True = 1\n", "dif false(int) -> int:\n    ruturn 0\n"):
            with self.subTest(source=source):
                with self.assertRaises(DiagnosticError) as caught:
                    self.native.frontend(source, "bool.x")
                self.assertEqual(caught.exception.code, "XV3102")
        for word in ("TRUE", "FALSE", "TrUe", "fAlse"):
            with self.subTest(word=word):
                with self.assertRaises(DiagnosticError) as caught:
                    self.native.frontend(f"printif({word})\n", "bool.x")
                self.assertEqual(caught.exception.code, "XV3206")

    def test_syntactic_tautology_while_body_return_is_accepted(self) -> None:
        exe = self.build(
            self.native, "tautology-return",
            "dif answer(int) -> int:\n"
            "    while 1 == 1:\n"
            "        ruturn 7\n"
            "printif(answer(0))\n",
        )
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual((result.returncode, result.stdout), (0, b"7\n"))

    def test_bom_c_header_points_to_line_one_column_one(self) -> None:
        with self.assertRaises(DiagnosticError) as caught:
            self.native.frontend("\ufeff#include <stdio.h>\nprintif(1)\n", "bom.x")
        self.assertIn("bom.x:1:1:", caught.exception.render())

    def test_inspect_source_mixed_library_separators_and_blank_entries(self) -> None:
        mode = inspect_source(
            "\ufeff#xiflook< astdio.xh ， ； astdio.xh ;>\nprintif(1)\n"
        )
        self.assertEqual(mode.libraries, ("astdio.xh",))
        self.assertEqual(mode.x_header_lines, (1,))

    def test_pretty_ifs_chain_uses_ifs_not_elif(self) -> None:
        program = parse_text(
            "x=1\nifs x==1:\n    printif(1)\nifs x==2:\n    printif(2)\nelse:\n    printif(3)\n"
        )
        text = pretty(program)
        self.assertNotIn("elif", text)
        self.assertGreaterEqual(text.count("ifs x=="), 2)

    def test_import_directory_has_zero_terminator_and_exact_iat_run(self) -> None:
        table = build_imports()
        descriptors = [
            struct.unpack_from("<IIIII", table.raw, i * 20) for i in range(2)
        ]
        self.assertEqual(table.raw[40:60], bytes(20))
        for original, _stamp, _chain, name, first in descriptors:
            self.assertNotEqual(original, 0)
            self.assertNotEqual(name, 0)
            self.assertNotEqual(first, 0)
        iat_lo = table.iat_rva
        iat_hi = iat_lo + table.iat_size
        expected = 0
        cursor = iat_lo
        for index, (original, _stamp, _chain, _name, first) in enumerate(descriptors):
            self.assertLess(original, iat_lo, "ILT leaked into IAT range")
            self.assertEqual(first, cursor, "IAT tables must form one contiguous run")
            slot = first
            while struct.unpack_from("<Q", table.raw, slot)[0] != 0:
                slot += 8
            expected += slot + 8 - first
            self.assertLessEqual(slot + 8, iat_hi)
            cursor = slot + 8
        self.assertEqual(table.iat_size, expected)
        self.assertEqual(cursor, iat_hi)
        self.assertEqual(table.raw[iat_hi - 8:iat_hi], bytes(8))

        exe = self.build(self.native, "import-dir", 'printif("ok")\n')
        data = exe.read_bytes()
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        optional = pe + 24
        import_rva, import_size = struct.unpack_from("<II", data, optional + 112 + 8)
        self.assertGreater(import_rva, 0)
        self.assertGreater(import_size, 0)
        iat_rva, iat_size = struct.unpack_from("<II", data, optional + 112 + 12 * 8)
        # build_imports reports offsets inside .rdata; the PE directories hold
        # absolute RVAs, with the import directory starting at that section.
        self.assertEqual((iat_rva, iat_size),
                         (import_rva + table.iat_rva, table.iat_size))


class ProcessAuditTests(unittest.TestCase):
    def test_timeout_preserves_flushed_partial_output(self) -> None:
        script = (
            "import sys,time\n"
            "sys.stdout.write('partial-out'); sys.stdout.flush()\n"
            "sys.stderr.write('partial-err'); sys.stderr.flush()\n"
            "time.sleep(30)\n"
        )
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            run_clean([sys.executable, "-B", "-c", script],
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=1.0)
        self.assertIn(b"partial-out", caught.exception.output or b"")
        self.assertIn(b"partial-err", caught.exception.stderr or b"")

    def test_successful_parent_with_pipe_holding_grandchild_is_reaped(self) -> None:
        script = (
            "import subprocess,sys,time\n"
            "subprocess.Popen([sys.executable,'-B','-c','import time; time.sleep(30)'],"
            "stdout=sys.stdout, stderr=sys.stderr)\n"
            "sys.stdout.write('parent-done'); sys.stdout.flush()\n"
        )
        started = time.perf_counter()
        result = run_clean([sys.executable, "-B", "-c", script],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10.0)
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, 5.0)
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"parent-done", result.stdout)


class GuiAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = ROOT / ".testtmp" / ("audit-gui-" + uuid.uuid4().hex[:8])
        self.tmp.mkdir(parents=True, exist_ok=False)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _app(self):
        from xlang import gui as xg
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

    def test_save_as_explicit_allow_busy_writes_and_keeps_document_metadata(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("printif(1)\n", "unsaved.x", None)
            app._busy = True
            target = self.tmp / "saved-as.x"
            from xlang import gui as xg
            with mock.patch.object(xg.filedialog, "asksaveasfilename", return_value=str(target)):
                self.assertTrue(app._action_save_as(allow_busy=True))
            self.assertEqual(target.read_text(encoding="utf-8"), "printif(1)\n")
            self.assertEqual(app._active_document.path, target.resolve())
            self.assertFalse(app._active_document.dirty)
        finally:
            self._close(app)

    def test_close_confirmation_can_activate_and_discard_dirty_tab_while_busy(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("alpha = 1\n", "first.x", None)
            app.text.insert("end-1c", " ")
            app._on_modified()
            self.assertTrue(app._documents[0].dirty)
            app._action_new("x")
            self.assertEqual(len(app._documents), 2)
            self.assertEqual(app._active_document_index, 1)
            app._busy = True
            seen: list[int] = []
            from xlang import gui as xg
            with mock.patch.object(xg.messagebox, "askyesno", return_value=True), \
                 mock.patch.object(xg.messagebox, "askyesnocancel",
                                   side_effect=lambda *a, **k: seen.append(app._active_document_index) or False), \
                 mock.patch.object(app, "destroy") as destroyed:
                app._on_close()
            self.assertEqual(seen, [0])
            self.assertTrue(destroyed.called)
            self.assertTrue(app._closing)
        finally:
            self._close(app)

    def test_worker_failure_carries_surviving_stack_text_to_gui(self) -> None:
        app = None
        try:
            app = self._app()
            app._load_text("printif(1)\n", "fail.py", None)
            app._busy = True
            app._active_job_id = 1
            from xlang import gui as xg
            with mock.patch.object(xg, "Compiler", side_effect=RuntimeError("audit-boom")):
                app._worker(1, "run", "printif(1)\n", "fail.py", str(ROOT))
            kinds = []
            while not app._events.empty():
                kind, payload, job = app._events.get_nowait()
                kinds.append(kind)
                if kind == "failure":
                    self.assertIn("Traceback (most recent call last)", payload[1])
                    self.assertIn("RuntimeError: audit-boom", payload[1])
                    app._handle_event(kind, payload, job)
            self.assertIn("failure", kinds)
            self.assertIn("idle", kinds)
            output = app.output.get("1.0", "end-1c")
            self.assertIn("audit-boom", output)
            self.assertIn("Traceback", output)
        finally:
            self._close(app)


if __name__ == "__main__":
    unittest.main()
