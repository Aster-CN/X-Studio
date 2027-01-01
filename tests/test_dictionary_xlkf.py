"""Dictionary coverage of the xlkf.xh development-header umbrella."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xlang import dictionary as xd
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class DictionaryXlkfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dictionary-xlkf-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_xlkf_entry_is_ready_searchable_and_recommends_the_umbrella(self) -> None:
        entry = xd.find_entry("xlkf.xh")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "X 源库文件")
        self.assertEqual(entry.initial, "X")
        self.assertIn("xdif.xh + xalg.xh", entry.tagline)
        self.assertIn("不是 astdio", entry.tagline)
        self.assertIn("#xiflook<xlkf.xh>", entry.summary)
        self.assertIn("没有函数体", entry.summary)
        self.assertIn("不是完整原始标准库", entry.summary)
        self.assertTrue(entry.syntax[0].startswith("#xiflook<xlkf.xh>"))
        self.assertEqual(entry.example_file, "xlkf_development_header.x")
        self.assertTrue((ROOT / "examples" / entry.example_file).is_file())
        self.assertEqual(xd.search_entries("xlkf")[0].key, "xlkf.xh")
        # The existing child entries direct readers to the new aggregate.
        for key in ("xdif.xh", "xalg.xh"):
            child = xd.find_entry(key)
            assert child is not None
            self.assertIn("#xiflook<xlkf.xh>", "\n".join(child.syntax))
        # xlkf is not claimed as an astdio export.
        astdio = xd.find_entry("astdio.xh")
        assert astdio is not None
        self.assertNotIn("xlkf.xh", astdio.summary + "\n" + "\n".join(astdio.syntax))

    def test_xlkf_dictionary_example_compiles_and_runs_without_host_tools(self) -> None:
        entry = xd.find_entry("xlkf.xh")
        assert entry is not None
        exe = self.tmp / "dictionary-xlkf.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("host tool invoked")):
            module = self.compiler.frontend(entry.example, str(self.tmp / "dictionary-xlkf.x"))
            self.assertEqual(len(module.functions), 17)
            self.compiler.build_ir(module, exe)
        proc = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, b"")
        self.assertEqual(proc.stdout.decode("utf-8"), "9\n6\nababab\n100\n-7\n1024\n120\n9\n")


if __name__ == "__main__":
    unittest.main()
