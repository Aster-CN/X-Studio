"""Native stdin line input (scunif/ifinput) with a cpp diagnostic parity check."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock
import uuid

from xcf.diagnostics import DiagnosticError
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class NativeInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-input-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, backend, name: str, source: str) -> Path:
        exe = self.tmp / f"{name}.exe"
        module = Compiler().frontend(source, f"<{name}>")
        Compiler(backend).build_ir(module, exe)
        return exe

    def run_exe(self, exe: Path, data: bytes = b"") -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([str(exe)], input=data, capture_output=True, timeout=20)

    def test_both_names_share_line_input_and_eof_semantics(self) -> None:
        source = (
            'first = scunif()\n'
            'second = ifinput()\n'
            'printif("first=" + first)\n'
            'printif("second=" + second)\n'
            'printif("empty=" + scunif())\n'
            'printif("mid-cr=" + ifinput())\n'
            'printif("eof=" + scunif())\n'
        )
        exe = self.build(NativeBackend(), "line-input", source)
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            # Build again under no-host mocks: stdin support is in the emitted
            # native image, not a build-time helper or a subprocess fallback.
            exe = self.build(NativeBackend(), "line-input-isolated", source)
        processed = self.run_exe(
            exe, "Aster\r\n世界\n\nmid\rmid\r\ntail\r".encode("utf-8")
        )
        self.assertEqual(processed.returncode, 0, processed.stderr)
        self.assertEqual(processed.stderr, b"")
        self.assertEqual(
            processed.stdout,
            b"first=Aster\nsecond=" + "世界".encode("utf-8")
            + b"\nempty=\nmid-cr=mid\rmid\neof=tail\r\n",
        )

        empty = self.run_exe(exe, b"")
        self.assertEqual(empty.returncode, 0, empty.stderr)
        self.assertEqual(empty.stderr, b"")
        self.assertEqual(empty.stdout, b"first=\nsecond=\nempty=\nmid-cr=\neof=\n")

    def test_explicit_cpp_backend_has_matching_line_behavior(self) -> None:
        source = (
            'printif(scunif())\n'
            'printif(ifinput())\n'
            'printif(scunif())\n'
            'printif(scunif())\n'
        )
        exe = self.build(CppBackend(), "cpp-parity", source)
        payload = b"Aster\r\n\xe4\xb8\x96\xe7\x95\x8c\n\r\nmid\rmid\r\nlast"
        result = self.run_exe(exe, payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"Aster\n\xe4\xb8\x96\xe7\x95\x8c\n\nmid\rmid\n")

    def test_native_line_grows_across_old_bound_and_does_not_overread(self) -> None:
        source = (
            'value = scunif()\nprintif(value)\nnextline = ifinput()\n'
            'printif(nextline)\nprintif("after")\n'
        )
        exe = self.build(NativeBackend(), "line-grow", source)
        # Cross the old 65,534 limit and grow through many capacity doublings.
        # The next line must still begin immediately after the terminating LF.
        long_line = b"x" * 1000000
        accepted = self.run_exe(exe, long_line + b"\nafter-a\n")
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(accepted.stderr, b"")
        self.assertEqual(accepted.stdout, long_line + b"\nafter-a\nafter\n")

        # A long final line without LF is complete too (EOF does not strip a
        # trailing CR: only the CR of an actual CRLF pair is line-ending data).
        eof_line = b"z" * 65535 + b"\r"
        at_eof = self.run_exe(exe, eof_line)
        self.assertEqual(at_eof.returncode, 0, at_eof.stderr)
        self.assertEqual(at_eof.stderr, b"")
        self.assertEqual(at_eof.stdout, eof_line + b"\n\nafter\n")

        # A regular file reaches EOF with ERROR_HANDLE_EOF rather than the pipe
        # error; that clean EOF path must also terminate the final line.
        redirected = self.tmp / "redirected-stdin.txt"
        redirected.write_bytes(b"file-line\r\nlast-without-lf")
        with open(redirected, "rb") as source_file:
            from_file = subprocess.run(
                [str(exe)], stdin=source_file, capture_output=True, timeout=20
            )
        self.assertEqual(from_file.returncode, 0, from_file.stderr)
        self.assertEqual(from_file.stderr, b"")
        self.assertEqual(from_file.stdout, b"file-line\nlast-without-lf\nafter\n")

    def test_native_input_rejects_invalid_utf8_and_io_failure(self) -> None:
        source = 'value = scunif()\nprintif(value)\n'
        exe = self.build(NativeBackend(), "line-errors", source)
        for payload in (b"\x80\n", b"\xc0\xaf\n", b"\xed\xa0\x80\n",
                        b"\xf4\x90\x80\x80\n", b"ok\xe4\xb8\n"):
            with self.subTest(payload=payload):
                result = self.run_exe(exe, payload)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(
                    result.stderr,
                    b"runtime error XNAT04: invalid UTF-8 on standard input\n",
                )

        # A valid UTF-8 NUL, 4-byte scalar and LF-only boundary are not errors.
        valid = b"a\x00\xf0\x9f\x98\x80\n"
        result = self.run_exe(exe, valid)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"a\x00\xf0\x9f\x98\x80\n")

        # Opening a real file with write-only access gives the inherited
        # standard-input handle the wrong access rights: ReadFile fails with
        # ERROR_ACCESS_DENIED, which must not be mistaken for EOF.
        write_only = self.tmp / "write-only-stdin.bin"
        with open(write_only, "wb") as sink:
            failed = subprocess.run(
                [str(exe)], stdin=sink, capture_output=True, timeout=20
            )
        self.assertEqual(failed.returncode, 4)
        self.assertEqual(failed.stdout, b"")
        self.assertEqual(
            failed.stderr, b"runtime error XNAT03: standard input read failed\n"
        )

    def test_input_requires_no_arguments_and_returns_str(self) -> None:
        compiler = Compiler()
        for name in ("scunif", "ifinput"):
            module = compiler.frontend(f"line = {name}()\n", "<type-check>")
            self.assertEqual(module.statements[0].ty.value, "str")
            with self.subTest(name=name), self.assertRaises(DiagnosticError) as caught:
                compiler.frontend(f"printif({name}(1))\n", "<arg-check>")
            self.assertEqual(caught.exception.code, "XV3210")
            self.assertIn("不接受实参", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
