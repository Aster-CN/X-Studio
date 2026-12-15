# -*- coding: utf-8 -*-
"""X1 DOCX 的 WPS 兼容性回归检查（只用标准库，不写入产物）。

WPS 对固定布局表格采用 w:tblGrid 列宽。python-docx 若把普通整数写入
gridCol.w，会得到几十 twips 的非法列宽：LibreOffice 仍显示正常，WPS 却会把
每列压成竖线并把 23 页文档膨胀到 239 页。因此直接检查已提交的 DOCX 字节。
"""
from __future__ import annotations

import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "docs" / "specs" / "X1-原始标准库与原始函数定义-v0.1.docx"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
ATTR_W = f"{{{W}}}w"


class X1WordWpsCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DOCX.exists():
            raise unittest.SkipTest("X1 DOCX artifact is not present")
        with zipfile.ZipFile(DOCX) as z:
            bad = z.testzip()
            if bad is not None:
                raise AssertionError(f"corrupt member in DOCX: {bad}")
            cls.root = ET.fromstring(z.read("word/document.xml"))

    def test_tables_have_good_grid_widths(self):
        tables = self.root.findall(".//w:tbl", NS)
        self.assertEqual(len(tables), 39)
        for ti, table in enumerate(tables, 1):
            with self.subTest(table=ti):
                grid = table.find("./w:tblGrid", NS)
                self.assertIsNotNone(grid)
                cols = []
                for g in grid.findall("./w:gridCol", NS):
                    raw = g.get(ATTR_W)
                    self.assertIsNotNone(raw)
                    cols.append(int(raw))
                self.assertTrue(cols)
                # 旧缺陷的实际值为 3–15 twips；正常最窄列约 567 twips。
                self.assertGreaterEqual(min(cols), 500)
                self.assertLessEqual(max(cols), 20000)

    def test_grid_widths_match_first_row_cell_widths(self):
        for ti, table in enumerate(self.root.findall(".//w:tbl", NS), 1):
            with self.subTest(table=ti):
                cols = [int(g.get(ATTR_W)) for g in table.findall("./w:tblGrid/w:gridCol", NS)]
                first_row = table.find("./w:tr", NS)
                self.assertIsNotNone(first_row)
                tcws = []
                for tc in first_row.findall("./w:tc", NS):
                    tc_w = tc.find("./w:tcPr/w:tcW", NS)
                    self.assertIsNotNone(tc_w)
                    tcws.append(int(tc_w.get(ATTR_W)))
                self.assertEqual(cols, tcws)


if __name__ == "__main__":
    unittest.main()
