"""Native x64 general-JSON entry slice: strict ``json.valid(str) -> bool``.

The JSON grammar is validated by the generated x86-64 program itself.  The
Python seed only lowers the call and emits machine code; the produced PE does
not invoke Python, GCC, or the Python ``json`` module.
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
from xlang.backends.native import JSON_MAX_DEPTH, NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


def x_string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


class NativeJsonValidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-json-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.exe = cls.tmp / "validators.exe"
        cls.input_exe = cls.tmp / "input-validator.exe"
        source = (
            'printif(json.valid("null"))\n'
            'printif(json.valid("true"))\n'
            'printif(json.valid("false"))\n'
            'printif(json.valid("0"))\n'
            'printif(json.valid("-12.5e+3"))\n'
            'printif(json.valid("01"))\n'
            'printif(json.valid("\\"x\\""))\n'
            'printif(json.valid("\\"a\\\\n\\\\u12ab\\""))\n'
            'printif(json.valid("[1,true,null,\\"x\\"]"))\n'
            'printif(json.valid("{\\"a\\":1,\\"b\\":[false,{\\"c\\":-2.5e+3}]}"))\n'
            'printif(json.valid("[1,]"))\n'
            'printif(json.valid("{\\"a\\" 1}"))\n'
            'printif(json.valid("true false"))\n'
            'printif(json.valid("\\"\\\\x\\""))\n'
            'printif(json.valid("\\"a\\\\u12G4\\""))\n'
        )
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            module = Compiler().frontend(source, "<json-valid>")
            Compiler(NativeBackend()).build_ir(module, cls.exe)
        input_source = "s = scunif()\nprintif(json.valid(s))\n"
        module = Compiler().frontend(input_source, "<json-input-valid>")
        Compiler(NativeBackend()).build_ir(module, cls.input_exe)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_input(self, line: bytes) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [str(self.input_exe)], input=line + b"\n", capture_output=True, timeout=20
        )

    def test_native_build_and_execution_use_no_host_runtime(self) -> None:
        # The mocked build happened in setUpClass; these programs do not import
        # Python or a JSON library at runtime.
        result = subprocess.run([str(self.exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout,
            b"True\nTrue\nTrue\nTrue\nTrue\nFalse\nTrue\nTrue\nTrue\nTrue\n"
            b"False\nFalse\nFalse\nFalse\nFalse\n",
        )

    def test_root_scalars_and_exponents(self) -> None:
        valid = [
            "null", "true", "false", "0", "-0", "12", "-12", "-0.0", "1.25",
            "1e10", "1E+10", "1e-2", "0.01E230",
        ]
        for value in valid:
            with self.subTest(value=value):
                got = self.run_input(value.encode())
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, b"True\n")

    def test_strings_escapes_hex_and_raw_utf8(self) -> None:
        valid = [
            '""', '"x"', '"中文😀"', '"a\\"b\\\\c\\/d"', '"\\b\\f\\n\\r\\t"',
            '"\\u0000\\u12aB\\uFfFf"', '"<>&\'"',
            '"\\uD800"', '"\\uDC00"', '"\\uD800\\uDC00"',
        ]
        for value in valid:
            with self.subTest(value=value):
                got = self.run_input(value.encode("utf-8"))
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, b"True\n")
        for raw in (b'"\\x20"', b'"\\u123"', b'"\\u12G4"', b'"a\x1fb"', b'"a\nb"'):
            with self.subTest(raw=raw):
                got = self.run_input(raw)
                self.assertEqual(got.stdout, b"False\n")

    def test_arrays_objects_and_rfc_whitespace(self) -> None:
        valid = [
            "[]", "{}", "[null]", ' [ 1 , 2 ] ',
            '{"a":1,"b":[false,{"c":-2.5e+3}]}',
            "\t\r[1, {\"中文\":\"值\"}]\t",
        ]
        for value in valid:
            with self.subTest(value=value):
                got = self.run_input(value.encode("utf-8"))
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, b"True\n")

    def test_rejects_invalid_json_without_crashing(self) -> None:
        invalid = [
            "", " ", "tru", "nul", "True", "NULL", "+1", ".1", "1.", "1e", "1e+",
            "01", "-", "- 1", "--1", "1..2", "[", "]", "[1,]", "[,1]", "[1 2]",
            "{", "}", '{"a":}', '{"a" 1}', '{"a":1,}', '{a:1}', '{a":1}',
            '{"a":1,"b":2,k\\\\z3":{"c":true}}', '{"a":1 "b":2}',
            '"', '"x', '"\\q"', '"\\u12"', '"\\uD800"x"', "true false",
        ]
        for value in invalid:
            with self.subTest(value=value):
                got = self.run_input(value.encode("utf-8"))
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, b"False\n")
                self.assertEqual(got.stderr, b"")

    def test_non_ascii_whitespace_and_bom_are_not_json_ws(self) -> None:
        for raw in ("\u00a0null".encode(), "\ufeffnull".encode(), "\vnull".encode()):
            with self.subTest(raw=raw):
                got = self.run_input(raw)
                self.assertEqual(got.stdout, b"False\n")

    def test_deep_but_moderate_nesting_works(self) -> None:
        depth = 200
        value = "[" * depth + "null" + "]" * depth
        got = self.run_input(value.encode())
        self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
        self.assertEqual(got.stdout, b"True\n")

    def test_deep_nesting_is_bounded_and_never_overflows_the_stack(self) -> None:
        # Every value is checked at its container depth (root containers are
        # depth zero).  A scalar inside 1023 arrays is accepted; a value at
        # depth 1024 is rejected as resource-limited rather than recursively
        # growing the native stack without a bound.
        limit = JSON_MAX_DEPTH
        for depth, expected in (
            (limit - 1, b"True\n"),
            (limit, b"False\n"),
            (15_000, b"False\n"),
        ):
            with self.subTest(kind="array+scalar", depth=depth):
                value = "[" * depth + "0" + "]" * depth
                got = self.run_input(value.encode())
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, expected)
                self.assertEqual(got.stderr, b"")
        for depth, expected in (
            (limit, b"True\n"),
            (limit + 1, b"False\n"),
        ):
            with self.subTest(kind="empty-arrays", depth=depth):
                value = "[" * depth + "]" * depth
                got = self.run_input(value.encode())
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, expected)
                self.assertEqual(got.stderr, b"")
        for depth, expected in (
            (limit - 1, b"True\n"),
            (limit, b"False\n"),
        ):
            with self.subTest(kind="object+number", depth=depth):
                value = '{"a":' * depth + "1" + "}" * depth
                got = self.run_input(value.encode())
                self.assertEqual(got.returncode, 0, got.stderr.decode("utf-8", "replace"))
                self.assertEqual(got.stdout, expected)
                self.assertEqual(got.stderr, b"")

    def test_type_and_arity_diagnostics(self) -> None:
        for source, code in (
            ("printif(json.valid(1))\n", "XV3215"),
            ("printif(json.valid())\n", "XV3210"),
            ("printif(json.valid(\"null\", \"true\"))\n", "XV3210"),
        ):
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source, "<json-semantic>")
            self.assertEqual(caught.exception.code, code)

    def test_only_native_target_claims_json_valid(self) -> None:
        module = Compiler().frontend('printif(json.valid("null"))\n')
        ir = json.loads(module.to_json())["statements"][0]["value"]
        self.assertEqual(ir["kind"], "ir.call")
        self.assertEqual(ir["name"], "json.valid")
        self.assertEqual(ir["type"], "bool")
        with self.assertRaises(Exception):
            Compiler(CppBackend()).build_ir(module, self.tmp / "cpp-json.exe")


if __name__ == "__main__":
    unittest.main()
