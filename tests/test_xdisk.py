"""xdisk 守卫的单元测试（只用标准库）。从 D:\\office\\X 运行：

    D:\\Dev\\Python\\python.exe -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import unittest
import uuid
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import xdisk  # noqa: E402

GIB = 1024 ** 3
HUGE_FREE = xdisk.FLOOR_BYTES + 500 * GIB


class SizeParsingTests(unittest.TestCase):
    def test_decimal_units(self):
        self.assertEqual(xdisk.parse_size("1KB"), 1_000)
        self.assertEqual(xdisk.parse_size("1MB"), 1_000_000)
        self.assertEqual(xdisk.parse_size("1GB"), 1_000_000_000)
        self.assertEqual(xdisk.parse_size("2.5GB"), 2_500_000_000)

    def test_binary_units(self):
        self.assertEqual(xdisk.parse_size("1KiB"), 1024)
        self.assertEqual(xdisk.parse_size("1MiB"), 1024 ** 2)
        self.assertEqual(xdisk.parse_size("1.5GiB"), 1_610_612_736)
        self.assertEqual(xdisk.parse_size("50GB"), 50_000_000_000)

    def test_plain_bytes_spaces_underscores_and_zero(self):
        self.assertEqual(xdisk.parse_size("4096"), 4096)
        self.assertEqual(xdisk.parse_size("200 MB"), 200_000_000)
        self.assertEqual(xdisk.parse_size("1_000_000"), 1_000_000)
        self.assertEqual(xdisk.parse_size("0"), 0)

    def test_rejects_invalid(self):
        for bad in ("", "   ", "abc", "GB", "-1GB", "1.2.3GB", "NaN", "Infinity"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    xdisk.parse_size(bad)


class EvaluateTests(unittest.TestCase):
    def test_protocol_constants(self):
        self.assertEqual(xdisk.FLOOR_BYTES, 107_374_182_400)
        self.assertEqual(xdisk.BASELINE_BYTES, 50_000_000_000)

    def test_clean_request_allowed(self):
        free = 214_369_869_824
        r = xdisk.evaluate(free_bytes=free, used_bytes=0, need_bytes=50_000_000_000)
        self.assertTrue(r["ok"])
        self.assertTrue(r["floor_ok"])
        self.assertTrue(r["baseline_ok"])
        self.assertEqual(r["projected_free_bytes"], free - 50_000_000_000)
        self.assertEqual(r["reasons"], [])
        self.assertEqual(r["warnings"], [])

    def test_baseline_boundary_is_inclusive(self):
        r = xdisk.evaluate(
            free_bytes=HUGE_FREE,
            used_bytes=xdisk.BASELINE_BYTES - 5,
            need_bytes=5,
        )
        self.assertTrue(r["ok"])
        self.assertTrue(r["baseline_ok"])
        self.assertEqual(r["projected_used_bytes"], xdisk.BASELINE_BYTES)

    def test_baseline_excess_blocked_without_experiment(self):
        r = xdisk.evaluate(free_bytes=HUGE_FREE, used_bytes=xdisk.BASELINE_BYTES, need_bytes=1)
        self.assertFalse(r["ok"])
        self.assertTrue(r["floor_ok"])
        self.assertFalse(r["baseline_ok"])
        self.assertTrue(r["over_baseline"])
        self.assertTrue(any("baseline" in reason for reason in r["reasons"]))

    def test_already_over_baseline_blocks_even_zero_request(self):
        r = xdisk.evaluate(free_bytes=HUGE_FREE, used_bytes=xdisk.BASELINE_BYTES + 1, need_bytes=0)
        self.assertFalse(r["ok"])
        self.assertFalse(r["baseline_ok"])

    def test_baseline_excess_allowed_with_experiment_flag(self):
        r = xdisk.evaluate(
            free_bytes=HUGE_FREE,
            used_bytes=xdisk.BASELINE_BYTES,
            need_bytes=1,
            experiment=True,
        )
        self.assertTrue(r["ok"])
        self.assertFalse(r["baseline_ok"])
        self.assertTrue(r["experiment"])
        self.assertTrue(any("experiment" in w for w in r["warnings"]))

    def test_experiment_never_bypasses_floor(self):
        r = xdisk.evaluate(
            free_bytes=xdisk.FLOOR_BYTES + 1000,
            used_bytes=0,
            need_bytes=1001,
            experiment=True,
        )
        self.assertFalse(r["ok"])
        self.assertFalse(r["floor_ok"])
        self.assertTrue(any("hard floor" in reason for reason in r["reasons"]))

    def test_exact_floor_is_allowed(self):
        r = xdisk.evaluate(free_bytes=xdisk.FLOOR_BYTES + 1000, used_bytes=0, need_bytes=1000)
        self.assertTrue(r["ok"])
        self.assertEqual(r["projected_free_bytes"], xdisk.FLOOR_BYTES)
        self.assertEqual(r["projected_headroom_bytes"], 0)

    def test_low_headroom_warning(self):
        r = xdisk.evaluate(free_bytes=xdisk.FLOOR_BYTES + 1000, used_bytes=0, need_bytes=0)
        self.assertTrue(r["ok"])
        self.assertTrue(any("low headroom" in w for w in r["warnings"]))

    def test_negative_values_rejected(self):
        with self.assertRaises(ValueError):
            xdisk.evaluate(free_bytes=HUGE_FREE, used_bytes=0, need_bytes=-1)
        with self.assertRaises(ValueError):
            xdisk.evaluate(free_bytes=-1, used_bytes=0, need_bytes=0)


class DirSizeTests(unittest.TestCase):
    def setUp(self):
        self.tmp_root = ROOT / ".testtmp"
        self.tmp_root.mkdir(exist_ok=True)
        self.base = self.tmp_root / f"unit-{os.getpid()}-{uuid.uuid4().hex}"
        self.base.mkdir()
        resolved = self.base.resolve()
        if not resolved.is_relative_to(self.tmp_root.resolve()):
            raise RuntimeError(f"unexpected test directory: {resolved}")

    def tearDown(self):
        resolved = self.base.resolve()
        if resolved.is_relative_to(self.tmp_root.resolve()):
            shutil.rmtree(resolved, ignore_errors=True)

    def test_sums_regular_files_recursively(self):
        (self.base / "a.bin").write_bytes(b"abc")
        (self.base / "empty.txt").write_bytes(b"")
        nested = self.base / "nested" / "deeper"
        nested.mkdir(parents=True)
        (nested / "b.bin").write_bytes(b"12345")
        (nested / "c.bin").write_bytes(b"1234567")
        self.assertEqual(xdisk.dir_size(self.base), 15)

    def test_hardlink_counted_once(self):
        original = self.base / "original.bin"
        original.write_bytes(b"abc")
        alias = self.base / "alias.bin"
        try:
            os.link(original, alias)
        except OSError as exc:
            self.skipTest(f"hard links unavailable here: {exc}")
        self.assertEqual(xdisk.dir_size(self.base), 3)

    def test_symlink_not_followed(self):
        original = self.base / "original.bin"
        original.write_bytes(b"abc")
        link = self.base / "link.bin"
        try:
            os.symlink(original, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks unavailable here: {exc}")
        self.assertEqual(xdisk.dir_size(self.base), 3)

    def test_missing_root_is_zero(self):
        self.assertEqual(xdisk.dir_size(self.base / "does-not-exist"), 0)


class CliTests(unittest.TestCase):
    def _run(self, argv, *, free, used=0):
        fake_usage = SimpleNamespace(total=1000 * GIB, used=1000 * GIB - free, free=free)
        buf = io.StringIO()
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(xdisk.shutil, "disk_usage", return_value=fake_usage))
            stack.enter_context(mock.patch.object(xdisk, "dir_size", return_value=used))
            stack.enter_context(contextlib.redirect_stdout(buf))
            rc = xdisk.main(["--root", str(ROOT), *argv])
        return rc, buf.getvalue()

    def test_ok_json_and_exit_zero(self):
        rc, out = self._run(["--json", "--need", "1GiB"], free=HUGE_FREE)
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["need_bytes"], GIB)
        self.assertEqual(data["root"], str(ROOT.resolve()))
        self.assertTrue(data["checked_at"])

    def test_floor_breach_blocks_with_exit_one(self):
        rc, out = self._run(["--json", "--need", "2KiB"], free=xdisk.FLOOR_BYTES + 1000)
        self.assertEqual(rc, 1)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        self.assertFalse(data["floor_ok"])

    def test_over_baseline_needs_experiment_tag(self):
        free = xdisk.FLOOR_BYTES + 200 * GIB
        rc, out = self._run(["--json", "--need", "1MB"], free=free, used=xdisk.BASELINE_BYTES)
        self.assertEqual(rc, 1)
        self.assertFalse(json.loads(out)["ok"])

        rc, out = self._run(
            ["--json", "--need", "1MB", "--experiment", "unit-test"],
            free=free,
            used=xdisk.BASELINE_BYTES,
        )
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["experiment_tag"], "unit-test")
        self.assertTrue(data["over_baseline"])


if __name__ == "__main__":
    unittest.main()
