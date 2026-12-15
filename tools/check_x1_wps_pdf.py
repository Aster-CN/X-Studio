# -*- coding: utf-8 -*-
"""检查 WPS 引擎导出的 X1 PDF，并写发布兼容性证据 JSON。

这个脚本只读成品、写一份 QA 证据；不参与 X0 运行，也不是标准库实现测试。
使用会话自带的 bundled Python（含 pypdf）运行。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import x1_spec_content as content  # noqa: E402

DOCX = ROOT / "docs" / "specs" / "X1-原始标准库与原始函数定义-v0.1.docx"
PDF = DOCX.with_suffix(".pdf")
WORD_EVIDENCE = ROOT / "docs" / "evidence" / "X1-原始标准库Word自检-2026-12-15.json"
EVIDENCE = ROOT / "docs" / "evidence" / "X1-WPS导出兼容性-2026-12-15.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


def main() -> int:
    reader = PdfReader(PDF)
    raw_texts = [(page.extract_text() or "").strip() for page in reader.pages]
    texts = [squash(t) for t in raw_texts]
    whole = "".join(texts)
    expected_pages = 23
    if len(reader.pages) != expected_pages:
        raise AssertionError(f"WPS PDF pages {len(reader.pages)} != {expected_pages}")
    char_counts = [len(t) for t in texts]
    if min(char_counts) < 250:
        raise AssertionError(f"near-empty page detected: {char_counts}")
    if not all("X1规格草案" in t for t in texts[1:]):
        raise AssertionError("page header missing on a body page")
    # WPS 排版后第 2 页必须收全“文档信息”与“阅读方式”最后一条；第 3 页才是目录。
    if "不是新标准库的实现证明" not in texts[1]:
        raise AssertionError("last front-matter bullet did not fit on page 2 in WPS")
    if "目录" not in texts[2] or "不是新标准库的实现证明" in texts[2]:
        raise AssertionError("page 3 is not the clean table-of-contents start")
    if "摘要" not in texts[3]:
        raise AssertionError("summary does not start on page 4")
    if "第23页/共23页" not in texts[22]:
        raise AssertionError("last page footer does not show 23 / 23")
    ids = []
    for module in content.MODULES:
        for fn in module["funcs"]:
            fid = f"{module['prefix']}-{fn[0]}"
            count = whole.count(fid)
            if count != 1:
                raise AssertionError(f"{fid}: expected once in WPS PDF, found {count}")
            ids.append(fid)
    if len(ids) != 69:
        raise AssertionError(f"expected 69 function ids, got {len(ids)}")
    word_evidence = json.loads(WORD_EVIDENCE.read_text(encoding="utf-8"))
    if word_evidence["sha256"] != sha256(DOCX):
        raise AssertionError("DOCX hash differs from the independent Word self-check evidence")
    sizes = sorted({(round(float(page.mediabox.width), 1), round(float(page.mediabox.height), 1)) for page in reader.pages})
    report = {
        "check_date_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "engine": "WPS Office Writer via KWPS.Application.ExportAsFixedFormat(..., 17)",
        "document": str(DOCX.relative_to(ROOT)).replace("\\", "/"),
        "docx_bytes": DOCX.stat().st_size,
        "docx_sha256": sha256(DOCX),
        "exported_pdf": str(PDF.relative_to(ROOT)).replace("\\", "/"),
        "pdf_bytes": PDF.stat().st_size,
        "pdf_sha256": sha256(PDF),
        "pdf_pages": len(reader.pages),
        "wps_gui_status_page_count_observed": 23,
        "page_sizes_pt": [{"width": w, "height": h} for w, h in sizes],
        "text_chars_per_page": char_counts,
        "no_near_empty_pages": True,
        "page_2_front_matter_complete": True,
        "page_3_starts_contents": True,
        "page_4_starts_summary": True,
        "last_page_footer_is_23_of_23": True,
        "all_69_function_ids_present_exactly_once": True,
        "manual_wps_gui_spot_checks": {
            "zoom": "130%",
            "pages_seen": [1, 2, 4, 15, 16, 19, 23],
            "notes": "封面、文档信息完整收尾、摘要数字卡、NUM/TEXT/VEC/STD 表格和末章均正常显示；空页/竖线症状消失。",
        },
        "historical_failure_for_regression": {
            "before_pages": 239,
            "root_cause": "tblGrid/gridCol 写入普通整数被 python-docx 当作 EMU，WPS 按极小列宽排版",
            "fix": "gridCol.w = Cm(w)；check_x1_core_spec.py 校验 tblGrid 与首行 tcW 一致；tests/test_x1_spec_docx.py 回归",
        },
        "not_an_implementation_test": True,
    }
    EVIDENCE.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
