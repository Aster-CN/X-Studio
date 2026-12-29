"""Native x64 general-JSON entry slice: strict ``json.valid(str) -> bool``.

The JSON grammar is validated by the generated x86-64 program itself.  The
Python seed only lowers the call and emits machine code; the produced PE does
not invoke Python, GCC, or the Python ``json`` module.
"""
from __future__ import annotations

import json
from pathlib import Path
import random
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


def _x_literal(text: str) -> str:
    """Encode a Python value as an X str literal accepted by the lexer."""
    pieces = ['"']
    for ch in text:
        code = ord(ch)
        if ch == '"':
            pieces.append('\\"')
        elif ch == "\\":
            pieces.append("\\\\")
        elif code < 0x20 or code in (0x7F, 0x2028, 0x2029):
            pieces.append(f"\\u{code:04x}")
        else:
            pieces.append(ch)
    pieces.append('"')
    return "".join(pieces)


class NativeJsonStringifyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-json-stringify-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.controls = (
            "".join(chr(i) for i in range(0x20))
            + ' "\\/\x7fA中😀\u2028\u2029'
        )
        cls.expected_encoded = json.dumps(cls.controls, ensure_ascii=False)
        source = (
            f"controls = {_x_literal(cls.controls)}\n"
            "encoded = json.stringify(controls)\n"
            "printif(encoded)\n"
            "printif(json.valid(encoded))\n"
            "printif(len(encoded))\n"
            'printif(json.stringify(""))\n'
            'printif(json.valid(json.stringify("")))\n'
        )
        cls.exe = cls.tmp / "stringifier.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            module = Compiler().frontend(source, "<json-stringify>")
            Compiler(NativeBackend()).build_ir(module, cls.exe)
        cls.input_exe = cls.tmp / "input-stringifier.exe"
        input_source = (
            "s = scunif()\n"
            "encoded = json.stringify(s)\n"
            "printif(encoded)\n"
            "printif(json.valid(encoded))\n"
        )
        module = Compiler().frontend(input_source, "<json-input-stringify>")
        Compiler(NativeBackend()).build_ir(module, cls.input_exe)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_native_escaping_covers_controls_quotes_slashes_and_unicode(self) -> None:
        result = subprocess.run([str(self.exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        expected = (
            self.expected_encoded + "\nTrue\n"
            + str(len(self.expected_encoded)) + '\n""\nTrue\n'
        ).encode("utf-8")
        self.assertEqual(result.stdout, expected)
        # Raw U+2028/U+2029 are legal inside a JSON string and must pass
        # through unchanged.  str.splitlines() would wrongly split on those
        # characters, while the program's own record separator is only LF.
        decoded = result.stdout.decode("utf-8").split("\n")
        self.assertEqual(json.loads(decoded[0]), self.controls)
        self.assertEqual(decoded[3], '""')

    def test_large_input_stringifies_within_the_owned_arena(self) -> None:
        text = 'ab"\\\t中😀' * 50_000
        result = subprocess.run(
            [str(self.input_exe)], input=text.encode("utf-8") + b"\n",
            capture_output=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout, (json.dumps(text, ensure_ascii=False) + "\nTrue\n").encode("utf-8")
        )

    def test_type_arity_and_backend_boundary(self) -> None:
        for source, code in (
            ("printif(json.stringify(1))\n", "XV3215"),
            ("printif(json.stringify())\n", "XV3210"),
            ('printif(json.stringify("a", "b"))\n', "XV3210"),
        ):
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source, "<json-stringify-semantic>")
            self.assertEqual(caught.exception.code, code)
        module = Compiler().frontend('printif(json.stringify("a"))\n')
        ir = json.loads(module.to_json())["statements"][0]["value"]
        self.assertEqual(ir["kind"], "ir.call")
        self.assertEqual(ir["name"], "json.stringify")
        self.assertEqual(ir["type"], "str")
        with self.assertRaises(Exception):
            Compiler(CppBackend()).build_ir(module, self.tmp / "cpp-json-stringify.exe")


class NativeJsonDecodeStringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-json-decode-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.exe = cls.tmp / "decoder.exe"
        source = (
            "s = scunif()\n"
            "t = json.decode_string(s)\n"
            "printif(t)\n"
            "printif(len(t))\n"
            "printif(json.valid(json.stringify(t)))\n"
        )
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            module = Compiler().frontend(source, "<json-decode-string>")
            Compiler(NativeBackend()).build_ir(module, cls.exe)
        cls.whitespace_exe = cls.tmp / "whitespace-decoder.exe"
        whitespace_value = "\r\n \t\"x\"\n"
        whitespace_source = "printif(json.decode_string(" + _x_literal(whitespace_value) + "))\n"
        module = Compiler().frontend(whitespace_source, "<json-decode-whitespace>")
        Compiler(NativeBackend()).build_ir(module, cls.whitespace_exe)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def decode(self, encoded: bytes) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [str(self.exe)], input=encoded + b"\n", capture_output=True, timeout=30
        )

    def test_valid_strings_match_python_oracle_and_roundtrip(self) -> None:
        values = [
            "hello", "", 'a"b\\c/d', "\b\f\n\r\t", "\x00\x01\x1f",
            "中文😀<\u2028\u2029>&'", "\x7f\u0080\u07ff\u0800\ud7ff\ue000\uffff",
            "\U00010000\U0010ffff", "ab\"\\\t中😀\n" * 30,
        ]
        for raw in values:
            encoded = json.dumps(raw, ensure_ascii=True).encode("ascii")
            with self.subTest(raw=raw[:40]):
                result = self.decode(encoded)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertEqual(result.stderr, b"")
                self.assertEqual(
                    result.stdout,
                    raw.encode("utf-8") + b"\n" + str(len(raw)).encode() + b"\nTrue\n",
                )

    def test_surrogate_pairs_and_hex_case_boundaries(self) -> None:
        pairs = {
            rb'"\u0000"': "\x00",
            rb'"\u007f"': "\x7f",
            rb'"\u0080"': "\u0080",
            rb'"\u07ff"': "\u07ff",
            rb'"\u0800"': "\u0800",
            rb'"\uffff"': "\uffff",
            rb'"\ud800\udc00"': "\U00010000",
            rb'"\udbff\udfff"': "\U0010ffff",
            rb'"\uD83D\uDE00"': "😀",
            rb'"\u00e9\u4E2d"': "é中",
        }
        for encoded, raw in pairs.items():
            with self.subTest(encoded=encoded):
                result = self.decode(encoded)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertEqual(
                    result.stdout,
                    raw.encode("utf-8") + b"\n" + str(len(raw)).encode() + b"\nTrue\n",
                )

    def test_optional_json_whitespace_and_escaped_solidus(self) -> None:
        for encoded, raw in (
            (b' \t"x" \t', "x"),
            (b'  ""  ', ""),
            (b'"a\\/b"', "a/b"),
            (b'"<>&\'"', "<>&'"),
            (b'"\x7f"', "\x7f"),
        ):
            with self.subTest(encoded=encoded):
                result = self.decode(encoded)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertEqual(
                    result.stdout,
                    raw.encode("utf-8") + b"\n" + str(len(raw)).encode() + b"\nTrue\n",
                )
        result = subprocess.run([str(self.whitespace_exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stdout, b"x\n")

    def test_large_decoded_payload_is_native_owned_memory(self) -> None:
        raw = 'ab"\\\t中😀\n' * 10_000
        encoded = json.dumps(raw, ensure_ascii=False).encode("utf-8")
        result = self.decode(encoded)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout,
            raw.encode("utf-8") + b"\n" + str(len(raw)).encode() + b"\nTrue\n",
        )

    def test_deterministic_unicode_and_escape_differential(self) -> None:
        rng = random.Random(20261229)
        alphabet = ["a", '"', "\\", "/", "\b", "\f", "\n", "\r", "\t", "\x00", "\x1f", "é", "中", "😀"]
        for case in range(64):
            raw = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 18)))
            encoded = json.dumps(raw, ensure_ascii=bool(case & 1)).encode("utf-8")
            with self.subTest(case=case, encoded=encoded):
                result = self.decode(encoded)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertEqual(
                    result.stdout,
                    raw.encode("utf-8") + b"\n" + str(len(raw)).encode() + b"\nTrue\n",
                )

    def test_malformed_tokens_raise_stable_runtime_error(self) -> None:
        bad = [
            b"", b"x", b"{", b"null", b'"', b'"a', b'"a" x', b'"a" "b"',
            b'"\\x"', b'"\\U1234"', b'"\\u123"', b'"\\u12G4"', b'"\\u123g"',
            b'"\x01"', b'"a\tb"', b'"\x1f"',
            rb'"\ud800"', rb'"\udbff"', rb'"\udc00"', rb'"\udfff"',
            rb'"\ud800\ud800"', rb'"\udc00\udc00"', rb'"\ud800\u0000"',
            rb'"\ud800x"', rb'"\ud800\\x"', rb'"\ud800\udc0"',
        ]
        error = b"runtime error XNAT07: invalid JSON string literal\n"
        for encoded in bad:
            with self.subTest(encoded=encoded):
                result = self.decode(encoded)
                self.assertEqual(result.returncode, 4)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, error)

    def test_type_arity_and_backend_boundary(self) -> None:
        for source, code in (
            ("printif(json.decode_string(1))\n", "XV3215"),
            ("printif(json.decode_string())\n", "XV3210"),
            ('printif(json.decode_string("a", "b"))\n', "XV3210"),
        ):
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source, "<json-decode-semantic>")
            self.assertEqual(caught.exception.code, code)
        module = Compiler().frontend('printif(json.decode_string("\\"a\\""))\n')
        ir = json.loads(module.to_json())["statements"][0]["value"]
        self.assertEqual(ir["kind"], "ir.call")
        self.assertEqual(ir["name"], "json.decode_string")
        self.assertEqual(ir["type"], "str")
        with self.assertRaises(Exception):
            Compiler(CppBackend()).build_ir(module, self.tmp / "cpp-json-decode.exe")


if __name__ == "__main__":
    unittest.main()
