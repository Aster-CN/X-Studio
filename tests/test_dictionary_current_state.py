"""Regression: dictionary wording for program libraries, variables and str conversions."""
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


class DictionaryCurrentStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dictionary-current-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _run(self, name: str, source: str) -> str:
        module = self.compiler.frontend(source)
        exe = self.tmp / (name + ".exe")
        self.compiler.build_ir(module, exe)
        proc = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, b"")
        return proc.stdout.decode("utf-8")

    def test_program_entry_names_the_umbrella_and_explicit_x_source_libraries(self) -> None:
        entry = xd.find_entry("program")
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertIn("显式 X 源库", entry.tagline)
        text = "\n".join((entry.summary, *entry.notes))
        self.assertIn("xdif.xh", text)
        self.assertIn("xalg.xh", text)
        self.assertIn("xlkf.xh", entry.summary)
        self.assertIn("按序引入 xdif.xh 与 xalg.xh 并去重", entry.summary)
        self.assertIn("xalg.xh 单独显式写出仍会因缺 xdif.xh 报错", entry.summary)
        self.assertNotIn("当前仅实验性实装 astdio.xh", text)
        self.assertTrue(any(line.startswith("#xiflook<xdif.xh>") for line in entry.syntax))
        self.assertTrue(any(line.startswith("#xiflook<xlkf.xh>") for line in entry.syntax))
        self.assertTrue(
            any(line.startswith("#xiflook<xdif.xh, xalg.xh>") for line in entry.syntax)
        )
        self.assertEqual(self._run("program_xlkf", "#xiflook<xlkf.xh>\nprintif(x_abs(-3))\nprintif(x_min(7, 4))\n"), "3\n4\n")
        self.assertEqual(self._run("program_xdif", "#xiflook<xdif.xh>\nprintif(x_abs(-3))\n"), "3\n")
        self.assertEqual(
            self._run(
                "program_xalg",
                "#xiflook<xdif.xh, xalg.xh>\nprintif(x_min(7, 4))\n",
            ),
            "4\n",
        )

    def test_variables_entry_lists_list_type_and_native_alias_updates_are_observable(self) -> None:
        entry = xd.find_entry("variables")
        assert entry is not None
        self.assertIn("bool、str 或 list", entry.summary)
        self.assertTrue(any(line.startswith('items = [1, "two"]') for line in entry.syntax))
        self.assertEqual(
            self._run(
                "variables_list",
                'items = [1, "two"]\nitems.append(3)\nprintif(len(items))\n',
            ),
            "3\n",
        )

    def test_str_entry_covers_closed_conversion_categories_and_outputs(self) -> None:
        entry = xd.find_entry("str")
        assert entry is not None
        self.assertIn("int、loint、float、floats、double、bool、str、list", entry.summary)
        self.assertIn("str(表达式)", entry.summary)
        self.assertEqual(
            self._run(
                "str_conversions",
                'printif(str(true))\nprintif(str([1, "a"]))\nprintif(str("x"))\nprintif(str(1 < 2))\n',
            ),
            '"true"\n[1, "a"]\n"x"\n"True"\n',
        )


if __name__ == "__main__":
    unittest.main()
