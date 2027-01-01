"""Experimental native bootstrap environment helpers (not a frozen stdlib)."""
from __future__ import annotations

from pathlib import Path
import subprocess
import unittest
from unittest import mock
import uuid

from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class BootstrapEnvironmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("bootstrap-env-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.backend = NativeBackend()
        cls.compiler = Compiler(cls.backend)

    @classmethod
    def tearDownClass(cls) -> None:
        import shutil
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, name: str, source: str) -> Path:
        exe = self.tmp / f"{name}.exe"
        self.compiler.build_text(source, f"{name}.x", exe)
        return exe

    def run_exe(self, exe: Path, timeout: float = 15) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([str(exe)], capture_output=True, timeout=timeout)

    def test_raw_bytes_printif_and_stdout_are_distinct(self) -> None:
        exe = self.build(
            "bytes",
            's = "Aé"\n'
            'xs = [0, 255, 65]\n'
            'printif(s[0])\n'
            'printif(s[1])\n'
            'printif(s[2])\n'
            'printif(len(s))\n'
            'printif(xs)\n'
            'boot_write_stdout(xs)\n'
            'boot_write_stdout("A")\n'
            'printif("tail")\n',
        )
        result = self.run_exe(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout,
            b"65\n195\n169\n2\n[0, 255, 65]\n\x00\xffAA" + b"tail\n",
        )

    def test_dynamic_int_list_element_feeds_numeric_function(self) -> None:
        exe = self.build(
            "dynamic-int",
            'dif plus_one(x: int) -> int:\n'
            '    ruturn x + 1\n'
            'xs = [1, 2, 3]\n'
            'xs[1] = 9\n'
            'printif(plus_one(int(xs[0])))\n'
            'printif(int(xs[0]) + int(xs[1]))\n',
        )
        result = self.run_exe(exe)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(result.stdout, b"2\n10\n")

    def test_byte_index_and_dynamic_int_errors_stop_with_fixed_codes(self) -> None:
        cases = (
            ("neg-index", 's = "abc"\nprintif("before")\nprintif(s[-1])\nprintif("after")\n', "XNAT08", b"before\n"),
            ("end-index", 's = "abc"\nprintif("before")\nprintif(s[3])\nprintif("after")\n', "XNAT08", b"before\n"),
            ("non-int-element", 'xs = ["oops"]\nprintif("before")\nprintif(int(xs[0]))\nprintif("after")\n', "XNAT09", b"before\n"),
        )
        for name, source, code, partial in cases:
            with self.subTest(name=name):
                result = self.run_exe(self.build(name, source))
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, partial)
                self.assertIn(code.encode("ascii"), result.stderr)

    def test_raw_file_roundtrip_overwrite_and_empty_file(self) -> None:
        data = self.tmp / "raw.bin"
        path = str(data).replace("\\", "/")
        exe = self.build(
            "roundtrip",
            f'path = "{path}"\n'
            'boot_write_bytes(path, [0, 1, 255, 65, 66])\n'
            'r = boot_read_bytes(path)\n'
            'printif(len(r))\n'
            'printif(int(r[0]))\n'
            'printif(int(r[2]))\n'
            'printif(int(r[4]))\n'
            'boot_write_bytes(path, "Z\\n")\n'
            's = boot_read_bytes(path)\n'
            'boot_write_stdout(s)\n'
            'empty = boot_read_bytes(path + ".empty")\n'
            'printif(len(empty))\n'
            'boot_write_bytes(path + ".empty2", empty)\n'
            'printif("done")\n',
        )
        (self.tmp / "raw.bin.empty").write_bytes(b"")
        result = self.run_exe(exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, b"5\n0\n255\n66\nZ\n0\ndone\n")
        self.assertEqual(data.read_bytes(), b"Z\n")
        self.assertEqual((self.tmp / "raw.bin.empty2").read_bytes(), b"")

    def test_invalid_raw_output_element_fails_before_creating_file(self) -> None:
        target = self.tmp / "must-not-exist.bin"
        path = str(target).replace("\\", "/")
        exe = self.build(
            "bad-byte",
            'printif("before")\n'
            f'boot_write_bytes("{path}", [65, 256])\n',
        )
        result = self.run_exe(exe)
        self.assertEqual(result.returncode, 4)
        self.assertEqual(result.stdout, b"before\n")
        self.assertIn(b"XNAT10", result.stderr)
        self.assertFalse(target.exists())

    def test_missing_input_and_oversize_input_have_fixed_diagnostics(self) -> None:
        missing = self.tmp / "missing.bin"
        missing_path = str(missing).replace("\\", "/")
        exe = self.build(
            "missing",
            'printif("before")\n'
            f'missing = boot_read_bytes("{missing_path}")\n',
        )
        result = self.run_exe(exe)
        self.assertEqual((result.returncode, result.stdout), (4, b"before\n"))
        self.assertIn(b"XNAT11", result.stderr)

        large = self.tmp / "too-large.bin"
        with large.open("wb") as stream:
            stream.truncate(2 * 1024 * 1024 + 1)
        large_path = str(large).replace("\\", "/")
        exe = self.build("too-large", f'large = boot_read_bytes("{large_path}")\n')
        result = self.run_exe(exe)
        self.assertEqual((result.returncode, result.stdout), (4, b""))
        self.assertIn(b"XNAT12", result.stderr)

    def test_native_build_does_not_spawn_host_compiler_or_interpreter(self) -> None:
        source = self.tmp / "no-host.x"
        source.write_text('printif("abc"[1])\n', encoding="utf-8")
        target = self.tmp / "no-host.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            self.compiler.build_ir(self.compiler.frontend(source.read_text(encoding="utf-8"), source.name), target)
        result = self.run_exe(target)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"98\n", b""))


if __name__ == "__main__":
    unittest.main()
