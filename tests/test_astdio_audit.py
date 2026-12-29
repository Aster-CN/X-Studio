"""Evidence regression for the audited astdio.xh availability claims.

The descriptor is metadata, not a native library.  These tests keep three
states distinct: accepted by the front end, executed by the default native-x64
backend, and executed only by the explicit cpp diagnostic backend.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

from tools.audit_astdio import audit
from xlang import dictionary as xd
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class AstdioAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("astdio-audit-" + uuid.uuid4().hex[:10])
        cls.tmp.mkdir(parents=True, exist_ok=True)
        cls.report = audit(cls.tmp)

    @classmethod
    def tearDownClass(cls) -> None:
        target = cls.tmp.resolve()
        allowed = (ROOT / ".testtmp").resolve()
        if target.is_relative_to(allowed):
            shutil.rmtree(target, ignore_errors=True)

    def test_manifest_equals_measured_native_and_cpp_results(self) -> None:
        report = self.report
        self.assertEqual(report["schema"], "astdio-audit/1")
        self.assertEqual(report["manifest_check"], {"passed": True, "mismatches": []})
        self.assertEqual(
            report["observed"]["native_verified"],
            ["printif", "scunif", "ifinput", "str", "dif", "if", "ifs", "elif",
             "else", "while", "int", "loint", "float", "floats", "double", "for", "list"],
        )
        self.assertEqual(report["observed"]["cpp_backend_only"], [])
        self.assertEqual(report["observed"]["frontend_only"], [])
        self.assertEqual(
            report["observed"]["not_implemented"],
            ["andifs", "afts", "ifos", "rootos", "rtos"],
        )
        self.assertEqual(
            report["observed"]["extra_definitions"],
            {"true": "native_verified", "false": "native_verified",
             "&&": "native_verified", "||": "native_verified", "!": "native_verified",
             "and": "native_verified", "or": "native_verified", "not": "native_verified",
             "^//": "native_verified", "json.valid": "native_verified",
             "json.stringify": "native_verified", "json.decode_string": "native_verified",
             "<==": "native_verified", "==>": "native_verified", "===": "native_verified",
             "&": "native_verified", "=&=": "native_verified"},
        )
        self.assertEqual(report["library"]["kind"], "experimental-basic-library-descriptor")
        self.assertEqual(report["library"]["status"], "partial")

    def test_float_types_are_verified_on_default_native_and_cpp(self) -> None:
        cases = {case["id"]: case for case in self.report["cases"]}
        for symbol in ("float", "floats", "double"):
            with self.subTest(symbol=symbol):
                case = cases[f"{symbol}_value"]
                self.assertEqual(case["frontend"]["state"], "accepted")
                native = case["backends"]["native-x64"]
                self.assertEqual(native["state"], "passed")
                self.assertEqual(native["exit_code"], 0)
                self.assertEqual(native["stdout"], "1.75\n")
                self.assertEqual(native["stderr"], "")
                self.assertTrue(native["matches_expected"])
                self.assertEqual(case["backends"]["cpp"]["state"], "passed")

    def test_loint_is_now_verified_on_default_native(self) -> None:
        cases = {case["id"]: case for case in self.report["cases"]}
        case = cases["loint_value"]
        self.assertEqual(case["frontend"]["state"], "accepted")
        self.assertEqual(case["backends"]["native-x64"]["state"], "passed")
        self.assertEqual(case["backends"]["cpp"]["state"], "passed")

    def test_list_is_verified_on_default_native_but_cpp_stays_unsupported(self) -> None:
        cases = {case["id"]: case for case in self.report["cases"]}
        case = cases["list_literal"]
        self.assertEqual(case["frontend"]["state"], "accepted")
        self.assertEqual(case["backends"]["native-x64"]["state"], "passed")
        self.assertEqual(case["backends"]["native-x64"]["stdout"], '[1, "a"]\n')
        self.assertEqual(case["backends"]["cpp"]["state"], "unsupported")

    def test_json_valid_is_extra_native_builtin_not_astdio_export(self) -> None:
        cases = {case["id"]: case for case in self.report["cases"]}
        good = cases["json_valid_nested"]
        bad = cases["json_invalid_trailing_comma"]
        self.assertEqual(good["frontend"]["state"], "accepted")
        self.assertEqual(good["backends"]["native-x64"]["state"], "passed")
        self.assertEqual(good["backends"]["native-x64"]["stdout"], "True\n")
        self.assertEqual(good["backends"]["cpp"]["state"], "unsupported")
        self.assertEqual(bad["backends"]["native-x64"]["state"], "passed")
        self.assertEqual(bad["backends"]["native-x64"]["stdout"], "False\n")
        self.assertEqual(self.report["observed"]["native_verified"], [
            "printif", "scunif", "ifinput", "str", "dif", "if", "ifs", "elif",
            "else", "while", "int", "loint", "float", "floats", "double", "for", "list",
        ])
        self.assertEqual(self.report["observed"]["extra_definitions"]["json.valid"],
                         "native_verified")
        for name, expected in (
            ("json_stringify_escapes", '"a\\"b\\n中"\n'),
            ("json_stringify_roundtrip", "True\n"),
            ("json_decode_string_scalar", "hello\n"),
        ):
            case = cases[name]
            self.assertEqual(case["frontend"]["state"], "accepted")
            self.assertEqual(case["backends"]["native-x64"]["state"], "passed")
            self.assertEqual(case["backends"]["native-x64"]["stdout"], expected)
            self.assertEqual(case["backends"]["cpp"]["state"], "unsupported")
        self.assertEqual(self.report["observed"]["extra_definitions"]["json.stringify"],
                         "native_verified")
        self.assertEqual(self.report["observed"]["extra_definitions"]["json.decode_string"],
                         "native_verified")

    def test_every_ready_console_example_actually_runs_on_native(self) -> None:
        checked = 0
        for entry in xd.DICTIONARY_ENTRIES:
            if entry.status != xd.READY or not entry.example or entry.key == "uibox":
                continue  # uibox opens a modal window; covered by native backend tests.
            with self.subTest(entry=entry.key):
                module = Compiler().frontend(entry.example, f"<dictionary:{entry.key}>")
                output = self.tmp / f"dictionary-{entry.key}.exe"
                built = Compiler(NativeBackend()).build_ir(module, output)
                feeds = {"scunif": b"Aster\r\n", "ifinput": "世界\n".encode("utf-8")}
                expected = {"scunif": b"hello Aster\n", "ifinput": "世界\n".encode("utf-8")}
                proc = subprocess.run(
                    [str(built)], cwd=str(self.tmp), input=feeds.get(entry.key, b""),
                    capture_output=True,
                    timeout=12, check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
                self.assertEqual(proc.stderr, b"", entry.key)
                if entry.key in expected:
                    self.assertEqual(proc.stdout, expected[entry.key], entry.key)
                checked += 1
        self.assertGreaterEqual(checked, 10)


if __name__ == "__main__":
    unittest.main()
