"""Dictionary closure for X numeric types and bool.

These tests pin what the language currently implements.  They do not expand
the type system or claim that every host floating/boolean library is present.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

from xlang import dictionary as xd
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class DictionaryNumericBoolTypeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dictionary-types-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_numeric_and_bool_entries_are_ready_and_discoverable(self) -> None:
        keys = {"float", "floats", "double", "bool"}
        found = {e.key for e in xd.DICTIONARY_ENTRIES if e.key in keys}
        self.assertEqual(found, keys)
        for key in sorted(keys):
            with self.subTest(key=key):
                entry = xd.find_entry(key)
                self.assertIsNotNone(entry)
                assert entry is not None
                self.assertEqual(entry.status, xd.READY)
                self.assertEqual(entry.category, "类型")
                self.assertEqual(xd.search_entries(key)[0].key, key)
                self.assertTrue(entry.example.strip())
                self.assertTrue(entry.syntax)

    def test_entries_describe_the_tested_precision_range_and_display_limits(self) -> None:
        float_entry = xd.find_entry("float")
        floats_entry = xd.find_entry("floats")
        double_entry = xd.find_entry("double")
        bool_entry = xd.find_entry("bool")
        assert float_entry is not None and floats_entry is not None
        assert double_entry is not None and bool_entry is not None

        float_text = "\n".join((float_entry.tagline, float_entry.summary, *float_entry.notes))
        self.assertIn("binary32", float_text)
        self.assertIn("±2^32", float_text)
        self.assertIn("固定两位小数", float_text)
        self.assertIn("向零截断", float_text)
        self.assertIn("XRT04", float_text)
        self.assertIn("floats(1.065) 显示 1.06", "\n".join(floats_entry.notes))
        self.assertIn("float(1.065) 显示 1.07", "\n".join(floats_entry.notes))
        self.assertIn("binary64", floats_entry.summary)
        self.assertIn("旧关键字 dabou", double_entry.summary)
        self.assertIn("不再接受", "\n".join(double_entry.syntax))
        self.assertIn("不是别名", "\n".join(double_entry.notes))
        self.assertIn("整数 0/1 不自动", bool_entry.summary)
        self.assertIn("tRue", "\n".join(bool_entry.notes))
        self.assertIn("双引号", "\n".join(bool_entry.notes))
        self.assertIn("and/or/not", "\n".join(bool_entry.notes))

    def test_type_examples_run_on_default_native_backend_without_host_fallback(self) -> None:
        expected = {
            "float": "2.50\n0.33\n-2\n",
            "floats": "2.75\n-1.25\n-15\n",
            "double": "0.34\n-3.50\n-2\n",
            "bool": 'False\n"False"\nTrue\n',
        }
        for key, stdout in expected.items():
            with self.subTest(key=key):
                entry = xd.find_entry(key)
                assert entry is not None
                self.assertNotIn("dabou", entry.example)
                module = Compiler().frontend(entry.example)
                exe = self.tmp / (key + ".exe")
                self.compiler.build_ir(module, exe)
                proc = subprocess.run([str(exe)], capture_output=True, timeout=20)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(proc.stderr, b"")
                self.assertEqual(proc.stdout.decode("utf-8"), stdout)


if __name__ == "__main__":
    unittest.main()
