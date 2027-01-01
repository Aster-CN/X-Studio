"""The `ruturn` keyword must be documented from its real native behaviour."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

from xcf.diagnostics import DiagnosticError
from xlang import dictionary as xd
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.modes import HEADED


ROOT = Path(__file__).resolve().parents[1]


class DictionaryRuturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dict-ruturn-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_entry_is_searchable_ready_and_default_native_example_runs(self) -> None:
        entry = xd.find_entry("ruturn")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "函数")
        self.assertEqual(entry.initial, "R")
        self.assertEqual(xd.search_entries("ruturn")[0].key, "ruturn")
        self.assertEqual(xd.search_entries("提前结束函数")[0].key, "ruturn")
        text = "\n".join((entry.tagline, entry.summary, *entry.syntax, *entry.notes))
        for word in (
            "唯一", "ruturn 表达式", "裸 ruturn", "unit", "return", "rututn",
            "XV3401", "XV3409", "XV3215", "XV3400", "-> void", "XV3104",
        ):
            self.assertIn(word, text)

        module = Compiler().frontend(entry.example)
        self.assertEqual(module.mode, HEADED)
        self.assertEqual(
            [(fn.name, fn.return_type.value) for fn in module.functions],
            [("twice", "int"), ("note", "unit")],
        )
        exe = self.tmp / "ruturn-example.exe"
        Compiler(NativeBackend()).build_ir(module, exe)
        done = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        self.assertEqual(done.stderr, b"")
        self.assertEqual(done.stdout, b"14\nnegative\nnonnegative\n")

    def test_companion_dif_entry_no_longer_denies_inferred_void_returns(self) -> None:
        dif = xd.find_entry("dif")
        assert dif is not None
        notes = "\n".join(dif.notes)
        self.assertIn("无返回注解", notes)
        self.assertIn("unit", notes)
        self.assertIn("精确参数类型重载", notes)
        self.assertNotIn("没有前向调用、互递归、无返回值", notes)
        self.assertEqual(len(xd.DICTIONARY_ENTRIES), 43)

    def test_retired_spellings_and_invalid_return_shapes_are_rejected(self) -> None:
        cases = {
            "python-return": ("dif f(int) -> int:\n    return a\n", "XV2001"),
            "original-typo": ("dif f(int) -> int:\n    rututn a\n", "XV2001"),
            "top-level": ("ruturn 1\n", "XV3400"),
            "missing-path": (
                "dif f(int) -> int:\n    if a == 0:\n        ruturn 0\n",
                "XV3401",
            ),
            "mixed-bare-valued": (
                "dif f(int):\n    if a == 0:\n        ruturn\n    ruturn 1\n",
                "XV3409",
            ),
            "invalid-void-annotation": (
                "dif f(int) -> void:\n    printif(a)\n    ruturn\nf(1)\n",
                "XV3104",
            ),
            "use-unit-as-value": (
                "dif f(int):\n    printif(a)\n    ruturn\nx = f(1)\n",
                "XV3215",
            ),
        }
        for name, (source, code) in cases.items():
            with self.subTest(name=name):
                with self.assertRaises(DiagnosticError) as caught:
                    Compiler().frontend(source)
                self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()
