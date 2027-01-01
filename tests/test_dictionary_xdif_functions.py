"""Per-function dictionary entries for the four pure-X ``xdif.xh`` difs."""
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
KEYS = ("x_abs", "x_gcd", "x_repeat", "x_clamp")


class DictionaryXdifFunctionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dictionary-xdif-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _run(self, name: str, source: str) -> str:
        module = self.compiler.frontend(source)
        exe = self.tmp / (name + ".exe")
        self.compiler.build_ir(module, exe)
        proc = subprocess.run([str(exe)], capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, b"")
        return proc.stdout.decode("utf-8")

    def test_entries_are_searchable_ready_xdif_functions(self) -> None:
        self.assertEqual(len(xd.DICTIONARY_ENTRIES), 44)
        self.assertEqual(
            sum(entry.status == xd.READY for entry in xd.DICTIONARY_ENTRIES), 41
        )
        for key in KEYS:
            with self.subTest(key=key):
                entry = xd.find_entry(key)
                assert entry is not None
                self.assertEqual(entry.status, xd.READY)
                self.assertEqual(entry.category, "X 源库函数")
                self.assertIn("纯 X dif", entry.tagline)
                self.assertIn("不是 astdio", entry.summary)
                self.assertIn("xdif.xh", entry.summary)
                self.assertIn("#xiflook<xdif.xh>", entry.example)
                self.assertEqual(entry.example_file, "")
                self.assertEqual(xd.search_entries(key)[0].key, key)
        self.assertEqual(xd.find_entry("xdif.xh").status, xd.READY)  # type: ignore[union-attr]

    def test_each_ready_example_compiles_and_runs_on_default_native(self) -> None:
        expected = {
            "x_abs": "9\n0\n9\n",
            "x_gcd": "6\n6\n0\n",
            "x_repeat": "ababab\n\n中文中文\n",
            "x_clamp": "100\n0\n50\n",
        }
        for key, output in expected.items():
            with self.subTest(key=key):
                entry = xd.find_entry(key)
                assert entry is not None
                self.assertEqual(self._run("example_" + key, entry.example), output)

    def test_abs_and_gcd_cover_closed_int_bounds_and_negative_gcd(self) -> None:
        out = self._run(
            "bounds",
            "#xiflook<xdif.xh>\n"
            "printif(x_abs(-4294967296))\n"
            "printif(x_abs(4294967296))\n"
            "printif(x_gcd(-4294967296, 4294967296))\n"
            "printif(x_gcd(0, -12))\n",
        )
        self.assertEqual(out, "4294967296\n4294967296\n4294967296\n12\n")

    def test_repeat_zero_negative_empty_text_and_unicode(self) -> None:
        out = self._run(
            "repeat_edges",
            "#xiflook<xdif.xh>\n"
            'printif(x_repeat("x", -3))\n'
            'printif(x_repeat("", 3))\n'
            'printif(x_repeat("中", 2))\n',
        )
        self.assertEqual(out, "\n\n中中\n")

    def test_clamp_does_not_modify_argument_and_uses_source_check_order(self) -> None:
        out = self._run(
            "clamp_edges",
            "#xiflook<xdif.xh>\n"
            "x = 120\n"
            "printif(x_clamp(x, 0, 100))\n"
            "printif(x)\n"
            "printif(x_clamp(50, 100, 0))\n"
            "printif(x_clamp(150, 100, 0))\n",
        )
        self.assertEqual(out, "100\n120\n100\n0\n")


if __name__ == "__main__":
    unittest.main()
