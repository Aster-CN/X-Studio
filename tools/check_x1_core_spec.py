# -*- coding: utf-8 -*-
"""重新打开 X1 Word 草案做独立结构／内容自检，并写 JSON 证据。

只验证文档与规范数据的一致性；不是标准库实现测试。
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_x1_core_spec as builder  # noqa: E402
import x1_spec_content as content  # noqa: E402

DOCX = builder.OUT
EVIDENCE = ROOT / "docs" / "evidence" / "X1-原始标准库Word自检-2026-12-15.json"


def randomized_catalog_check(expected: dict) -> int:
    """打乱模块/函数顺序后，编号唯一性与总数必须不变（随机种子固定可复现）。"""
    rng = random.Random(20261215)
    trials = 25
    original = builder.MODULES
    try:
        for _ in range(trials):
            shuffled = []
            for m in original:
                mm = dict(m)
                mm["funcs"] = list(m["funcs"])
                rng.shuffle(mm["funcs"])
                shuffled.append(mm)
            rng.shuffle(shuffled)
            builder.MODULES = shuffled
            got = builder.validate_catalog()
            if got != expected:
                raise AssertionError(f"shuffle changed counts: {got} != {expected}")
    finally:
        builder.MODULES = original
    return trials


def main() -> int:
    expected = builder.validate_catalog()
    shuffled_trials = randomized_catalog_check(expected)
    doc = Document(DOCX)
    paragraphs = doc.paragraphs
    h1 = [p.text for p in paragraphs if p.style.name == "Heading 1"]
    h2 = [p.text for p in paragraphs if p.style.name == "Heading 2"]

    function_tables = []
    for t in doc.tables:
        if len(t.columns) == 4 and [c.text for c in t.rows[0].cells] == [
            "编号", "规范函数名与逻辑签名", "契约与边界", "档位"
        ]:
            function_tables.append(t)
    if len(function_tables) != len(content.MODULES):
        raise AssertionError(f"function table count {len(function_tables)} != {len(content.MODULES)}")

    for module, ft in zip(content.MODULES, function_tables):
        if len(ft.rows) - 1 != len(module["funcs"]):
            raise AssertionError(f"{module['name']} row count mismatch")
        for ridx, expected_fn in enumerate(module["funcs"]):
            cells = [c.text for c in ft.rows[ridx + 1].cells]
            want = [f"{module['prefix']}-{expected_fn[0]}", expected_fn[1], expected_fn[2], expected_fn[3]]
            if cells != want:
                raise AssertionError(f"{module['name']} row {ridx + 1} mismatch:\n{cells}\n!=\n{want}")

    # 表头、错误类型与关键声明出现
    flat_text = "\n".join(p.text for p in paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                flat_text += "\n" + cell.text
    for et in content.ERROR_TYPES:
        if et[0] not in flat_text:
            raise AssertionError(f"missing error type {et[0]}")
    for marker in ("v0.1-draft", "A-01～A-05", "未实现", "Q-01", "Q-06"):
        if marker not in flat_text:
            raise AssertionError(f"missing marker {marker}")

    # 中文字体：样式层必须设置 eastAsia；也确认 runs 中存在设置
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    from lxml import etree
    with zipfile.ZipFile(DOCX) as z:
        bad = z.testzip()
        if bad is not None:
            raise AssertionError(f"bad zip member {bad}")
        names = z.namelist()
        # WPS 再次保存时会把英文内部 styleId/字体名规范成数字 ID 与中文名
        # “微软雅黑”（两者同指 Microsoft YaHei）。按 python-docx 的稳定
        # 样式名读取，并同时接受两种合法写法，避免把 WPS 的规范重存误判为丢字体。
        east_aliases = {"Microsoft YaHei", "微软雅黑"}
        style_east = {}
        for required in ("Normal", "Heading 1", "Heading 2", "Heading 3"):
            rf = doc.styles[required].element.find(".//w:rFonts", ns)
            font = None if rf is None else rf.get(f"{{{ns['w']}}}eastAsia")
            style_east[required] = font
            if font not in east_aliases:
                raise AssertionError(f"style {required} eastAsia font is {font!r}")
        doc_root = etree.fromstring(z.read("word/document.xml"))
        east_runs = sum(
            1 for rf in doc_root.findall(".//w:rFonts", ns)
            if rf.get(f"{{{ns['w']}}}eastAsia") in east_aliases
        )
        if east_runs < 100:
            raise AssertionError(f"too few runs with explicit eastAsia font: {east_runs}")
        # WPS 对固定布局表格采用 tblGrid 列宽；若它被写成非法小整数，
        # python-docx/LibreOffice 仍能打开，但 WPS 会把每列压成竖线并膨胀到数百页。
        # 因此把“tblGrid 与首行 tcW 逐列相等、均为正常正值”列为发布前硬检查。
        w_attr = f"{{{ns['w']}}}w"
        xml_tables = doc_root.findall(".//w:tbl", ns)
        if len(xml_tables) != len(doc.tables):
            raise AssertionError(f"XML table count {len(xml_tables)} != docx table count {len(doc.tables)}")
        grid_widths = []
        for ti, xt in enumerate(xml_tables, 1):
            cols = [
                int(g.get(w_attr))
                for g in xt.findall("./w:tblGrid/w:gridCol", ns)
                if g.get(w_attr) is not None
            ]
            rows = xt.findall("./w:tr", ns)
            if not cols or len(cols) != len(xt.findall("./w:tblGrid/w:gridCol", ns)) or not rows:
                raise AssertionError(f"table {ti}: missing or malformed tblGrid")
            cell_widths = []
            for tc in rows[0].findall("./w:tc", ns):
                tc_w = tc.find("./w:tcPr/w:tcW", ns)
                if tc_w is None or tc_w.get(w_attr) is None:
                    raise AssertionError(f"table {ti}: first row has a cell without tcW")
                cell_widths.append(int(tc_w.get(w_attr)))
            if cols != cell_widths:
                raise AssertionError(f"table {ti}: tblGrid {cols} != first-row tcW {cell_widths}")
            if min(cols) <= 0 or max(cols) > 20000:
                raise AssertionError(f"table {ti}: implausible tblGrid widths {cols}")
            grid_widths.extend(cols)
        header_xml = "".join(z.read(n).decode("utf-8", "replace") for n in names if n.startswith("word/header"))
        footer_xml = "".join(z.read(n).decode("utf-8", "replace") for n in names if n.startswith("word/footer"))
        if "PAGE" not in footer_xml or "NUMPAGES" not in footer_xml:
            raise AssertionError("footer page fields missing")
        if "X1 规格草案" not in header_xml:
            raise AssertionError("header brand text missing")

    data = DOCX.read_bytes()
    report = {
        "check_date_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "document": str(DOCX.relative_to(ROOT)).replace("\\", "/"),
        "document_id": content.DOC_ID,
        "version": content.B_VERSION,
        "status": "PASS",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "zip_ok": True,
        "python_docx_reopen": True,
        "headings": {"H1": len(h1), "H2": len(h2)},
        "h1_titles": h1,
        "tables_total": len(doc.tables),
        "tblgrid_compatibility": {
            "status": "PASS",
            "tables_checked": len(xml_tables),
            "columns_checked": len(grid_widths),
            "min_column_twips": min(grid_widths),
            "max_column_twips": max(grid_widths),
            "grid_matches_first_row_cell_widths": True,
            "why": "WPS 对固定布局表格采用 tblGrid 列宽；列宽校验独立于字体与内容校验",
        },
        "function_tables": len(function_tables),
        "function_rows_per_table": [len(t.rows) - 1 for t in function_tables],
        "candidate_counts": {"modules": expected["modules"], "total": expected["total"], "A": expected["A"], "B": expected["B"]},
        "all_function_rows_match_source": True,
        "all_error_types_present": True,
        "east_asia_style_fonts": style_east,
        "east_asia_runs_in_document_xml": east_runs,
        "header_footer_fields": {"PAGE": True, "NUMPAGES": True},
        "random_order_trials": shuffled_trials,
        "random_order_seed": 20261215,
        "not_an_implementation_test": True,
    }
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
