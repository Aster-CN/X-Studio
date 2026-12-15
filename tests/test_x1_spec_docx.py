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
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "docs" / "specs" / "X1-原始标准库与原始函数定义-v0.1.docx"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
ATTR_W = f"{{{W}}}w"

# Aster 2026-12-15 在 WPS 中亲手加页写下的定义。它们是不允许被生成器
# 或其他保存动作静默覆盖的第一手原文；这里只做逐字存在性保护，不解释语义。
ASTER_ADDENDUM_TEXTS = (
    "定义有头模式基本库：astdio.xh",
    "包含以下基本函数：printif(输出) ；scunif/ifinput（输入）；andifs（补充函数）；"
    "dif（py风基本函数定义函数）；int（整数）；fulaot（单精度浮点）；"
    "fulaots/dabou（双精度浮点）；ste（py风基本字符串）；"
    "if/ifs……elif/else（X风基本条件判断）；for（基本循环）；wlier（基本循环）；"
    "loint（长整数）；list（列表）；afts（打包函数）；"
    "ifos（无头下直接有限调用os底层）；rtos（无头下完全权限调用os底层）",
    "无头下除scunif；dabou外均通用",
)

sys.path.insert(0, str(ROOT / "tools"))
from x1_docx_guard import DocumentGuardError, has_aster_addendum  # noqa: E402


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

    def test_aster_manual_addendum_is_preserved_verbatim(self):
        paragraphs = [
            "".join(t.text or "" for t in p.findall(".//w:t", NS))
            for p in self.root.findall("./w:body/w:p", NS)
        ]
        for text in ASTER_ADDENDUM_TEXTS:
            with self.subTest(text=text[:36]):
                self.assertIn(text, paragraphs)
        # 增补是加在旧正文之后，不应以替换旧稿的方式混入。
        self.assertLess(paragraphs.index("8.1\u3000本稿自检（文档层面）"), paragraphs.index(ASTER_ADDENDUM_TEXTS[0]))
        self.assertIn("Aster 开源计划 · X 项目\u3000|\u30002026-12-15\u3000|\u3000X1-SPEC-CORE-0001", paragraphs)

    def test_overwrite_guard_sees_marker_split_across_wps_runs(self):
        # WPS 会把同一句话拆到多个 w:r/w:t；保护逻辑必须读取拼接后的文字。
        probe = ROOT / ".testtmp" / "x1_docx_guard_probe.docx"
        probe.parent.mkdir(exist_ok=True)
        body = (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>定义有头</w:t></w:r><w:r><w:t>模式基本库：astdio.xh</w:t>'
            '</w:r></w:p></w:body></w:document>'
        )
        try:
            with zipfile.ZipFile(probe, "w") as z:
                z.writestr("word/document.xml", body)
            self.assertTrue(has_aster_addendum(probe))
            self.assertFalse(has_aster_addendum(ROOT / ".testtmp" / "x1_docx_guard_missing.docx"))
            bad = ROOT / ".testtmp" / "x1_docx_guard_bad.docx"
            bad.write_text("not a docx", encoding="utf-8")
            try:
                with self.assertRaises(DocumentGuardError):
                    has_aster_addendum(bad)
            finally:
                bad.unlink(missing_ok=True)
        finally:
            probe.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
