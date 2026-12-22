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
            exe, "Aster\r\n世界\n\nmid\rmid\r\ntail".encode("utf-8")
        )
        self.assertEqual(processed.returncode, 0, processed.stderr)
        self.assertEqual(processed.stderr, b"")
        self.assertEqual(
            processed.stdout,
            b"first=Aster\nsecond=" + "世界".encode("utf-8")
            + b"\nempty=\nmid-cr=mid\rmid\neof=tail\n",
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

    def test_native_line_bound_is_explicit_and_does_not_truncate(self) -> None:
        source = 'value = scunif()\nprintif(value)\nprintif("after")\n'
        exe = self.build(NativeBackend(), "line-bound", source)
        accepted = self.run_exe(exe, b"x" * 65534 + b"\n")
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(accepted.stderr, b"")
        self.assertEqual(accepted.stdout, b"x" * 65534 + b"\nafter\n")

        rejected = self.run_exe(exe, b"y" * 65535 + b"\n")
        self.assertEqual(rejected.returncode, 4)
        self.assertEqual(rejected.stdout, b"")  # no truncated string returned
        self.assertEqual(
            rejected.stderr, b"runtime error XNAT02: input line exceeds 65534 bytes\n"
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
