"""Dictionary closure for I/O entries and explicit X source-library headers."""
from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import unittest
import uuid

from xlang import dictionary as xd
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]


class DictionaryIOHeaderClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("dictionary-io-headers-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_input_output_entries_are_exactly_the_three_closed_io_names(self) -> None:
        io_entries = [
            entry for entry in xd.DICTIONARY_ENTRIES if entry.category == "输入输出"
        ]
        self.assertEqual(
            {entry.key for entry in io_entries}, {"printif", "scunif", "ifinput"}
        )
        for entry in io_entries:
            self.assertEqual(entry.status, xd.READY)
            self.assertEqual(xd.search_entries(entry.key)[0].key, entry.key)
        printif = xd.find_entry("printif")
        assert printif is not None
        self.assertIn("自动换行 LF", printif.tagline)
        self.assertIn("int、loint、float、floats、double、str、bool 与 list", printif.summary)
        for alias in ("scunif", "ifinput"):
            entry = xd.find_entry(alias)
            assert entry is not None
            self.assertIn("等价", entry.tagline)
            self.assertIn("无参", entry.tagline)
            self.assertIn("UTF-8", entry.summary + "\n" + "\n".join(entry.notes))

    def test_closed_source_library_headers_are_ready_and_discoverable(self) -> None:
        for key in ("xdif.xh", "xalg.xh"):
            with self.subTest(header=key):
                entry = xd.find_entry(key)
                self.assertIsNotNone(entry)
                assert entry is not None
                self.assertEqual(entry.status, xd.READY)
                self.assertEqual(entry.category, "X 源库文件")
                self.assertEqual(entry.initial, "X")
                expected_file = (
                    "xdif_native_library.x" if key == "xdif.xh" else "xalg_native_library.x"
                )
                self.assertEqual(entry.example_file, expected_file)
                self.assertTrue((ROOT / "examples" / entry.example_file).is_file())
                self.assertEqual(xd.search_entries(key)[0].key, key)
                self.assertIn("不是 astdio", entry.tagline)
                self.assertIn("astdio.xh", entry.summary)
        astdio = xd.find_entry("astdio.xh")
        assert astdio is not None
        for key in ("xdif.xh", "xalg.xh"):
            entry = xd.find_entry(key)
            assert entry is not None
            self.assertNotIn(key, astdio.summary)
            for word in ("x_abs", "x_gcd", "x_clamp", "x_isqrt", "x_is_prime"):
                if word in "\n".join(entry.syntax):
                    self.assertNotIn(word, "\n".join(astdio.syntax))

    def test_dictionary_signatures_equal_explicit_x_source_library_definitions(self) -> None:
        for key in ("xdif.xh", "xalg.xh"):
            with self.subTest(header=key):
                entry = xd.find_entry(key)
                assert entry is not None
                source = (ROOT / "lib" / key).read_text(encoding="utf-8")
                signatures = re.findall(r"^dif [^\n]+:$", source, flags=re.MULTILINE)
                self.assertGreaterEqual(len(signatures), 4)
                self.assertEqual(
                    [line for line in entry.syntax if line.startswith("dif ")], signatures
                )
                self.assertTrue(entry.syntax[0].startswith("#xiflook<"))
        xalg = xd.find_entry("xalg.xh")
        assert xalg is not None
        self.assertEqual(xalg.syntax[0].split("←")[0].strip(), "#xiflook<xlkf.xh>")
        self.assertEqual(xalg.syntax[1].split("←")[0].strip(), "#xiflook<xdif.xh, xalg.xh>")
        self.assertIn("x_is_*", "\n".join(xalg.notes))
        self.assertIn("1/0", "\n".join(xalg.notes))

    def test_new_header_examples_build_and_run_without_host_compilers(self) -> None:
        expected = {
            "xdif.xh": "9\n6\nababab\n100\n",
            "xalg.xh": "-7\n12\n1024\n120\n1\n",
        }
        for key, stdout in expected.items():
            with self.subTest(header=key):
                entry = xd.find_entry(key)
                assert entry is not None
                module = Compiler().frontend(entry.example)
                exe = self.tmp / (key.replace(".xh", "") + ".exe")
                self.compiler.build_ir(module, exe)
                proc = subprocess.run([str(exe)], capture_output=True, timeout=20)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(proc.stderr, b"")
                self.assertEqual(proc.stdout.decode("utf-8"), stdout)


if __name__ == "__main__":
    unittest.main()
