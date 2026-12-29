"""X-0.1.5 forward slice: len(str) counts Unicode scalar values.

The default native-x64 backend and the explicit cpp diagnostic backend must
agree.  Counting UTF-8 bytes or UTF-16 code units would give different values
for Chinese text and emoji, and counting grapheme clusters would differ for a
combining sequence.
"""
from __future__ import annotations

import json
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


class StringLengthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("str-len-" + uuid.uuid4().hex[:8])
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

    def assert_lines(self, backend, name: str, source: str, expected: list[str], data: bytes = b"") -> None:
        result = self.run_exe(self.build(backend, name, source), data)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8").splitlines(), expected)

    def test_both_backends_count_scalar_values_for_runtime_strings(self) -> None:
        source = (
            "#xiflook<>\n"
            'printif(len(""))\n'
            'printif(len("abc"))\n'
            'printif(len("你好"))\n'
            'printif(len("aé中😀"))\n'
            'printif(len("e\\u0301"))\n'
            'printif(len("😀😀"))\n'
            'printif(len("中" + "😀" + "a"))\n'
            "printif(len(str(4294967296)))\n"
            "printif(len(str(double(1.25))))\n"
            'line = scunif()\n'
            "printif(len(line))\n"
        )
        expected = ["0", "3", "2", "4", "2", "2", "3", "10", "4", "5"]
        line = "Ae\u0301中😀\n".encode("utf-8")
        self.assert_lines(NativeBackend(), "len-native", source, expected, line)
        self.assert_lines(CppBackend(), "len-cpp", source, expected, line)

    def test_headless_form_uses_same_semantics(self) -> None:
        source = 'word = "无头😀"\nprintif(len(word))\n'
        module = Compiler().frontend(source)
        self.assertEqual(module.mode, "headless")
        self.assert_lines(NativeBackend(), "len-headless-native", source, ["3"])
        self.assert_lines(CppBackend(), "len-headless-cpp", source, ["3"])

    def test_native_build_uses_no_host_compiler_or_interpreter(self) -> None:
        source = '#xiflook<>\nprintif(len("X😀"))\n'
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            exe = self.build(NativeBackend(), "len-isolated", source)
        self.assertEqual(self.run_exe(exe).stdout, b"2\n")

    def test_ir_keeps_the_text_operand_and_int_result(self) -> None:
        module = Compiler().frontend('n = len("A😀")\nprintif(n)\n')
        obj = json.loads(module.to_json())
        expression = obj["statements"][0]["expression"]
        self.assertEqual(expression["kind"], "ir.str_len")
        self.assertEqual(expression["type"], "int")
        self.assertEqual(expression["value"]["kind"], "ir.str")

    def test_invalid_len_calls_are_rejected_before_codegen(self) -> None:
        cases = (
            ("printif(len())\n", "XV3217"),
            ('printif(len("a", "b"))\n', "XV3217"),
            ("printif(len(1))\n", "XV3218"),
            ('printif(len(len("a")))\n', "XV3218"),
        )
        for source, code in cases:
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source)
            self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()
