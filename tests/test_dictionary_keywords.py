"""The three newly published keyword/literal entries must be real and runnable."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

from xlang import dictionary as xd
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.modes import HEADED, HEADLESS


ROOT = Path(__file__).resolve().parents[1]


class DictionaryKeywordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dict-keywords-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_example(self, key: str) -> tuple[str, list[str]]:
        entry = xd.find_entry(key)
        self.assertIsNotNone(entry)
        assert entry is not None
        module = Compiler().frontend(entry.example)
        exe = self.tmp / (key.replace("^", "sqrt").replace("/", "") + ".exe")
        Compiler(NativeBackend()).build_ir(module, exe)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        return module.mode, result.stdout.decode("utf-8").splitlines()

    def test_break_is_searchable_ready_and_runs_in_native(self) -> None:
        entry = xd.find_entry("break")
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "流程控制")
        self.assertEqual(entry.initial, "B")
        self.assertEqual(xd.search_entries("break")[0].key, "break")
        self.assertEqual(xd.search_entries("最内层循环")[0].key, "break")
        self.assertEqual(self.run_example("break"), (HEADED, ["0", "1", "2"]))
        text = "\n".join((entry.tagline, entry.summary, *entry.syntax, *entry.notes))
        for word in ("for", "while", "只退出", "循环外", "编译错误", "Alt+C", "不是"):
            self.assertIn(word, text)

    def test_continue_is_searchable_ready_and_runs_headless_native(self) -> None:
        entry = xd.find_entry("continue")
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "流程控制")
        self.assertEqual(entry.initial, "C")
        self.assertEqual(xd.search_entries("continue")[0].key, "continue")
        self.assertEqual(xd.search_entries("下一轮")[0].key, "continue")
        self.assertEqual(self.run_example("continue"), (HEADLESS, ["1", "3", "4", "5"]))
        text = "\n".join((entry.tagline, entry.summary, *entry.syntax, *entry.notes))
        for word in ("for", "while", "自动加一", "max", "只作用于最内层", "不结束循环"):
            self.assertIn(word, text)

    def test_sqrt2_literal_is_searchable_ready_and_runs_in_native(self) -> None:
        entry = xd.find_entry("^//")
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "表达式")
        self.assertEqual(entry.initial, "#")
        self.assertEqual(xd.search_entries("^//")[0].key, "^//")
        self.assertEqual(xd.search_entries("根号 2")[0].key, "^//")
        mode, lines = self.run_example("^//")
        self.assertEqual(mode, HEADED)
        self.assertEqual(lines, ["1.41", "2.83", "1.41"])
        text = "\n".join((entry.tagline, entry.summary, *entry.syntax, *entry.notes))
        for word in ("不是通用开方运算符", "binary32", "binary64", "float", "17 项"):
            self.assertIn(word, text)
        self.assertNotIn("astdio 导出名", text)
        for heading in ("break", "continue", "^//"):
            self.assertIn(heading, "\n".join(e.key for e in xd.DICTIONARY_ENTRIES))


if __name__ == "__main__":
    unittest.main()
