"""Regression checks for the versioned X Studio desktop icon assets.

These checks use only the standard library.  They validate the ICO directory
and PNG preview in the repository; the per-user shortcut is verified by the
installation evidence outside the test suite.
"""

from __future__ import annotations

import struct
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ICON = ROOT / "assets" / "xstudio.ico"
PREVIEW = ROOT / "assets" / "xstudio-256.png"
LAUNCHER_SOURCE = ROOT / "tools" / "xstudio_launcher.cpp"
RESOURCE_SOURCE = ROOT / "tools" / "xstudio.rc"


class XStudioIconTests(unittest.TestCase):
    def test_icon_has_all_requested_frames(self) -> None:
        data = ICON.read_bytes()
        reserved, kind, count = struct.unpack_from("<HHH", data, 0)
        self.assertEqual((reserved, kind), (0, 1))
        sizes = []
        for index in range(count):
            entry = 6 + index * 16
            width, height, colors, rsv, planes, bits, length, offset = (
                struct.unpack_from("<BBBBHHII", data, entry)
            )
            width = width or 256
            height = height or 256
            self.assertEqual(width, height)
            self.assertEqual((colors, rsv), (0, 0))
            # Pillow writes 0 for planes in PNG-compressed frames; the ICO
            # specification allows 0 or 1 there.  Both frames are 32-bit RGBA.
            self.assertIn(planes, (0, 1))
            self.assertEqual(bits, 32)
            self.assertGreater(length, 0)
            self.assertLessEqual(offset + length, len(data))
            sizes.append(width)
        self.assertEqual(tuple(sorted(sizes)), (16, 24, 32, 48, 64, 128, 256))

    def test_preview_is_256_pixel_png(self) -> None:
        data = PREVIEW.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack_from(">II", data, 16)
        self.assertEqual((width, height), (256, 256))

    def test_icon_and_preview_are_not_empty_or_identical_formats(self) -> None:
        icon = ICON.read_bytes()
        preview = PREVIEW.read_bytes()
        self.assertNotEqual(icon[:8], preview[:8])
        self.assertGreater(len(icon), 5000)
        self.assertGreater(len(preview), 1000)

    def test_native_launcher_embeds_the_icon_and_shares_the_gui_taskbar_id(self) -> None:
        from xlang.gui import APP_USER_MODEL_ID

        resource = RESOURCE_SOURCE.read_text(encoding="utf-8")
        launcher = LAUNCHER_SOURCE.read_text(encoding="utf-8")
        self.assertIn('1 ICON "../assets/xstudio.ico"', resource)
        self.assertIn("SetCurrentProcessExplicitAppUserModelID", launcher)
        self.assertIn(f'L"{APP_USER_MODEL_ID}"', launcher)
        self.assertEqual(APP_USER_MODEL_ID, "Aster.XStudio")


if __name__ == "__main__":
    unittest.main()
